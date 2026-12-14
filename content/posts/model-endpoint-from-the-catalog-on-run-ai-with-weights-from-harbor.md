---
title: "A model endpoint from the catalog of VMware Cloud Foundation Automation, on NVIDIA Run:ai: model weights from Harbor, everything from Git"
date: 2026-12-14T05:25:30+01:00
draft: false
written_with_claude: true
aliases: ["/review/model-endpoint-catalog-5c1b5bb51f/"]
cover:
  image: "/images/covers/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor.jpg"
  alt: "A model endpoint from the catalog, on NVIDIA Run:ai: weights from Harbor, everything from Git"
categories: ["vmware"]
tags: ["homelab", "vcf", "vcf-automation", "vks", "private-ai", "run-ai", "harbor", "agentgateway", "gitops", "argo-cd", "gpu", "claude-code"]
summary: "A catalog item in VMware Cloud Foundation Automation orders a model endpoint on NVIDIA Run:ai. The order is one ArgoCD application. A Helm chart from Git pulls the model weights from Harbor, starts the model on a share of one RTX A5000 and gives it its own address at the gateway. A restricted user ordered it in the portal, and it was ready after 71 seconds. Lab example: why the card is split 60 to 40 and not in half. Part 2 of three posts on the same lab: part 1 builds the platform, part 3 tests rules at the gateway."
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7538111331820978176/"
---

A restricted user opens the catalog of VMware Cloud Foundation (VCF) Automation. She selects the item Model Endpoint, picks a model, a share of the GPU (a GPU fraction, as in part 1), a context window and a name, and clicks Submit. After 71 seconds the order is done. The model answers at its own address, at 67 tokens per second.

![The request form of the catalog item Model Endpoint, version 4, with the fields Project, Deployment Name, Model with Gemma 4 12B selected, GPU share with 40 % of the card, Context window with 16384 tokens and Endpoint name team-a-chat.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/request-form.png)

This is part 2 of three posts on the same lab, published on the same day. [Part 1](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/) builds the platform: NVIDIA Run:ai on a vSphere Kubernetes Service (VKS) cluster, one RTX A5000 in passthrough, and agentgateway as the entry point with an API key per team. This part turns the platform into a service. It has three steps: the models move to Git, the model weights come from Harbor, and a catalog item places the order. [Part 3](/posts/what-agentgateway-checks-before-a-model-sees-a-prompt/) tests rules at the gateway in front of these models.

In November I built [the same kind of order with AI Services in VCF](/posts/providing-model-endpoints-as-a-service-with-vcf-automation/). This is the same idea on the Run:ai stack.

Everything inside the cluster comes from Git through ArgoCD. That includes the order itself.

{{< tldr >}}
- **[The models are in Git now.](#since-part-1-the-models-moved-to-git)** In part 1 I created them in the Run:ai UI. Now they are plain Deployments in the platform repository, and Run:ai schedules them.
- **[One order is one ArgoCD application.](#the-catalog-item-one-application-per-order)** The catalog item creates it with four values from the form. ArgoCD renders a Helm chart from Git and applies it to the VKS cluster.
- **[The model weights come from Harbor.](#the-model-store-one-list-in-git)** One list in Git says which models go from Hugging Face to Harbor and which go from Harbor to the volume. Two jobs work through the list on every sync.
- **[The lab example: the card is split 60 to 40.](#the-lab-example-60-to-40-and-not-half-and-half)** By the log of the whole-card run, half an RTX A5000 leaves too little memory for Gemma 4 12B on vLLM with a useful context window. A Run:ai share shows a pod only its part of the GPU memory, and vLLM plans with that.
- **[A restricted user ordered in the portal.](#the-order-as-an-organization-user)** Ready after 71 seconds, including the pull of 6.5 GiB of weights from Harbor. First call: 25 tokens in, 47 out, 67 tokens per second.
- **[Two engines run on one card.](#two-engines-on-one-card)** vLLM on the 60 % share and llama.cpp on the 40 % share, on one A5000 in passthrough.
{{< /tldr >}}

## Since part 1: the models moved to Git

At the end of part 1, two models ran on the card, and I had created both in the Run:ai UI. For a service I wanted the models in the same place as the platform: in Git.

So I deleted the workloads from the UI. Two models now come from the platform repository, as one ArgoCD application:

- **Gemma 4 12B on vLLM** as the standing chat model, the one that always runs. It held the whole A5000 at first, with a 128k context window.
- **An embedding model** (Snowflake Arctic Embed) on Infinity. It runs on CPU and needs no GPU.

Both are plain Kubernetes Deployments. Run:ai still schedules them in the project `team-a`. The fields that make this work are in the section on the chart below. Whisper from part 1 is not part of this setup.

The gateway from part 1 is unchanged: one address, an API key per team, token counts per call.

## The path of one order

The picture shows the parts and the three paths: the order, the model call and the model weights.

![Logical view of the lab. A platform user orders in VCF Automation, the catalog item creates an ArgoCD Application in the Supervisor namespace, and ArgoCD reads the Git repository and applies the chart to the VKS cluster. In the cluster, NVIDIA Run:ai places two models on one RTX A5000 in passthrough: the standing model on a 60 % share and the ordered endpoint on a 40 % share. An application calls agentgateway, which routes to both models. Model weights go from Hugging Face to Harbor and from Harbor to a shared volume. Below: vSphere Kubernetes Service 3.8.1 with its building blocks, on VMware Cloud Foundation 9.1.2.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/environment.svg)

1. The user fills in the form in VCF Automation. The form has no field for a key.
2. The catalog item creates an ArgoCD `Application` in the Supervisor namespace of the platform. Its parameters are the form values.
3. ArgoCD renders the chart `model-endpoint` from Git and applies it to the VKS cluster.
4. A job pulls the model weights from Harbor to a shared volume. If the weights are already there, the job skips the pull.
5. A Deployment starts the model server. Run:ai places the pod on a share of the GPU.
6. A route at agentgateway gives the endpoint its own base URL. The gateway checks the API key of the team and counts the tokens.
7. VCF Automation reports success when the application is Synced and Healthy. That is the moment when the model server answers its health check.

## The model store: one list in Git

Before the model store, the model pods downloaded their weights from Hugging Face. I wanted the serving pods to read only from a registry inside the lab.

The registry is the Harbor on the VCF Infrastructure Services (VIS) appliance. VIS is a Fling for labs and proofs of concept, not a supported way to run Harbor in production. The supported way is the Harbor Supervisor Service. [William Lam describes the appliance](https://williamlam.com/2026/07/vcf-infrastructure-services-vis-appliance-for-vcf-9-1-lab-poc.html).

### What Harbor already held

The Harbor project `models` held eleven model repositories from the time when the lab ran AI Services in VCF. I had pushed them with `vcf pais models push`. Each artifact is a plain Open Container Initiative (OCI) image manifest with one layer per file. The file name is in the annotation `org.opencontainers.image.title`.

This is the layout that [ORAS](https://oras.land/docs/) (OCI Registry As Storage) writes and reads. So `oras pull` restored the files of these artifacts unchanged. I tested it with Qwen3 4B: 2.3 GiB on the volume after 13 seconds, and the checksum of the model file equals the layer digest in Harbor. The models I pushed back then serve the new catalog item without a second push.

### The list

One ConfigMap declares the model store:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: model-store
  namespace: runai-team-a
data:
  # Hugging Face -> Harbor (project models)
  import.json: |
    [
     {"ref": "runai/gemma-4-12b-it-qat-w4a16:v1", "repo": "google/gemma-4-12B-it-qat-w4a16-ct",
      "revision": "1d2c2d7f2466070e69d6fb3fd5ce9a7d75f2f6ee", "dir": "import/gemma-4-12b-it-qat-w4a16", "files": []},
     {"ref": "runai/snowflake-arctic-embed-m-v2.0:v1", "repo": "Snowflake/snowflake-arctic-embed-m-v2.0",
      "revision": "95c2741480856aa9666782eb4afe11959938017f", "dir": "import/snowflake-arctic-embed-m-v2.0",
      "files": ["*.json", "*.py", "1_Pooling/*", "onnx/model_quantized.onnx"]}
    ]
  # Harbor -> volume: "<repository:tag> <folder below /models/harbor>"
  serve: |
    qwen/qwen3-4b-gguf:v1 qwen3-4b-gguf
    runai/gemma-4-12b-it-qat-w4a16:v1 gemma-4-12b-it-qat-w4a16
    runai/snowflake-arctic-embed-m-v2.0:v1 snowflake-arctic-embed-m-v2.0
```

Two jobs read it:

- **`harbor-import`** is the only workload that talks to Hugging Face. It fetches a model at a pinned revision, compares the sha256 of every large file with the value Hugging Face publishes, and pushes the files to Harbor. Source and revision go into the artifact as annotations. A tag that Harbor already holds is skipped.
- **`models-from-harbor`** pulls the listed artifacts from Harbor to the volume. It uses a robot account with pull permission only. It writes the manifest digest into a marker file and skips the artifact on the next run when the digest is the same.

Both jobs are ArgoCD hooks. A new model is a new line in the list and a commit.

### The numbers

| Step | Result |
|---|---|
| Import of two models to Harbor | job ran 92 seconds; Gemma 4 12B for vLLM with 9 files and 10.3 GB, the Snowflake embedding model with 10 files and 0.33 GB |
| Pull of Gemma 4 12B for vLLM | 9.6 GiB on the volume after 40 seconds |
| Pull of Qwen3 4B | 2.3 GiB after 13 seconds |
| Pull of the embedding model | 313 MiB after 2 seconds |
| Switch of both serving pods to the Harbor folders | both Ready 140 seconds after ArgoCD applied the commit |

Harbor shows sizes in GB and the volume in GiB, so 10.3 GB and 9.6 GiB are the same files. The checksums on the volume equal the values from Hugging Face. After the switch, a chat call through the gateway answered in 1.6 seconds (22 tokens in, 2 out). An embedding call answered in 0.13 seconds with 768 dimensions. The Hugging Face cache folder of the embedding pod held 36 kB, so the pod had downloaded nothing.

### Three things about jobs under ArgoCD

These cost me about 20 minutes.

1. **A plain Job blocks the whole application when its spec changes.** A Job is immutable, and the server-side diff of ArgoCD fails with a `ComparisonError` before the sync starts. [Resource hooks](https://argo-cd.readthedocs.io/en/stable/user-guide/resource_hooks/) with the delete policy `BeforeHookCreation` avoid this.
2. **A change to a hook alone does not make an application OutOfSync.** I put everything that changes into a tracked object, the ConfigMap above. A changed list starts a sync, and the sync runs both hooks.
3. **A PreSync hook cannot read a ConfigMap of the same sync.** The pod stayed Pending. The import job now runs in the Sync phase with a later [wave](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/), and the pull job runs as a PostSync hook.

## The lab example: 60 to 40, and not half and half

An order needs free room on the card. At first, the standing Gemma model held all of it. My first plan was to give it half the card and keep the other half for orders.

In part 1, Gemma ran on half the card, as a GGUF file on llama.cpp. On vLLM, with the weights made for vLLM, half a card would not work. I did not try it. The log of the whole-card run with its 128k context window shows why: weights and runtime take 8.37 GiB, and the peak for activations takes another 1.9 GiB. Together that is more than 10 GiB. A pod on half an A5000 sees 11,514 MiB, which is 11.2 GiB. So about 1 GiB would be left for the cache that holds the context.

So I split the card 60 to 40. Two findings from that step:

- **A Run:ai share shows the pod only its part of the GPU memory.** On the 60 % share, vLLM sees 13.49 GiB. The vLLM setting `--gpu-memory-utilization` is therefore a fraction of the share, not of the card. My chart had multiplied it by the share at first, which was wrong.
- **The context window has to fit what is left.** My first try asked for 49,152 tokens, with `--gpu-memory-utilization` at 0.90. It left 1.88 GiB for the cache, vLLM needed 2.33 GiB for one request of that length, and the pod restarted in a loop. The chat endpoint was down for about 8 minutes. The fix changed two values: 32,768 tokens and 0.95. Now the cache gets 4.22 GiB, which is room for 45,248 tokens. I did not try 49,152 tokens at 0.95.

The standing model now runs on 60 % with a 32k context window. The other 40 % is for orders. On that share, the catalog offers Gemma 4 12B as a GGUF file on llama.cpp. Gemma on vLLM is in the form too, for the whole card only.

## The chart: what one order creates

The Helm chart `model-endpoint` is in the same repository as the platform. One order creates these objects in the namespace of the Run:ai project:

| Object | Purpose |
|---|---|
| Job `pull-<name>` | pulls the weights from Harbor before the rest is applied; skipped when the folder carries the same digest |
| Deployment and Service | the model server on a share of the GPU |
| AgentgatewayBackend and HTTPRoute | the endpoint's own base URL `https://ai.vcf.internal/<name>/v1`, with token counts |
| AgentgatewayPolicy | a token budget for this endpoint |

### The model catalog is code

The chart holds the list of models that can be ordered. Each entry names the engine and the artifact in Harbor. The excerpt is shortened:

```yaml
models:
  # Gemma 4 12B QAT as GGUF q4_0 on llama.cpp: 7 GB of weights, fits the 0.4 share.
  gemma-4-12b-gguf:
    engine: llamacpp
    ref: google/gemma-4-12b-qat-gguf:v1-text
    folder: gemma-4-12b-qat-gguf
    file: gemma-4-12b-it-qat-q4_0.gguf
  # The same model for vLLM: whole card only.
  gemma-4-12b-qat:
    engine: vllm
    ref: runai/gemma-4-12b-it-qat-w4a16:v1
    folder: gemma-4-12b-it-qat-w4a16
  qwen3-4b:
    engine: llamacpp
    ref: qwen/qwen3-4b-gguf:v1
    folder: qwen3-4b-gguf
    file: Qwen3-4B-Q4_K_M.gguf
```

A new model for the catalog takes three steps: bring it to Harbor through the list above, add an entry here, and add it as a choice in the form.

### Five fields make Run:ai take a plain Deployment

The model server is a plain Kubernetes Deployment. Run:ai schedules it when the pod carries five things:

```yaml
  template:
    metadata:
      labels:
        runai/queue: team-a            # the queue of the Run:ai project
      annotations:
        gpu-fraction: "0.4"            # the share of one GPU
    spec:
      schedulerName: runai-scheduler   # the KAI Scheduler of Run:ai
      runtimeClassName: nvidia         # without it, no GPU device reaches the container
      tolerations:
        - {key: nvidia.com/gpu, operator: Equal, value: present, effect: NoSchedule}
```

These are the fields that the Run:ai UI puts on its own pods. I read them from a workload that I had created in the UI. An order then shows up in Run:ai like any other workload of the project.

### An address of its own

Each endpoint gets a path at the gateway. The route rewrites `/<name>/v1` to `/v1` and sends chat calls to an `AgentgatewayBackend`, so the gateway counts input and output tokens. The API key check sits on the gateway itself and covers every new route.

```yaml
  rules:
    - matches:
        - path: {type: PathPrefix, value: /team-a-chat/v1}
      filters:
        - type: URLRewrite
          urlRewrite: {path: {type: ReplacePrefixMatch, replacePrefixMatch: /v1}}
      backendRefs: [{group: agentgateway.dev, kind: AgentgatewayBackend, name: team-a-chat}]
```

The chart also sets a token budget of 20,000 tokens per minute for each endpoint. I have not tested this limit on an order yet.

### A narrow ArgoCD project for orders

Orders live in their own ArgoCD [project](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/). It allows one repository, one target namespace and the six object kinds of the chart. An order cannot create anything else.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: model-orders
spec:
  sourceRepos:
    - <this repository>
  destinations:
    - {name: ai-platform, namespace: runai-team-a}
  namespaceResourceWhitelist:
    - {group: apps, kind: Deployment}
    - {group: "", kind: Service}
    - {group: batch, kind: Job}
    - {group: gateway.networking.k8s.io, kind: HTTPRoute}
    - {group: agentgateway.dev, kind: AgentgatewayBackend}
    - {group: agentgateway.dev, kind: AgentgatewayPolicy}
```

## The catalog item: one application per order

The [blueprint](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/organization-management/managing-blueprints-in-vcf-automation.html) in VCF Automation has two resources: the existing Supervisor namespace of the platform, and one ArgoCD `Application` in it. The ArgoCD instance comes from the [ArgoCD Supervisor Service](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/using-argo-cd-service.html) and runs in that namespace. I used the same pattern for the [NVIDIA NIM catalog item](/posts/nvidia-nim-as-a-catalog-item-in-vcf-automation-part-2/) in November.

```yaml
resources:
  platformNs:
    type: CCI.Supervisor.Namespace
    properties:
      existing: true
      name: ai-platform-qry7y
  endpoint:
    type: CCI.Supervisor.Resource
    properties:
      context: ${resource.platformNs.id}
      wait:
        fields:
          - {path: status.sync.status, value: Synced}
          - {path: status.health.status, value: Healthy}
      manifest:
        apiVersion: argoproj.io/v1alpha1
        kind: Application
        metadata:
          name: model-${input.name}
          namespace: ai-platform-qry7y
          finalizers:
            - resources-finalizer.argocd.argoproj.io
        spec:
          project: model-orders
          source:
            repoURL: <this repository>
            targetRevision: main
            path: charts/model-endpoint
            helm:
              parameters:
                - {name: name, value: '${input.name}', forceString: true}
                - {name: model, value: '${input.model}', forceString: true}
                - {name: gpu, value: '${input.gpu}', forceString: true}
                - {name: contextLength, value: '${input.contextLength}', forceString: true}
          destination:
            name: ai-platform
            namespace: runai-team-a
          syncPolicy:
            automated: {prune: true, selfHeal: true}
```

Three details:

- **The `wait` block holds the order until the endpoint is ready.** VCF Automation reports success only when ArgoCD shows Synced and Healthy. The Deployment is healthy when the model server answers its health check.
- **The finalizer makes the delete complete.** Deleting the order deletes the application, and ArgoCD removes the endpoint from the cluster.
- **The outputs are the base URL, the model name and one command to try the endpoint.** The command reads the key from an environment variable. No key is in the form or in the outputs.

### Two test orders

I placed the first two orders through the catalog API, with Qwen3 4B on a quarter of the card.

**The first order showed that the wait works.** The application was Synced at once, and the pull job skipped the pull because the weights were already on the volume. Then the pod stayed Pending. The GPU node has about 8 cores, the two standing workloads request 6 of them, and my chart asked for 2. I lowered the request to 1 core in Git. ArgoCD applied the change to the open order, and the pod was Ready 20 seconds later. VCF Automation waited the whole time and reported success after 10 minutes 55 seconds.

**The second order was done after about 56 seconds.** The pod was Running after 30 seconds and Ready after 40.

Through the gateway with the key of the team, a chat call answered in 0.26 seconds (17 tokens in, 30 out). A call without a key got 401. The quarter share showed the pod 5,757 MiB, and llama.cpp used 3,849 MiB of it.

**Deleting the order took 21 seconds.** Deployment, Service, route, backend, policy and the application were gone after that. The folder with the weights stays on the volume, so the next order of the same model starts without a pull. One minute later I could order the same name again.

## The order as an organization user

The real test is an order by a user who has no rights on the platform. In my lab that is `anna`. She comes from the Lightweight Directory Access Protocol (LDAP) directory of the lab, has the role Organization User and is a member of one project.

![The catalog tile Model Endpoint in VCF Automation with the text: Model as a service on the shared GPU platform. Models: Gemma 4 12B, Qwen3 8B, Qwen3 4B. You get an OpenAI-compatible address of your own.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/catalog-tile.png)

She ordered Gemma 4 12B on llama.cpp, on 40 % of the card, with 16,384 tokens of context and the name `team-a-chat`.

![The list of instances in VCF Automation with the order TeamAChat from the catalog item Model Endpoint, requestor anna, status in progress, created a few seconds ago.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/order-in-progress.png)

**The order was successful after 71 seconds.** It was the first order of this model, so the 71 seconds include the pull of 6.5 GiB of weights from Harbor to the volume.

In ArgoCD the order is the application `model-team-a-chat`, next to the applications of the platform. Its tree shows what the chart created.

![The ArgoCD application model-team-a-chat, Healthy and Synced, with four parameter overrides. Its tree has five objects named team-a-chat: a Service, an AgentgatewayBackend, an AgentgatewayPolicy for the token budget, a Deployment and an HTTPRoute.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/argocd-order-tree.png)

The first call through the gateway, with the key of the team:

```bash
export AI_KEY='<API key of your team>'
curl -sk -H "Authorization: Bearer $AI_KEY" -H "Content-Type: application/json" \
  https://ai.vcf.internal/team-a-chat/v1/chat/completions \
  -d '{"model":"team-a-chat","messages":[{"role":"user","content":"Hello"}]}'
```

The answer came in 0.84 seconds: 25 tokens in, 47 tokens out, a ratio of about 1 to 2, at 67 tokens per second. The same call without a key got 401.

The animation follows this order through the seven steps of the path above, from the form to the first answer.

![Animated diagram of one order from the catalog of VMware Cloud Foundation (VCF) Automation to a model endpoint on NVIDIA Run:ai. On the left, seven steps light up one after the other. First, a restricted user orders Model Endpoint with Gemma 4 12B, a 40 % share and the name team-a-chat. Next, one ArgoCD Application, model-team-a-chat, takes the form values as parameters. ArgoCD then renders the chart model-endpoint from Git and applies it to the cluster. A job pulls 6.5 GB of model weights from Harbor to the shared volume. Run:ai places llama.cpp on the 40 % share of the RTX A5000, and vLLM keeps 60 %. The model gets its own path, /team-a-chat/v1, at agentgateway with the API key of the team. Finally, the order is Synced and Healthy and VCF Automation reports success. On the right, a ring fills while the order is in progress and then shows "Successful after 71 s, including the pull of 6.5 GB". At the bottom, the first call goes from the application through agentgateway, which checks the key and counts tokens, to team-a-chat and back: answer in 0.84 s, 25 tokens in, 47 out, 67 tokens per second.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/order-animated.svg)

## Two engines on one card

After the order, two model servers share the A5000. The card is in passthrough on one VKS node.

| Workload | Engine | Share | GPU memory the pod sees | Used |
|---|---|---|---|---|
| `gemma-vllm`, standing, from Git | vLLM | 0.6 | 13,816 MiB | 11,948 MiB |
| `team-a-chat`, ordered | llama.cpp | 0.4 | 9,211 MiB | 8,073 MiB |

While the new endpoint answered its first call, the standing model answered a call in 0.13 seconds.

In the Run:ai UI the order is one more workload of the project. The list also shows the two jobs of the model store.

![The workload list in Run:ai for project team-a: the Deployments embed-snowflake, gemma-vllm with a GPU request of 0.6 and team-a-chat with 0.4, all Running, and the completed Jobs harbor-import and models-from-harbor.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/runai-workloads.png)

The structure view of the workload shows the address of the endpoint at the gateway.

![The structure view of the workload team-a-chat in Run:ai: a Deployment with a GPU compute allocation of 0.40 and a GPU memory allocation of 9.66 GB, its ReplicaSet with one pod, and the connection https://ai.vcf.internal/team-a-chat/v1/models.](/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/runai-workload-structure.png)

## What these numbers do not show

- **One order per case.** The times are single runs on one host with one card. I did not repeat them.
- **No load test on the shares.** I measured single calls. I did not measure what the two models do to each other under load, and I did not test what happens when a model tries to use more memory than its share.
- **The token budget of an order is set, not tested.**
- **One order at a time.** After one order, the GPU node has half a core left to request. A second order at the same time would wait until the standing workloads request less.

## What I have not built yet

- **Container images from Harbor.** The model weights come from Harbor now. The images for vLLM, llama.cpp and ORAS still come from public registries.
- **A key per order.** The user gets the key of her team outside the portal. The [Secret Store Service](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/using-secret-store-service-with-vsphere-supervisor.html) is my next candidate for that.
- **A test of the token budget** and a second order at the same time.

## What comes next

[Part 3](/posts/what-agentgateway-checks-before-a-model-sees-a-prompt/) stays at the gateway in front of these models and tests its rules on a trial route. A rule per team on the address of an order is one of its next steps. I have not built it yet.

## Sources

- [Managing Blueprints in VCF Automation](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/organization-management/managing-blueprints-in-vcf-automation.html), Broadcom TechDocs
- [Installing and Configuring the Argo CD Service in VCF and vSphere](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/using-argo-cd-service.html), Broadcom TechDocs
- [Kubernetes AI Conformance](https://github.com/cncf/k8s-ai-conformance), CNCF on GitHub (folders v1.36/vks and v1.37/vks)
- [VKS Add-ons Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vks-addons-release-notes.html), Broadcom TechDocs (agentgateway)
- [Installing and Configuring the Secret Store Service](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/using-secret-store-service-with-vsphere-supervisor.html), Broadcom TechDocs
- [VCF Infrastructure Services (VIS) Appliance for VCF 9.1 Lab/PoC](https://williamlam.com/2026/07/vcf-infrastructure-services-vis-appliance-for-vcf-9-1-lab-poc.html), William Lam
- NVIDIA Run:ai documentation 3.0: [GPU Memory Fractions](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/resource-optimization/gpu-fractions/memory-fractions)
- ORAS: [Introduction](https://oras.land/docs/) and [oras pull](https://oras.land/docs/commands/oras_pull/)
- ArgoCD: [Resource hooks](https://argo-cd.readthedocs.io/en/stable/user-guide/resource_hooks/), [Sync Phases and Waves](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/), [Projects](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/)
- agentgateway: [Rate limiting for LLMs](https://agentgateway.dev/docs/kubernetes/1.3.x/documentation/llm/rate-limit/) (page for 1.3.x)
- [vLLM](https://docs.vllm.ai/en/latest/) and [llama.cpp](https://github.com/ggml-org/llama.cpp)
