---
title: "NVIDIA Run:ai and agentgateway on vSphere Kubernetes Service: GPU fractions for the models, one gateway for the teams"
date: 2026-12-14T05:26:30+01:00
draft: false
written_with_claude: true
aliases: ["/review/runai-agentgateway-c9246c7237/", "/posts/two-models-on-one-gpu-behind-one-gateway/"]
cover:
  image: "/images/covers/two-models-on-one-gpu-behind-one-gateway.jpg"
  alt: "NVIDIA Run:ai and agentgateway on vSphere Kubernetes Service: GPU fractions for the models, one gateway for the teams"
categories: ["vmware"]
tags: ["homelab", "vcf", "vks", "private-ai", "run-ai", "kai-scheduler", "agentgateway", "gitops", "argo-cd", "gpu", "claude-code"]
summary: "My lab no longer runs AI Services in VMware Cloud Foundation. Since 11 December 2026 it runs NVIDIA Run:ai 3.0, the open source release, on a vSphere Kubernetes Service cluster that ArgoCD builds from Git. One RTX A5000 in passthrough runs Gemma 4 12B on half the card and Whisper on a quarter. agentgateway, installed as an add-on of vSphere Kubernetes Service, is the one entry point, with an API key and a token budget per team. Part 1 of three posts on the same lab: part 2 turns the platform into a service with a catalog item, part 3 tests rules at the gateway."
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7538111331820978176/"
---

For two months my lab served models with AI Services in VMware Cloud Foundation (VCF). On 10 December I removed them. One day later the same RTX A5000 ran under NVIDIA Run:ai, on a vSphere Kubernetes Service (VKS) cluster, and agentgateway was the entry point.

This is part 1 of three posts on the same lab, published on the same day. It builds the platform: the cluster, the GPU, Run:ai and the gateway. [Part 2](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/) turns the platform into a service: the models move to Git, the model weights come from Harbor, and a catalog item in VCF Automation orders a model endpoint. [Part 3](/posts/what-agentgateway-checks-before-a-model-sees-a-prompt/) tests rules at the gateway: a rule per team, a prompt guard, routing by content and an outside policy service.

Run:ai on VCF is not a new idea. The VCF blog published [Deploying NVIDIA Run:ai on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/07/31/deploying-nvidia-runai-on-vmware-cloud-foundation/) on 31 July 2026. That post and the [technical paper](https://www.vmware.com/docs/vmw-private-ai-nvidia-run-ai-technical-paper) behind it describe the official way: GPU-ready VKS clusters from the VCF Automation catalog, Run:ai as part of NVIDIA AI Enterprise, tests for fractions, fair share, inference, notebooks and training. Both describe Run:ai on VCF in a real environment. The paper was tested on VCF 9.0 with Run:ai 2.24.

My build is a lab variant of the same idea, with four differences:

- **Run:ai 3.0, the open source release.** NVIDIA [opened the platform](https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/) in October. The charts and images are public, and no key from NVIDIA GPU Cloud (NGC) is needed for the install.
- **The whole stack comes from Git.** The cluster, the GPU Operator, the prerequisites and Run:ai itself are ArgoCD applications.
- **Gateway API instead of an ingress controller.** The Istio add-on of VKS serves the Run:ai UI.
- **agentgateway as the entry point for the models**, also a VKS add-on, with API keys and token budgets per team.

VCF 9.1.2 also brought a faster official way. On 24 November 2026 Broadcom announced the general availability of the [AI infrastructure quickstart](https://blogs.vmware.com/cloud-foundation/2026/11/24/automate-day-0-ai-deployment-with-ai-infrastructure-quickstart-in-vcf-9-1-2/). It is a vCenter plug-in with a guided workflow in three steps: it creates a GPU cluster in a workload domain and sets the GPUs to passthrough, it activates a Supervisor with GPU VM classes and networking, and it builds a VKS cluster with the NVIDIA GPU Operator and Network Operator. NVIDIA Run:ai can be part of that cluster. Its purpose: a platform team gets a GPU-ready Kubernetes cluster from one place, instead of many manual steps across vCenter, NSX and Kubernetes.

I did not use it, for one reason: my lab is a single host. The quickstart [requires](https://techdocs.broadcom.com/us/en/vmware-cis/private-ai/foundation-with-nvidia/9-1/using-the-ai-infrastructure-quickstart/preparing-your-infrastructure-for-ai-factory/requirements-for-running-ai-factory.html) at least three GPU-enabled ESX hosts and a workload domain. The [release notes](https://techdocs.broadcom.com/us/en/vmware-cis/private-ai/foundation-with-nvidia/9-1/private-ai-release-notes/vmware-ai-infrastructure-quickstart-release-notes.html) add that it works only with clean VCF deployments, not with upgraded ones. My lab has one host, only the management domain, and it was upgraded from 9.1.1. So I built the same layers myself, from Git. In an environment that meets these requirements, the quickstart covers the cluster, Supervisor and GPU part of this build.

{{< tldr >}}
- **[Two model types share one A5000.](#step-5-fractions-two-models-and-a-video-encoder-on-one-card)** Gemma 4 12B runs on 50 % of the card, Whisper large-v3 turbo on 25 %. Run:ai's scheduler, the KAI Scheduler, places both by GPU fraction.
- **[One entry point for both.](#step-6-one-entry-point-with-keys-and-budgets)** `https://ai.vcf.internal` sends chat calls to Gemma and audio uploads to Whisper. Every call needs an API key.
- **[Each team has its own token budget.](#step-6-one-entry-point-with-keys-and-budgets)** In the lab, team-b gets 5,000 tokens per minute. The next call after the budget is used up gets HTTP 429, while team-a keeps getting answers.
- **[The build took one day,](#what-runs-in-the-lab-now)** from the ArgoCD Supervisor Service at 06:22 to the token budgets in Git at 15:17.
{{< /tldr >}}

## What runs in the lab now

The lab is the same single-host VCF 9.1.2 fleet as in the [upgrade post](/posts/single-host-vcf-upgrade-to-9-1-2-every-step-measured/). On top of it:

| Layer | What runs | Comes from |
|---|---|---|
| GitOps | ArgoCD 3.5.3 in a Supervisor namespace | ArgoCD Supervisor Service 1.3.0 |
| Cluster | VKS cluster `ai-platform`, Kubernetes v1.36.6: one control plane, four system nodes, one GPU node | Git, through ArgoCD |
| GPU | RTX A5000 in passthrough on the GPU node, NVIDIA GPU Operator 26.7.1 | Git |
| Prerequisites | kube-prometheus-stack, Knative Serving 1.21, Istio add-on as Gateway API | Git |
| Scheduling | Run:ai 3.0.28 control plane and cluster, KAI Scheduler | Git, one step by hand |
| Entry point | agentgateway 1.3.1 as VKS add-on, Gateway `ai-gateway` | Git |

The two model workloads are not in Git. I created them in the Run:ai UI, the way an application team would. In [part 2](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/) the models move to Git as well.

![The lab setup in four layers: two teams with one API key each call agentgateway at https://ai.vcf.internal, which checks the key and the token budget and routes chat to Gemma and audio to Whisper; inside the VKS cluster ai-platform run Run:ai 3.0 with the KAI Scheduler, Knative Serving and the GPU Operator; the GPU node holds one RTX A5000 in passthrough, split into Gemma 4 12B at 50 %, Whisper at 25 % and an NVENC test at 25 %; below is VCF 9.1.2 on one host, where ArgoCD builds the cluster from Git.](/images/two-models-on-one-gpu-behind-one-gateway/setup.svg)

## Step 1: the cluster from Git

ArgoCD comes as a Supervisor Service. I uploaded version 1.3.0 to the fleet depot, registered it, and installed it on the Supervisor. It was configured 43 seconds after the install call. Then I created a Supervisor namespace for the platform and an ArgoCD instance in it, and pointed a root application at the repository.

The cluster itself is one manifest in Git: Kubernetes v1.36.6, ClusterClass `builtin-generic-v3.8.0`, Ubuntu 24.04. ArgoCD created the Cluster object 10 seconds after the push. **The cluster was available after about 9 minutes.**

From here on, every change to the cluster is a commit. The GPU pool, the add-ons and the Run:ai charts all went in the same way.

In the vSphere Client the cluster shows up on the one host. Its six nodes are VMs in the namespace `ai-platform-qry7y`: one control plane, four system nodes and the GPU node. The ArgoCD instance runs next to them as vSphere Pods in the same namespace.

![The vSphere Client with the host esx01: under the namespace ai-platform-qry7y the VKS cluster ai-platform with six node VMs (one GPU node, one control plane, four system nodes) and below them the ArgoCD instance as vSphere Pods. On the right the capacity of the host.](/images/two-models-on-one-gpu-behind-one-gateway/vcenter-cluster-nodes.png)

## Step 2: the A5000 in passthrough on a VKS node

Next comes the GPU. The GPU pool has one node of a VM class with a Dynamic DirectPath I/O device for the A5000. The pool has a taint, so only GPU workloads run there. It rolls with `maxSurge: 0`, because there is only one card and a second node would never get it.

The VM powered on with the card 20 seconds after it was created. The node had `nvidia.com/gpu: 1` six minutes after the push.

The driver needed two attempts. Run:ai 3.0 asks for GPU Operator 26.7.1 or later and a driver of the r615 branch or later for its GPU fractions. So I replaced the GPU Operator add-on of VKS with NVIDIA's own chart, as an ArgoCD application. The nodes run kernel 7.0, and the build of driver 615.71.10 stopped with this error:

```text
nv-linux.h:1270:34: error: field 'cxlds' has incomplete type
```

Driver 620.70.10 built in under two minutes. A test pod showed the card with `nvidia-smi`: RTX A5000, driver 620.70.10, 23,028 MiB.

## Step 3: the prerequisites

Run:ai needs Prometheus, Knative Serving and, for its UI, an ingress or a Gateway API implementation. All three are ArgoCD applications:

- **kube-prometheus-stack** with the operator. The Prometheus add-on that VKS installs for VCF Operations stays as it is; it serves a different purpose.
- **Knative Serving 1.21** with Kourier, cluster-local. Run:ai builds every inference workload as a Knative Service.
- **Istio add-on of VKS** as the Gateway API implementation. I create a `Gateway` object, Istio creates the gateway pod and a load balancer address from NSX, so MetalLB is not needed.

One VKS default matters here: **new namespaces enforce the pod security level "restricted".** The Knative operator pods and later the proxy pod of agentgateway were refused until their namespaces got the label `pod-security.kubernetes.io/enforce: baseline`. In Git this is one `managedNamespaceMetadata` block per ArgoCD application.

## Step 4: Run:ai 3.0 from the open charts

Run:ai has two parts: the control plane (UI, API, database) and the cluster part (operators, scheduler). Both run on the same VKS cluster here. I installed both from the open Helm charts, version 3.0.28, as ArgoCD applications.

The control plane came up with 35 pods. The UI answered at `https://runai.vcf.internal`, behind the Istio gateway, with a certificate from a small lab certificate authority (CA).

Two things did not go through ArgoCD as planned:

1. A pre-upgrade hook of the control plane chart held the first sync for 13 minutes. ArgoCD runs pre-upgrade hooks before a first install too, and this job needs a service account that only the main sync creates. The chart has a switch for the job; I set it to off for the fresh install.
2. The post-install step of the cluster chart I applied by hand with `kubectl`, from `helm template`. After that the operator built the rest: 45 pods, and the cluster showed "Connected" in the UI.

![The Run:ai wizard for a new cluster, step Cluster URL, with the address https://runai.vcf.internal. The cluster part runs on the same Kubernetes cluster as the control plane.](/images/two-models-on-one-gpu-behind-one-gateway/cluster-url.png)

The cluster chart needs a bootstrap token from the UI wizard. The token is valid for two hours. It is a value, not a secret reference, so I kept it out of Git. I passed it as a parameter and removed it from the ArgoCD application afterwards.

## Step 5: fractions, two models and a video encoder on one card

In the Run:ai UI I created a project `team-a` with a quota of one GPU. Run:ai created the namespace and a scheduler queue for it.

![Step GPU quota of the new project team-a in the Run:ai UI, with a quota of one GPU in the node pool.](/images/two-models-on-one-gpu-behind-one-gateway/project-gpu-quota.png)

The first test used two plain pods with the annotation `gpu-fraction: "0.5"`. Both were placed on the same GPU, and `nvidia-smi` in each pod showed 11,514 MiB, half the card. **One detail caused a failed run: without `runtimeClassName: nvidia` the fraction is booked, but no GPU device reaches the container.** For workloads from the Run:ai UI this is not a concern: Run:ai sets the runtime class itself.

![The Workload manager of Run:ai with the menu of NEW WORKLOAD: Workspace, Training, Inference and Via YAML, on the cluster ai-platform.](/images/two-models-on-one-gpu-behind-one-gateway/new-workload.png)

Then the two models, both as inference workloads from the UI:

- **Gemma 4 12B** (Q4_K_M GGUF) on llama.cpp, 50 % of the card, 9.2 GB used.
- **Whisper large-v3 turbo** on [Speaches](https://github.com/speaches-ai/speaches) (faster-whisper with an OpenAI-compatible API), 25 % of the card, 2.3 GB used.

![The inference form for Gemma: inference server Custom, image ghcr.io/ggml-org/llama.cpp:server-cuda-b12627, protocol HTTP on container port 8080.](/images/two-models-on-one-gpu-behind-one-gateway/inference-image-port.png)

![Compute resources of the Gemma workload: one GPU device with GPU fractioning on, 50 % of the device memory, 0.50 GPUs requested in total.](/images/two-models-on-one-gpu-behind-one-gateway/gpu-fraction.png)

The form adds no toleration for the GPU taint by itself. My first workload stayed Pending until I added one under Compute resources > Nodes.

To see what the card does under mixed load, a third pod ran an ffmpeg encode with NVENC, the video encoder of the GPU, on the last 25 %. Gemma ran four requests in parallel, Whisper transcribed a German clip of 61.7 seconds.

![The workload list in Run:ai with three running workloads in project team-a: whisper-turbo-a and gemma-12b-a as inference workloads with 0.25 and 0.5 GPU, and the pod nvenc-test with 0.25 GPU.](/images/two-models-on-one-gpu-behind-one-gateway/three-workloads.png)

| Case | Gemma, 4 parallel | Whisper, per clip | NVENC, 1080p30 H.264 |
|---|---|---|---|
| each alone | 45 tok/s each, 168 together | 1.36 s (45x real time) | 227 fps |
| Gemma and Whisper | 34.8 tok/s each, 132.5 together | 3.6 to 4.7 s under load | not running |
| all three | 33.1 tok/s each, 125.4 together | 4.3 to 5.0 s under load | 209 fps |

Tokens in and out per Gemma request: 36 in, 400 out alone, 36 in, 500 out in the mixed runs. With all three loads the card used 11.9 of 23 GB at 197 W.

Gemma alone with one request reached 63.9 tokens per second. On a virtual GPU (vGPU) slice of the same size under AI Services in VCF, the same model gave 61 to 67.

## Step 6: one entry point with keys and budgets

So far, the models were only reachable inside the cluster. agentgateway is the way in from outside. It is an add-on in the VKS add-on repository, and I installed it from Git with one `AddonInstall` object. It brings its own GatewayClass and resource types for large language model (LLM) backends and policies.

The gateway `ai-gateway` listens on `https://ai.vcf.internal`. One HTTPRoute sends `/v1/chat/completions` to Gemma and `/v1/audio` to Whisper. Run:ai's Knative Services route by host name, so each rule rewrites the host to the cluster-local name of the service.

Through the gateway the numbers stayed the same as directly on the pod: chat at 64.2 tokens per second (28 in, 95 out), the audio upload of 2 MB in 1.4 seconds.

**API keys.** A policy on the gateway turns on API key authentication. Each team has one key, stored as a Kubernetes secret with the team name as metadata. A call without a key or with a wrong key gets 401.

**Token budgets.** This needed a second attempt. My first try put a token limit on the plain route, and nothing happened: four calls with 1,296 tokens went through a budget of 500. On a plain route the gateway passes the model answer on without reading it. Once Gemma was an `AgentgatewayBackend` of type `ai`, the gateway logged input and output tokens for each call, and the limit worked:

```yaml
apiVersion: agentgateway.dev/v1alpha1
kind: AgentgatewayPolicy
metadata:
  name: token-limits
  namespace: runai-team-a
spec:
  targetRefs:
    - {group: gateway.networking.k8s.io, kind: HTTPRoute, name: models}
  traffic:
    rateLimit:
      conditional:
        - condition: "apiKey.team == 'team-a'"
          policy:
            local:
              - {tokens: 20000, unit: Minutes}
        - condition: "apiKey.team == 'team-b'"
          policy:
            local:
              - {tokens: 5000, unit: Minutes}
```

The test: four parallel calls as team-b, each with 25 tokens in and up to 1,500 out. Together they used 6,087 tokens in 38 seconds, and all four got an answer. The next call as team-b:

```text
HTTP/2 429
x-ratelimit-limit: 5000
x-ratelimit-remaining: 0
x-ratelimit-reset: 7
rate limit exceeded
```

A call as team-a right after it got its answer. **The gateway counts the tokens after each answer,** so a team can go over its budget by one round of calls. Audio calls carry no token counts and are not limited by this policy.

The animation shows this test in one loop. The times in it are not to scale.

![Animated diagram that loops every 19 seconds. Two team cards sit at the top: team-a has a token budget of 20,000 per minute and team-b 5,000 per minute, and each team has its own API key. Each call is a dot that enters agentgateway at https://ai.vcf.internal and passes the API key check. Chat calls go on to Gemma 4 12B on 50 % of one RTX A5000, and audio calls go to Whisper on 25 %. The last 25 % of the card is free. When a chat answer goes back through the gateway, the token budget check lights up and the team's bar grows. team-b's four parallel calls use 6,087 tokens in 38 seconds and pass its 5,000 mark. Its next call stops at the budget check and gets HTTP 429, rate limit exceeded. team-a's calls keep getting answers.](/images/two-models-on-one-gpu-behind-one-gateway/gateway-animated.svg)

The values 20,000 and 5,000 are my lab choice. Gemma on half an A5000 produces about 10,000 output tokens per minute with four parallel calls, so team-b can use about half of that.

## What comes next

At the end of this build the platform runs, with two open points. A new model still needs someone with access to the Run:ai UI, and Gemma downloads 7 GB on every pod start. [Part 2](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/) changes both. It also adds the order: a user without rights on the platform orders a model endpoint from the catalog of VCF Automation.

The picture shows the lab at the end of part 2.

![Logical view of the lab. A platform user orders in VCF Automation, the catalog item creates an ArgoCD Application in the Supervisor namespace, and ArgoCD reads the Git repository and applies the chart to the VKS cluster. In the cluster, NVIDIA Run:ai places two models on one RTX A5000 in passthrough: the standing model on a 60 % share and the ordered endpoint on a 40 % share. An application calls agentgateway, which routes to both models. Model weights go from Hugging Face to Harbor and from Harbor to a shared volume. Below: vSphere Kubernetes Service 3.8.1 with its building blocks, on VMware Cloud Foundation 9.1.2.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/environment.svg)

[Part 3](/posts/what-agentgateway-checks-before-a-model-sees-a-prompt/) stays at this gateway and tests rules on a trial route next to the live route.

After that, on my list:

- **kagent with agentgateway as its model and tool entry.** An agent that reads the platform through the Model Context Protocol (MCP) server I built for the lab.
- **A second Run:ai project** that competes with team-a for the card, to see preemption and fair share in the KAI Scheduler.
- **Image input with Gemma**, which needs the projector file next to the model.

## Sources

- [Deploying NVIDIA Run:ai on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/07/31/deploying-nvidia-runai-on-vmware-cloud-foundation/), VCF blog, 31 July 2026
- [Automate Day-0 AI Deployment with AI infrastructure quickstart in VCF 9.1.2](https://blogs.vmware.com/cloud-foundation/2026/11/24/automate-day-0-ai-deployment-with-ai-infrastructure-quickstart-in-vcf-9-1-2/), VCF blog, 24 November 2026
- [VMware AI Infrastructure Quickstart Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/private-ai/foundation-with-nvidia/9-1/private-ai-release-notes/vmware-ai-infrastructure-quickstart-release-notes.html), Broadcom TechDocs
- [Kubernetes AI Conformance](https://github.com/cncf/k8s-ai-conformance), CNCF on GitHub (folders v1.36/vks and v1.37/vks)
- [Provisioning AI VKS Clusters by Using AI Infrastructure Quickstart](https://techdocs.broadcom.com/us/en/vmware-cis/private-ai/foundation-with-nvidia/9-1/using-the-ai-infrastructure-quickstart.html), Broadcom TechDocs
- [Deploying NVIDIA Run:ai on VMware Cloud Foundation, technical paper](https://www.vmware.com/docs/vmw-private-ai-nvidia-run-ai-technical-paper)
- [NVIDIA Run:ai Is Now Open Source as Part of NVIDIA DSX AI Factory Platform](https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/), NVIDIA Technical Blog, 13 October 2026
- [dsx-ai-factory/run-ai](https://github.com/dsx-ai-factory/run-ai), the open source repository (Apache 2.0)
- NVIDIA Run:ai documentation 3.0: [System Requirements](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/installation-and-configuration/system-requirements), [Support Matrix](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/installation-and-configuration/support-matrix), [GPU Memory Fractions](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/resource-optimization/gpu-fractions/memory-fractions)
- [KAI Scheduler](https://github.com/kai-scheduler/KAI-Scheduler) on GitHub
- [VKS Add-ons Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vks-addons-release-notes.html), Broadcom TechDocs (agentgateway, GPU Operator, Istio)
- [Installing and Configuring the Argo CD Service in VCF and vSphere](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/using-argo-cd-service.html), Broadcom TechDocs
- [Run GPU workloads on VMware VKS with GPU Operator Add-On](https://blogs.vmware.com/cloud-foundation/2026/12/10/run-ai-workloads-on-vmware-vsphere-kubernetes-service-with-the-gpu-operator-add-on/), VCF blog, 10 December 2026
- [Migrating from Ingress NGINX to Gateway API with Istio](https://blogs.vmware.com/cloud-foundation/2026/03/28/ingress-nginx-to-gateway-api-istio-vks-migration/), VCF blog
- [Running Solo.io Enterprise agentgateway and Kagent on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/08/07/running-solo-io-enterprise-agentgateway-and-kagent-on-vmware-cloud-foundation/), VCF blog (the commercial edition)
- agentgateway documentation: [API key authentication](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/security/apikey/), [Rate limiting for LLMs](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/rate-limit/) (pages for 1.3.x)
- [Gateway API](https://gateway-api.sigs.k8s.io/) and [Knative Serving](https://knative.dev/docs/serving/)
