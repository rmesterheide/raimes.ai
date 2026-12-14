---
title: "One model address for many teams: what agentgateway checks before a model sees a prompt"
date: 2026-12-14T05:24:30+01:00
draft: false
written_with_claude: true
cover:
  image: "/images/covers/what-agentgateway-checks-before-a-model-sees-a-prompt.jpg"
  alt: "One model address for many teams. What agentgateway checks before a model sees a prompt"
categories: ["vmware"]
tags: ["homelab", "vcf", "vks", "private-ai", "run-ai", "agentgateway", "mcp", "kubernetes", "claude-code"]
summary: "I tested rules for one model address that many teams share, on agentgateway 1.3.1 in my lab, on a trial route next to the live route: one approved model for a team, a prompt guard, routing by content, tools per team and an outside policy service. Every call that a rule refused stopped at the gateway and used no tokens. Routing by team did not work as I built it. Lab example: one run of 20 calls, eight of them refused. Part 3 of three posts on the same lab: part 1 builds the platform, part 2 the catalog item."
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7538111331820978176/"
---

On 13 December at 00:42, my test script sent 20 chat calls in 42 seconds to one model address in my lab. team-b asked for a model name that team-b may not use and got 403. A prompt with a card number got 422. A prompt that started with "Confidential:" was answered by a second model server behind the same address. A salary question got 403 from a small policy service outside the gateway. Eight of the 20 calls were refused at the gateway, five with 403 and three with 422, and none of them used a token. The 12 answered calls used 304 tokens in and 374 out (0.81:1).

This is part 3 of three posts on the same lab, published on the same day. [Part 1](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/) builds the platform: NVIDIA Run:ai on a vSphere Kubernetes Service (VKS) cluster, with agentgateway as the entry point, an application programming interface (API) key per team and a token budget per team. [Part 2](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/) adds a catalog item in VMware Cloud Foundation (VCF) Automation that orders a model endpoint. The lab is the same as in part 2.

The use cases below are for a platform team that runs one model address for many teams. Each one gives the need, the rule, the lab result and the limit.

{{< tldr >}}
- **[One approved model for a team.](#a-team-limited-to-one-approved-model)** A route rule refused team-b's calls for other model names with 403, before a model ran. The rule uses the action `Require`: with `Deny`, a rule that cannot be evaluated let every call through.
- **[Card numbers stopped, email addresses masked.](#keep-card-numbers-and-email-addresses-away-from-the-model)** A prompt guard answered 422 to a card number and masked email addresses. Streams are refused on this route.
- **[Confidential prompts on a second model server.](#confidential-prompts-on-a-second-model-server)** The word "confidential" sent a call to llama.cpp instead of vLLM. Routing by team did not work as I built it.
- **[Tools per team.](#tools-per-team)** On a Model Context Protocol (MCP) test server, team-b saw one of three tools.
- **[Rules owned by a separate service.](#rules-owned-by-a-separate-service)** An outside policy service got team, model and prompt, never the API key. It saw prompts before the guard did.
- **[Who was refused, and why.](#who-was-refused-and-why)** For a refused call with a valid key, the log line names the team and a reason category, not the rule.
{{< /tldr >}}

## The setup: a trial route next to the live route

I tested the rules on a trial route next to the live route from part 1, and only there. The trial route takes only chat calls with the header `x-policy-lab: 1` and, by default, sends them to the same vLLM server. The MCP test had a trial route of its own. Two of my test policies acted on the whole gateway: one with extra log fields, and a routing policy during the routing tests. For about 20 seconds that routing policy also held a second API key check (see [routing](#confidential-prompts-on-a-second-model-server)). The live route answered 200 after each step.

The lab runs agentgateway 1.3.1 from the VKS add-on release v3.8.0+20261118 ([release notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vks-addons-release-notes.html)), so my links go to the 1.3.x documentation. I checked each field I used against the custom resource definitions (CRDs) in the cluster and at tag v1.3.1.

## The use cases at a glance

| Use case | Rule at the gateway | Answer to the caller | Lab result |
|---|---|---|---|
| A team may use one approved model only | route rule on team and model name | 403 | team-b got 403 for a second model name and 200 for the approved one |
| No card numbers in prompts | prompt guard, reject | 422 | public test card number refused, no tokens used |
| No email addresses at the model | prompt guard, mask | 200, address masked | the model did not see the address |
| Confidential prompts on a second model server | routing by content | 200 from the second server | "Confidential:" went to llama.cpp |
| Tools per team | tool rule on the MCP backend | 400, "Unknown tool" | team-b saw one of three tools |
| Rules owned by a separate service | outside policy service | 403 | salary question refused |
| The policy service is down | fail closed | 403 | trial route refused, live route answered |

## The order of the checks

![Diagram of the path of one chat call through agentgateway, from top to bottom. The caller sends the API key of its team and, for the trial route, the header x-policy-lab: 1. An optional PreRouting policy reads the body and sets two routing headers; my lab used it only for the routing tests. The gateway then picks the route: the trial route for marked calls, the live route for all other chat calls. In the default phase after routing come three checks. The API key check refuses with 401 and log reason APIKeyAuth. The outside policy service, called through extAuth, gets team, model and prompt but never the key; its "no" is a 403 with log reason DirectResponse, and when it is down the call gets 403 with log reason ExtAuth. The route rule in Common Expression Language (CEL) checks the team and the model name and also refuses streams, with 403 and log reason Authorization. The prompt guard on the backend blocks a card number or a marker word with 422 and masks an email address before the model sees it. The model server is vLLM or llama.cpp, chosen by the model name or the content. On the way back the answer mask hides email addresses and card numbers, and the gateway writes one access log line with team, request id and reason. A note says that refused calls use 0 tokens.](/images/what-agentgateway-checks-before-a-model-sees-a-prompt/call-path.svg)

The 1.3.x page [Policy processing order](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/about/policies/filter-order/) says: "Within the traffic phase (both PreRouting and PostRouting), filters execute in a fixed order. You cannot change this order." After routing, the API key check runs first, then the outside policy service, then the route rules, and the prompt guard on the backend runs after them.

## A team limited to one approved model

**Need.** A team may use one approved model only.

**Rule.** An [authorization policy](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/rbac/) on the route, written in the Common Expression Language (CEL), with the action `Require` and the expression `apiKey.team != 'team-b' || json(request.body).model == 'gemma-4-12b-qat-vllm'`. `gemma-4-12b-qat-vllm` is the name under which vLLM serves the standing model from part 2. For the test, the trial backend also accepts `gemma-large`, a [model alias](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/alias/) for the same vLLM server.

**In the lab.** team-b got 403 for `gemma-large` and for `no-such-model`, and 200 for the approved name (tokens in:out 19:2). Below, a pair such as (35:2) is always tokens in:out. The refused calls used no tokens. Calls of team-a passed the rule.

**Limit.** The rule sees the model name that the caller sent, before the alias is resolved.

**A problem.** On 1.3.1, route rules did not evaluate `llm.requestModel`, so my first rule, a `Deny` on that field, refused 0 of 6 calls. A `Require` rule of the same kind refused even a plain call of team-a with 403. The CRD at tag v1.3.1 says: "A CEL expression that fails to evaluate does not match. Prefer `Require` for deny-by-default behavior." My working rule reads the model name from the body and uses `Require`.

## Keep card numbers and email addresses away from the model

**Need.** Card numbers and a secret project name do not reach a shared model. Email addresses may pass, but only masked.

**Rule.** A [prompt guard](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/guardrails/regex/) on the trial backend. In 1.3.1 it has two actions, Reject and Mask. My guard rejects the built-in pattern for card numbers and the made-up marker word `PROJECT-BLUEBIRD` with 422. It masks email addresses in the request, and card numbers and email addresses in the answer.

**In the lab.** The public test card number 4111 1111 1111 1111, with or without spaces, got 422, and so did the marker word. In one test, vLLM logged five requests for nine calls: the four rejected calls never reached it. I sent an email address that contains the word "test" and asked whether it does. With the guard, the model said "No" (35:2). On the live route without a guard, it said "Yes" (38:2). On the way out, an address came back as `<EMAIL_ADDRESS>` (36:6) and a card number as `<CREDIT_CARD>` (39:17).

**Limit.** The 1.3.x page on regex filters says that masking works only on a buffered answer, and in the lab a streamed answer came back unmasked (36:6). So a second `Require` rule refuses streams on this route, and a team that needs streamed answers gets 403 there. The same call without streaming got 200 with the address masked (36:6).

## Confidential prompts on a second model server

**Need.** Prompts that a caller marks as confidential run only on a second model server behind the same address.

**Rule.** Two servers from part 2 run behind the gateway: Gemma 4 12B on vLLM, and the ordered endpoint `team-a-chat` with Gemma 4 12B on llama.cpp. A policy in the PreRouting phase reads the body of marked calls before the route is picked ([content-based routing](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/content-routing/)). It sets two routing headers, one with the model name and one with a zone. The policy is attached to the whole gateway, but it fills the headers only for calls with the trial header. This excerpt shows the zone header:

```yaml
apiVersion: agentgateway.dev/v1alpha1
kind: AgentgatewayPolicy
spec:
  targetRefs:
    - {group: gateway.networking.k8s.io, kind: Gateway, name: ai-gateway}
  traffic:
    phase: PreRouting
    transformation:
      request:
        set:
          - name: x-route-zone
            value: >-
              "x-policy-lab" in request.headers ?
              (json(request.body).messages.exists(m, string(m.content).matches("(?i)confidential|vertraulich"))
              ? "restricted" : "general") : ""
```

The route sends the model `team-a-chat` to llama.cpp, the zone "general" to vLLM, and every other marked call to llama.cpp.

**In the lab.** A plain question went to vLLM (28:23). A prompt with "Confidential" or "Vertraulich" went to llama.cpp, for team-a (28:35) and for team-b (28:40). The policy sets the zone header itself, so the caller header `x-route-zone: general` did not change this (21:40). A message sent as a list of parts, which the expression cannot read, went to llama.cpp too, clean or confidential. Only a call that the expression reads as clean goes to vLLM.

**Limit.** The caller types the marker word, so this is a routing rule, not data loss prevention. The second server shares the card and the namespace with vLLM and is not isolated from it. The rule covers `/v1/chat/completions` only.

**Routing by team did not work as I built it.** My one API key check runs after routing, so the team is not known when the route is picked. A second key check that I added before routing gave every call on the gateway a 401 for about 20 seconds, the live route included. The added check removes the `Authorization` header after reading it, so my original check after routing found no key. Only my test calls came in during that time, and I removed the added check.

## Tools per team

**Need.** An agent sees only the tools its team may use.

**Rule.** In front of an MCP server, the gateway can decide per tool ([tool access](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/mcp/tool-access/)). My test server has three tools. One rule allows `lab_status` for every team and `read_note` for team-a only.

**In the lab.** team-a saw two tools, team-b one. team-b called `read_note` and got 400 "Unknown tool: read_note", the same kind of answer as for a tool that does not exist. The refused calls did not reach the server.

**Limit.** A script called the test server, not an agent.

## Rules owned by a separate service

**Need.** A security team owns some rules in its own service and changes them without a gateway change.

**Rule.** agentgateway asks an outside service before it lets a call through ([external authorization](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/security/extauth/)). My policy forwards the body, sets the header `x-team` from the API key and refuses the call when the service does not answer. The service is a small Python test service with two rules in a ConfigMap: a change freeze per team and a list of words for salary questions. It reads plain-text message contents only and allows what it cannot read.

**In the lab.** The service received team, model and prompt, but never the `Authorization` header with the API key. A salary question got 403, and so did a call of team-b during a freeze for team-b. A rule change in the ConfigMap alone reached the pod after 47 and 82 seconds. With an annotation on the pod after the edit, the freeze in the 00:42 run was live after 0.2 seconds and lifted after 0.3 seconds. Other test runs took up to 1.4 seconds. With the service scaled to 0, the trial route answered 403 and the live route 200. The log tells a "no" from the service (`DirectResponse`) apart from a service that does not answer (`ExtAuth`).

**Limit.** The service is asked before the route rule and the prompt guard. So it sees every prompt that passes the key check, including the ones that are refused or masked later. One call asked the model to repeat an email address: "Repeat exactly, nothing else: `anna.meier@example.com`". The service logged a prompt of 52 characters, the length with the address unmasked (45 when masked). My test service logs header names and the prompt length, not the prompt. It runs as one pod, and its log is gone when the pod is replaced.

## Who was refused, and why

**Need.** Each refusal can be traced to a team.

**Rule.** A gateway policy adds the fields `team` (from the API key) and `request_id` (from the header `x-request-id`) to each [access log](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/security/access-logging/) line.

**In the lab.** A refused call with a valid key carried the team, the request id and a reason category, such as `Authorization` for a route rule, but no token fields.

**Limit.** With the two fields I added, a log line names a reason category, not the rule. A rule name comes from the policy service. The request id is the one my scripts send with every call.

## What these numbers do not show

- **Single calls in sequence, no load test.** Over five blocks of tests on 12 and 13 December I made 360 chat calls with 5,411 tokens in and 5,295 out (1.02:1). On top came 16 chat calls for extra checks, not in this total, and about 50 MCP calls.
- **One graphics card, and one static API key per team.** I did not set up an identity per person.
- **Rules on the trial route only,** not tested together with the token budget of the live route.
- **No delay measured** for the policy service or the PreRouting policy.

## What I have not built yet

- **A team rule on the [catalog path from part 2](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/#an-address-of-its-own),** the address of an ordered model endpoint, and a test of the token budget that the chart sets there.
- **kagent with the lab MCP server behind the gateway,** as listed in [part 1](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/#what-comes-next).
- **The key check before routing,** to test whether routing by team then works.
- **Logs and metrics in a store.** Today they stay in the proxy pod.
- **Anything close to production use,** such as more than one pod for the policy service.

## Sources

- [Policy processing order](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/about/policies/filter-order/), agentgateway docs 1.3.x
- [CEL-based RBAC](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/rbac/) (role-based access control) and [Model aliasing](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/alias/), agentgateway docs 1.3.x
- [Regex filters](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/guardrails/regex/), agentgateway docs 1.3.x
- [Content-based routing](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/content-routing/), agentgateway docs 1.3.x
- [Tool access](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/mcp/tool-access/), agentgateway docs 1.3.x
- [External auth](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/security/extauth/), agentgateway docs 1.3.x
- [Access logging](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/security/access-logging/), agentgateway docs 1.3.x
- [AgentgatewayPolicy CRD at tag v1.3.1](https://github.com/agentgateway/agentgateway/blob/v1.3.1/controller/install/helm/agentgateway-crds/templates/agentgateway.dev_agentgatewaypolicies.yaml) and [Release v1.3.1](https://github.com/agentgateway/agentgateway/releases/tag/v1.3.1), agentgateway on GitHub
- [VKS Add-ons Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vks-addons-release-notes.html), Broadcom TechDocs (agentgateway 1.3.1-789)
