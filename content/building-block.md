---
title: "The Enterprise Private AI Building Block"
date: 2026-11-26T09:16:57+01:00
lastmod: 2026-12-26T00:00:00+01:00
draft: false
url: /building-block/
written_with_claude: true
cover:
  image: "/images/covers/building-block-technical.jpg"
  alt: "The Enterprise Private AI Building Block"
  hiddenInSingle: true
ShowToc: true
ShowReadingTime: false
ShowBreadCrumbs: false
summary: "This page describes a hardware architecture for NVIDIA Run:ai on VMware Cloud Foundation in building blocks. The GPUs go to the nodes of a vSphere Kubernetes Service cluster in passthrough, and every workload gets one model and one pool of instances. For two example sizes and a growth path it shows which models and how many requests fit into the GPU memory. It covers technical aspects only. Documented values, assumptions and model values are marked separately."
---

<style>.post-content table{font-size:.9em}.post-content table th,.post-content table td{padding:6px 9px}@media (max-width:500px){.post-content table{font-size:.76em}.post-content table th,.post-content table td{padding:4px 5px!important;min-width:0!important}}</style>

**Edition 3, 19 December 2026.** **Data from:** 25 and 26 November 2026, 11 and 12 December 2026 and 18 December 2026. **Next check:** end of January 2027.

> **New in this edition:** a section on [where the agents run](#where-do-the-agents-run), the part of the platform next to the GPUs. The [change log](#change-log) lists all editions.

In most Private AI projects today, hardware is the first question. There are many ways to build such a platform, and discussions at work keep showing me new options.

On this page I think in building blocks. I describe one hardware architecture and what each choice in it means: NVIDIA Run:ai on VMware Cloud Foundation (VCF). The GPUs go to the worker nodes of a vSphere Kubernetes Service (VKS) cluster in passthrough. I call such a node a VKS node on this page. Run:ai places the models on them, and every workload gets one model and one pool of instances. For this hardware I ask the same question as before: what can run on it, from a chatbot to coding agents. The market changes fast: new accelerators and servers appear in the Broadcom Compatibility Guide, and new open-weight models are published. So I update the page in numbered editions, and the change log at the end says what changed.

I work as a Solutions Architect at Broadcom. This page is my personal view and not an official statement from Broadcom. It is not a sizing for your workload and not a recommendation to buy.

In my lab this stack runs on a single server with one small RTX A5000. That shows how the software works: the GPU in passthrough on a VKS node, Run:ai with GPU fractions, a gateway in front. It does not show what a large installation looks like. This page adds the larger view: the same stack in two sizes, based on VCF 9.1. The starter block has three servers with two GPU cards each. The building block has eight servers with four GPU cards each. The sizes are examples to calculate with. With servers that can take eight cards, the first size can grow into the second, and beyond it.

This page covers technical aspects only: which workloads and open-weight models fit, how many requests fit into the GPU memory, and what passthrough means for the virtual machine. It has no prices and no cost calculation. The calculated values come from public data sheets and from my own assumptions.

## Where do the agents run?

When people talk about AI infrastructure, they mostly talk about the GPU servers. They are the most expensive part, and most of this page is about them as well. But an agent does not run on a GPU. The GPU answers a model call. The agent itself runs in another place, and that place has to be secure, fast and ready for many agents at once.

A chatbot works in one pass: a prompt goes to the model, the model answers once, and a person reads the answer. An agent works in a loop. It calls the model, the model asks for a tool, the agent runs the tool, sends the result back and calls the model again. Between the calls the agent keeps its state, and it often waits for a tool, a build or a person. The VCF blog post [VCF Delivers Native Kubernetes and Agentic AI on the Infrastructure You Already Own](https://blogs.vmware.com/cloud-foundation/2026/12/11/vcf-delivers-native-kubernetes-and-agentic-ai-on-the-infrastructure-you-already-own/) of 11 December 2026 links a talk from Tech Field Day at KubeCon North America 2026. Its first slide shows the same comparison under the title "The past: one prompt, one pass, one answer".

<picture><source media="(max-width: 700px)" srcset="/images/private-ai-building-block/agents-portrait-light.svg"><img src="/images/private-ai-building-block/agents-light.svg" alt="Where the agents run and where the models run, on one vSphere Kubernetes Service cluster on VMware Cloud Foundation. On top a gateway with identity and a token budget per team, one route per workload and egress through one path. On the left the agents on VKS nodes without GPUs: short sessions that run for seconds, coding agents that run for minutes with one workspace per issue, long-running agents that run for hours with CI runners and test environments, and tools and MCP servers. Below them many dots for 1,000 or 10,000 sessions, each with its own sandbox, a network rule that denies by default and its own secrets. On the right the models on VKS nodes with GPUs in passthrough: NVIDIA Run:ai with one pool each for coding agents, agents, chatbot, RAG and long context. Between both columns the agent loop through the gateway: model call, answer, tool call, result, then the next call. Below a VKS cluster with a cluster or namespace per team, and ESX hosts on VCF with CPU servers for the agents and GPU servers for the models." loading="lazy"></picture>

Agents differ in how long they run:

| Kind of agent | Runs for | What it needs next to the model |
|---|---|---|
| Short session, for example a chat with tools | seconds | a small process that keeps its state |
| Coding agent on one issue | minutes | a workspace with the code and a runner for the tests |
| Long-running agents in the software development lifecycle | hours, around the clock | development environments, continuous integration (CI) runners, test environments |

In my lab a coding agent takes an issue from a Git server and opens a pull request. From the label on the issue to the pull request it took 139 to 190 seconds in ten runs, with 10 to 33 model calls per run. In each run the agent sent 83 to 131 times more tokens to the models than it got back. A run is a loop around the model: reading code, running tools and waiting for results. *Measured on 18 December 2026 on one host with one RTX A5000, in ten runs. In each run three of the calls went to a small model on CPU and the others to the model on the GPU.*

With 1,000 or 10,000 such agents, each one a session of its own, the runtime around the models becomes a part of the platform of its own. It needs:

- **A boundary per agent:** its own sandbox, a network rule that denies everything by default, and its own secrets.
- **Controlled egress:** tools and the internet only through a defined path.
- **Identity and a budget per team** at the gateway.
- **Room for many waiting sessions.** A waiting agent holds memory and uses little CPU, so memory is the main limit for these sessions.
- **A way to start, pause and resume** sessions.
- **Visibility:** tokens per team and model calls per agent.

On VCF the agents and the models can run on the same platform. The agents run on VKS nodes without GPUs, the models on the VKS nodes with GPUs, and the gateway connects both. These are the building blocks that VCF offers for this runtime:

- **A VKS cluster or a namespace per team**, each with its own quota.
- **vSphere Pods** for code that an agent wrote. A vSphere Pod runs as a small virtual machine with its own kernel.
- **Network isolation** per virtual private cloud (VPC) with VMware NSX, and network rules inside the VKS cluster.
- **Self-service from VCF Automation**, so a team orders its workspace from a catalog.

The VCF blog post above describes an open-source reference architecture for agents on VKS. It uses three rings of isolation: gVisor sandboxes, which run in user space, VKS nodes as virtual machines and network policies that deny traffic by default. The post [Running Agent Substrate on VMware vSphere Kubernetes Service](https://blogs.vmware.com/cloud-foundation/2026/11/10/running-agent-substrate-on-vmware-vsphere-kubernetes-service/) of 10 November 2026 shows how waiting agents are paused and resumed on VKS. The post states that the artifacts are not officially supported and are meant for demonstration only.

The sizes on this page cover the GPU side. The CPU side for the agents is not part of them yet. I plan to add it when I have measured values for it.

## Why this page is calculated and not tested

On this blog I usually build something in my lab first and then write about it. This page is the exception, and I want to say that openly. In my lab this stack runs on one card, and I cannot test a rack with 32 cards. I therefore decided to calculate the larger sizes instead of leaving them out.

This is how the page is made. I chose the architecture, the workloads and the assumptions. I contribute what I know about architectures, use cases, implementation, operations and operating models in large companies. Claude and I did the research together, covering data sheets, the compatibility guide, model cards and public studies. Claude also built the calculation model with me. I checked the sources and the results.

The first versions of this page also gave numbers of concurrent users for every size. I took them off the page on 17 December 2026. They came from my calculation model for speed, and this model is not compared with measurements yet. Earlier on the same day the numbers had fallen by more than half when the model began to count the time for reading the input. A number that moves this much is not solid enough for this page. The page now shows what follows from data sheets and model configurations: which models fit, how much memory a request needs and how many requests fit. I am comparing the speed model with published measurements and plan a measurement in my lab. After that the user numbers come back as ranges, together with the distance between the model and the measurements.

## The official source

Support for hardware on VMware Cloud Foundation is documented in the [Broadcom Compatibility Guide](https://compatibilityguide.broadcom.com/) and in the Broadcom documentation, not on this page. I do not copy the guide here, because a copy gets old. Where this page mentions the guide, it links to it, and the guide has the current state.

For servers with GPUs the guide has the program ["AI Ready Node"](https://compatibilityguide.broadcom.com/search?program=aiserver&persona=live). It lists pairs of a server and a GPU. Each entry names the card, the highest number of cards, the releases of the ESX hypervisor and what it says about NVIDIA vGPU and DirectPath, which is the name for passthrough there. The guide writes "ESXi" for the hypervisor. For this page the DirectPath part of an entry is the one that counts. I would like to test each of these servers thoroughly and run it at its limits. I cannot do that, so the values on this page are modelled at most, not measured.

As examples, and not as a full list: when I read the program on 26 November 2026, it had entries with up to eight PCIe cards for the Cisco UCS C845A M8, the Dell PowerEdge XE7740 and XE7745, the HPE ProLiant Compute DL380a Gen12 and the Lenovo ThinkSystem SR675 V3. The order is alphabetical. The guide has the current list.

Three things about an entry in the guide:

- An entry applies to the CPU series it names.
- If a pair of server and card is not in the program, that says nothing about whether the pair works. The server vendor can say more.
- Storage has its own program in the guide (vSAN ReadyNode). A configuration with vSAN involves both programs.

Run:ai on VCF also has official sources. The VCF blog post [Deploying NVIDIA Run:ai on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/07/31/deploying-nvidia-runai-on-vmware-cloud-foundation/) of 31 July 2026 and the [technical paper](https://www.vmware.com/docs/vmw-private-ai-nvidia-run-ai-technical-paper) behind it describe the setup and its tests. Since VCF 9.1.2 the [AI infrastructure quickstart](https://blogs.vmware.com/cloud-foundation/2026/11/24/automate-day-0-ai-deployment-with-ai-infrastructure-quickstart-in-vcf-9-1-2/) builds a GPU cluster with passthrough and a VKS cluster on it in a guided workflow.

## How to read this page

Every number on this page has one of three labels.

- **Documented:** I read it in a public source, and the source and the date are named. Examples are a value from a data sheet or a statement in the Broadcom documentation. The source stays the authority, and it can change after the date I name.
- **Assumption:** I set the number myself. Examples are the power draw of a server without cards or the context of a chat request.
- **Model value:** I calculated it from documented numbers and assumptions. Nothing on this page is measured on this hardware. The measurements from my lab are in the posts, and they come from one RTX A5000 with 24 GB.

The documented parts can be checked in the public sources named next to them. The model values show the order of magnitude. The supported configuration of a server comes from the server vendor, and numbers for a specific workload come from a measurement with that workload.

## The stack in one picture

<picture><source media="(max-width: 700px)" srcset="/images/private-ai-building-block/stack-portrait-light.svg"><img src="/images/private-ai-building-block/stack-light.svg" alt="The stack in five layers from top to bottom. Layer 1: a gateway with one address for all teams, an API key and a token budget per team, and one route per workload. Layer 2: NVIDIA Run:ai with five pools, one each for coding agents, agents, chatbot, RAG and long context, each with one model and one pool of instances. Layer 3: a vSphere Kubernetes Service cluster with one VKS node per server, and each VKS node gets all GPUs of its server. Layer 4: the ESX host with the GPUs in passthrough, so the VKS node owns the GPUs, its memory is fully reserved and there is no vMotion for it. Layer 5: two kinds of server, a server with 2, 4 or 8 PCIe cards and an HGX system with 8 GPUs on one board that all go to one VKS node." loading="lazy"></picture>

The picture reads from the bottom to the top:

- **Server and GPUs.** A server holds two, four or eight GPUs as PCIe cards. The other kind is an HGX system with eight GPUs on one board (NVIDIA HGX), which is the high-end variant.
- **ESX host.** The ESX hypervisor gives the GPUs to a virtual machine in passthrough (DirectPath I/O). The virtual machine uses the cards directly.
- **VKS cluster.** The virtual machine is a worker node of a VKS cluster, a VKS node. I chose one VKS node per GPU server, and this node gets all GPUs of the server. Then all cards of a server stay available for one model instance. The other option is several smaller VKS nodes per server, and an instance is then limited to the cards of its node.
- **NVIDIA Run:ai.** Run:ai sees the GPUs of all VKS nodes and places the model instances on them. An instance uses one, two, four or eight whole GPUs. A small model can also get a share of one GPU, which Run:ai calls a [GPU fraction](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/resource-optimization/gpu-fractions/memory-fractions).
- **Gateway.** One address in front of all models. It checks an API key for each team, counts tokens against a budget and has one route per workload.

I chose passthrough only for this architecture. Run:ai shares the GPUs in Kubernetes, so I keep the layer below it simple: the hypervisor passes whole cards, and only Run:ai decides who gets which part of a GPU. The other option is a virtual GPU from the hypervisor. It keeps vMotion for the VKS node, and it adds a second layer that shares the card. The section [Other ways to share a GPU](#other-ways-to-share-a-gpu) says where I describe it.

I built these layers in my lab on one RTX A5000 and measured them there. The three posts start with [NVIDIA Run:ai and agentgateway on vSphere Kubernetes Service](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/). Everything on this page that is larger than one card is calculated.

## Two sizes: the starter block and the building block

| | Starter block | Building block |
|---|---|---|
| Servers | 3, in one cluster | 8, in one cluster |
| GPU cards per server | 2, as PCIe cards | 4, as PCIe cards, in a server that can take 8 |
| Cards in total | 6 | 32 |
| VKS nodes with GPUs | 3, each with 2 cards | 8, each with 4 cards |
| Reserve | one server (2 of 3 share the load) | one server (7 of 8 share the load) |
| Power | about 2.7 kW per server, about 9 kW in total | about 3.9 kW per server, about 32 kW in total |

Both sizes use the same parts:

| | |
|---|---|
| Card, variant 1 | NVIDIA RTX PRO 6000 Blackwell Server Edition, 96 GB |
| Card, variant 2 | NVIDIA H200 NVL, 141 GB |
| Platform | VCF 9.1 |
| GPU access | passthrough (DirectPath I/O) to the VKS nodes |
| Scheduling and GPU sharing | NVIDIA Run:ai, with GPU fractions for small models |
| Host network | 2 ports of 100 Gigabit Ethernet per server, two switches. It carries management, vMotion, storage and the requests to the models. |
| Optional second network | a network with 200 or 400 Gbit/s per port for models that run across several servers, see below. |

The power values are model values. The inputs are under "Method and sources".

Below I call the two card variants RTX and H200. "RTX PRO 6000" always means the Blackwell Server Edition on this page.

The starter block is an example of a small, complete setup: three servers, so that one of them can be the reserve, and two cards in each. I see two options to build it:

- **Option 1: small servers.** These are servers with room for two to four of these cards, often of the usual 2U size (two rack units high). The compatibility guide has the current entries. They need less space and power. They do not grow to eight cards, and a model that needs four cards for one instance may not fit into one server.
- **Option 2: servers that can take eight cards, with two cards each.** The server is larger at the start. The same servers then grow to the building block and to eight cards each, so no hardware is replaced on the way.

For the building block I chose four cards per server, in a server that can take eight. Eight cards per server is the other option. This is what each option means:

- **Power.** A server with four of these cards draws about 3.9 kW in my model, a server with eight about 6.3 kW. That is the power the rack supplies and cools.
- **Failure of a server.** For the same 32 cards, eight servers with four cards each lose one eighth of the cards when one server fails. Four servers with eight cards each lose one quarter. With one server as reserve, the reserve is one eighth of the cards in the first case and one quarter in the second.
- **Large models.** As long as there is no second network, an instance of a model stays inside one server. A model that needs eight cards then fits only into a server with eight cards.
- **Growth.** With four cards per server, four slots stay free for more cards. With eight cards per server, all slots are in use.

## What should run: one model and one pool per workload

*Assumption. The five profiles are my own round numbers. One of them leans on a public study, which is named below.*

For me the hardware question starts with the workloads. I look at five of them. I chose to give each workload its own model and its own pool of instances behind its own route at the gateway, so each workload can be sized, measured and limited on its own. A pool does not share its instances with another pool. The other option is one large model for all workloads. That means fewer pools to run, and the heaviest workload then sets the size of every instance.

| Workload | Context per request | What the requests look like |
|---|---:|---|
| Coding agents | 65,536 tokens | long prompts with code, many calls in a row |
| Agents and workflows | 32,768 tokens | tool calls over many steps |
| Chatbot and assistant | 4,096 tokens | short dialogs, pauses while people read and type |
| Retrieval-augmented generation (RAG) and search | 16,384 tokens | a question with passages from documents |
| Long-context analysis | 262,144 tokens | contracts, case files, whole code bases |

**Context per request** is the memory the model keeps for one running request: the prompt and the answer so far. It decides how many requests fit into the GPU memory next to the weights.

The context of the coding agents leans on a public study of GitHub Copilot traces, which reports a median prompt of 61,000 tokens for one call. The study is named under "Method and sources". The other context values are my assumptions. Your own values will differ. A capacity calculation needs more inputs for each workload: the output per request, the share of the input that comes from a prefix cache, and the share of users with a running request. I am collecting these from published traces and do not show my own assumptions for them here.

Each workload gets a model. I use two sets of models, because the larger models do not fit into a server with two or four cards:

| Workload | Model in the starter block and the building block | Model on HGX systems |
|---|---|---|
| Coding agents | Qwen3-Coder-30B-A3B | Qwen3-Coder-480B-A35B |
| Agents and workflows | gpt-oss-120b | DeepSeek-V3.1 |
| Chatbot and assistant | Qwen3-32B | gpt-oss-120b |
| RAG and search | Qwen3-32B | Qwen3-32B |
| Long-context analysis | Qwen3-Coder-30B-A3B | Qwen3-Coder-480B-A35B |

The choice of models is an example to calculate with, and not an assessment of the models. HGX systems are described in the section "From the starter block to an HGX system" below.

Small models next to the language models are not in the pools: an embedding model and a reranker for RAG, or a speech model. They need a share of a card and not a whole card. This is where the GPU fractions of Run:ai come in. In my lab Gemma 4 12B ran on 50 % of one RTX A5000 and Whisper on 25 % of the same card, both placed by Run:ai. That is measured, and the numbers are in the [first Run:ai post](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/).

## Which open-weight models fit

*Documented and model value. A number in bold is in the [list of supported models for NVIDIA NIM, the inference microservices of NVIDIA](https://docs.nvidia.com/nim/large-language-models/latest/supported-models.html) or on the model card, as read on 26 November 2026. All other numbers are calculated.*

The rule for the calculated values: a model counts as fitting only if it fits completely into the memory of the GPUs. I take the size of the weights times 1.15, and that must fit into 92 % of the memory of the GPUs. The factor 1.15 and the 92 % are my assumptions. The table shows the smallest number of GPUs (1, 2, 4 or 8) for one instance of the model. It has one column for each of four NVIDIA GPUs: the two PCIe cards of both sizes, and the B200 with 180 GB and the B300 with 270 GB, which come in HGX systems. One instance on the smallest number of GPUs serves only a few requests at the same time.

| Model | Weights | RTX PRO 6000 | H200 NVL | B200 | B300 |
|---|---|---:|---:|---:|---:|
| gpt-oss-20b | as published | 1 | **1** | 1 | 1 |
| Qwen3.8-27B | 8-bit, 31 GB | 1 | **1** | 1 | 1 |
| Qwen3-Coder-30B-A3B | 8-bit, 31 GB | 1 | 1 | 1 | 1 |
| Gemma 4 31B | 4-bit, 18 GB | **1** | 1 | 1 | 1 |
| Qwen3-32B | 8-bit, 33 GB | 1 | 1 | 1 | 1 |
| Llama 3.3 70B | 8-bit, 78 GB | 2 | **2** | 1 | 1 |
| gpt-oss-120b | as published | 1 | **1** | 1 | 1 |
| Qwen3.5-122B | 8-bit, 138 GB | 2 | **2** | 1 | 1 |
| Mistral Medium 3.5 128B | 8-bit, 141 GB | 2 | 2 | 1 | 1 |
| Qwen3-235B-A22B | 8-bit, 235 GB | 4 | 4 | 2 | 2 |
| GLM-4.5 | 8-bit, 355 GB | 8 | 4 | 4 | 2 |
| Qwen3.5-397B | 8-bit, 443 GB | 8 | **4** | 4 | 4 |
| Qwen3-Coder-480B-A35B | 8-bit, 480 GB | 8 | 8 | 4 | 4 |
| DeepSeek-V3.1 | 8-bit, 671 GB | more than 8 | 8 | 8 | 4 |
| GLM-5.2 | 8-bit, 756 GB | more than 8 | **8** | 8 | 4 |
| Kimi K2 | 8-bit, 1,000 GB | more than 8 | more than 8 | 8 | 8 |

The rule looks only at memory. Whether an inference server supports a model and a weight format on a GPU is a separate check with the documentation of the vendor. For Llama 3.3 70B the NVIDIA list names two H200 NVL cards, and I show that number. By memory alone one card would be enough.

The models with their size and licence (B = billion parameters):

| Model | Parameters | Licence |
|---|---:|---|
| [gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b) | 21B | Apache 2.0 |
| [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) | 27.8B | Apache 2.0 |
| [Qwen3-Coder-30B-A3B](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct) | 30.5B | Apache 2.0 |
| [Gemma 4 31B](https://huggingface.co/google/gemma-4-31b-it) | 30.7B | Apache 2.0 |
| [Qwen3-32B](https://huggingface.co/Qwen/Qwen3-32B) | 32.8B | Apache 2.0 |
| [Llama 3.3 70B](https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct) | 70.6B | Llama 3.3 Community |
| [gpt-oss-120b](https://huggingface.co/openai/gpt-oss-120b) | 117B | Apache 2.0 |
| [Qwen3.5-122B](https://huggingface.co/Qwen/Qwen3.5-122B-A10B) | 125B | Apache 2.0 |
| [Mistral Medium 3.5 128B](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B) | 128B | Modified MIT |
| [Qwen3-235B-A22B](https://huggingface.co/Qwen/Qwen3-235B-A22B) | 235B | Apache 2.0 |
| [GLM-4.5](https://huggingface.co/zai-org/GLM-4.5) | 355B | MIT |
| [Qwen3.5-397B](https://huggingface.co/Qwen/Qwen3.5-397B-A17B) | 403B | Apache 2.0 |
| [Qwen3-Coder-480B-A35B](https://huggingface.co/Qwen/Qwen3-Coder-480B-A35B-Instruct) | 480B | Apache 2.0 |
| [DeepSeek-V3.1](https://huggingface.co/deepseek-ai/DeepSeek-V3.1) | 671B | MIT |
| [GLM-5.2](https://huggingface.co/zai-org/GLM-5.2) | 753B | MIT |
| [Kimi K2](https://huggingface.co/moonshotai/Kimi-K2-Instruct) | 1,000B | Modified MIT |

I only name the licences. I do not assess them. Please read the licence of a model before you use it.

Models up to about 130 billion parameters fit on one or two PCIe cards. A model that needs eight cards has three options. The first is a server with all eight slots in use, which is the stage called Expansion below. The second is an HGX system. The third is to spread the model over two servers of the building block. That uses the optional second network, which has its own section below. The starter block has only 6 cards, so a model that needs 8 cards does not fit into it.

## How many requests fit into the memory

*Calculated from model configurations and data sheets. Memory only. This section says nothing about speed.*

A running request keeps a cache for its context in the GPU memory, next to the weights of the model. The size of this cache follows from the configuration of the model: the number of layers, the number of attention heads for keys and values, and their size. So it can be calculated for every model without a measurement. I calculate with an 8-bit cache. If the inference server keeps the cache in 16-bit, the memory per request doubles.

The table shows one instance on one card, with the models of the starter block and the building block and the context of each workload from the table above. The rule: the weights plus 3 % go into the memory first, each GPU keeps 10 % of its memory plus 4 GB free, and the rest is for the requests. The 3 % and the free part are my assumptions. The model table above uses a simpler rule, because it only decides whether a model fits at all.

| Workload | Model | Cache per request | Requests on one RTX PRO 6000 | Requests on one H200 NVL |
|---|---|---:|---:|---:|
| Coding agents | Qwen3-Coder-30B-A3B | 3.2 GB | 15 | 28 |
| Agents | gpt-oss-120b | 0.6 GB | 30 | 97 |
| Chatbot | Qwen3-32B | 0.5 GB | 90 | 165 |
| RAG | Qwen3-32B | 2.2 GB | 22 | 41 |
| Long context | Qwen3-Coder-30B-A3B | 12.9 GB | 3 | 7 |

The same for the large models on one HGX system, with one instance on all eight GPUs:

| Workload | Model | Cache per request | HGX H200 | HGX B200 | HGX B300 |
|---|---|---:|---:|---:|---:|
| Coding agents | Qwen3-Coder-480B-A35B | 8.3 GB | 58 | 92 | 170 |
| Agents | DeepSeek-V3.1 | 1.2 GB | 31 | 62 | 132 |
| Long context | Qwen3-Coder-480B-A35B | 33.3 GB | 14 | 23 | 42 |

How to read these numbers:

- **They are an upper limit.** More requests than this do not fit into the memory at the same moment. How many requests an instance serves at a useful speed is a different question, and the answer is lower. It depends on the output speed, on the time for reading the input and on the share of the input that comes from a prefix cache. I do not give numbers for this at the moment, as described at the top of the page.
- **The context decides.** A request of the long-context analysis needs 12.9 GB and a chat request 0.5 GB. On one RTX card 3 requests of the long-context analysis fit next to Qwen3-Coder-30B-A3B.
- **A prefix cache for waiting sessions needs memory too.** The table counts running requests only. If the inference server keeps the cache of a session between two calls, that memory is not free for other requests.
- **One instance stays in one server.** All values are calculated without the second network.
- **A larger model leaves less memory for requests.** The model table above shows how many cards one instance of a larger model needs.

I plan one server as the reserve in every size. With passthrough a VKS node is not moved to another host, so the reserve is what carries a maintenance window or a failed server. "Healthy operation" means: the pools run on the other servers. The cards in those other servers are the cards that share the load. The starter block has 4 such cards and the building block 28. Five pools do not fit on four cards, so the starter block is a size for fewer than five workloads.

## From the starter block to an HGX system

*Model value. Power is the highest value for the servers and the host network. The second network is not included.*

The building block can be reached in stages. If the starter block uses servers that can take eight cards, they can be filled step by step and more servers can be added.

| Stage | Servers x cards | Cards that share the load | Power |
|---|---|---:|---:|
| Starter block | 3 x 2 | 4 | 9.1 kW |
| Pilot | 3 x 4 | 8 | 12.7 kW |
| Building block | 8 x 4 | 28 | 32.2 kW |
| Expansion | 8 x 8 | 56 | 51.4 kW |

One server is the reserve in every stage.

### The high-end variant: HGX systems

The stage after the expansion is a different kind of server: the HGX system. It is the high-end variant of this architecture, with the most memory per GPU and the fastest connection between the GPUs. Such a system from the NVIDIA HGX line has eight GPUs on one board, and they are connected by NVLink switches. On this page such a system goes to one VKS node as a whole: one virtual machine with all eight GPUs in passthrough. An HGX system is not filled step by step, and it does not hold other cards. The compatibility guide has the current entries for these systems in the program "AI Ready Node", and each entry says what it lists for DirectPath.

I calculate with three kinds of HGX system, each time eight systems, of which seven share the load:

| System | Memory per GPU | Memory of one system | Power of 8 systems |
|---|---:|---:|---:|
| HGX H200 | 141 GB | 1,128 GB | 83 kW |
| HGX B200 | 180 GB | 1,440 GB | 115 kW |
| HGX B300 | 270 GB | 2,160 GB | 113 kW |

The large models of the model sets above need such a system: Qwen3-Coder-480B-A35B for the coding agents and the long context, and DeepSeek-V3.1 for the agents. The memory section above shows how many requests fit next to them.

Where the values for the HGX systems come from:

- **Memory per GPU.** The [NVIDIA product page of the H200](https://www.nvidia.com/en-us/data-center/h200/) names 141 GB. The [page of the DGX B200](https://www.nvidia.com/en-us/data-center/dgx-b200/) names 1,440 GB for eight GPUs. The 270 GB of the B300 are part of the system name in the compatibility guide, as read on 11 December 2026.
- **Power.** For the B200 and the B300 I use the values NVIDIA names for its own systems, the DGX B200 (14.3 kW) and the [DGX B300](https://www.nvidia.com/en-us/data-center/dgx-b300/) (about 14 kW). A system of another vendor can differ. For the HGX H200 I use the highest input NVIDIA names for the DGX H200 in its [user guide](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) (10.2 kW), as read on 23 December 2026.

Five things that the stages depend on:

- The tables count only the GPU servers. The Broadcom documentation states the minimum number of hosts for a cluster.
- Whether a server is offered with two or four cards instead of eight is something the server vendor can confirm.
- Larger models become possible with the HGX system. This is the main difference to the PCIe stages.
- An HGX system that fails takes eight GPUs and every instance on them with it.
- The starter block is the first stage where real load can be measured: context per request, running requests and output speed. Measured values can then replace my assumptions.

## What passthrough means for the virtual machine

*From my lab and from my preparation for the session CLOB1084 at VMware Explore on Tour Frankfurt in October 2026. The linked posts name the sources.*

In this architecture the VKS node of the VKS cluster is a virtual machine that owns its GPUs. These points shape it:

- **One VKS node per server, with all its cards.** That is my choice for this page, as described in the stack section. A VKS node with four cards can run one instance on four cards, two instances on two cards or four instances on one card. Run:ai decides this when it places the instances.
- **Memory is fully reserved.** DirectPath I/O requires that. The memory of the VKS node is not available to other virtual machines on the host.
- **Large cards use 64-bit memory-mapped I/O.** In my lab one card with 24 GB already needed two extra settings for it in the VM class. The value grows with the memory of all cards in the virtual machine.
- **The GPU driver runs in the VKS node.** The NVIDIA GPU Operator installs it in the cluster. The ESX host needs no GPU driver for passthrough.
- **The devices bind the VKS node to its server.** There is no vMotion for it.

Passthrough changes the operating model more than it changes the hardware. These are the points I would go through with an operations team first:

- **Maintenance of a host.** The VKS node is switched off and not moved. Its instances start again on other VKS nodes if GPUs are free there. This is what the reserve server in both sizes is for.
- **Updates of the VKS nodes.** A new node cannot start next to the old one, because the old one holds the cards. In my lab the GPU node pool therefore rolls with `maxSurge: 0`: the old node goes first, then the new one gets the card.
- **Sharing happens in Kubernetes.** The hypervisor passes whole GPUs. Run:ai then gives a workload whole GPUs or a fraction of one. Quotas for teams and projects are also set in Run:ai.
- **Only GPU workloads on the VKS nodes with GPUs.** In my lab the GPU node pool has a taint, so other pods run on the system nodes.

The details are in [the first Run:ai post](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/), in [GPU architecture for model serving on VMware Cloud Foundation](/posts/gpu-architecture-for-model-serving-on-vcf/) and in [part 3 of my earlier lab series](/posts/rtx-a5000-behind-the-same-service-name/).

## Optional: a second network for models across servers

*Documented and assumption. The design is from public Broadcom sources. The numbers of adapters and switches for the building block are my assumptions.*

The host network is all a block needs as long as every instance runs inside one server. All values above are calculated that way. A model that needs more GPUs than one server holds can be spread over several servers. This is called distributed inference. In the building block that is every model that needs eight cards, for example Qwen3-Coder-480B-A35B. The GPUs then exchange data directly from server to server, and a second, faster network carries this traffic. It uses Remote Direct Memory Access (RDMA) over Converged Ethernet (RoCE) in version 2, written RoCE v2 below.

The post [Deploy VMware Private AI on HGX servers with Broadcom Ethernet Networking](https://blogs.vmware.com/cloud-foundation/2025/09/09/deploy-vmware-private-ai-on-hgx-servers-with-broadcom-ethernet-networking/) and the [white paper](https://www.vmware.com/docs/paif-hgx-brcm-eth) behind it describe such a design with Broadcom Ethernet parts:

- Broadcom adapters of the type BCM57608 with 400 Gbit/s in the servers.
- Switches with the Broadcom Tomahawk 5 chip.
- The GPUs and the adapters are given to the virtual machine with DirectPath I/O.
- Inference across several servers with NVIDIA NIM and with vLLM.

The paper uses servers with an HGX board. On this page I apply the same design to the PCIe servers of the building block. That step is my assumption.

| Part | What is documented | Source |
|---|---|---|
| Adapter | Broadcom BCM57608 with 2 x 200 Gbit/s or 1 x 400 Gbit/s. The guide has the current entries and drivers. | [Broadcom Compatibility Guide, program "IO Devices"](https://compatibilityguide.broadcom.com/search?program=io&persona=live) |
| Switch chip | Broadcom Tomahawk 5 with 51.2 Tbit/s in total. That equals 64 ports with 800 Gbit/s or 128 ports with 400 Gbit/s. The table below assumes a smaller switch with 32 ports of 400 Gbit/s. | [Broadcom product page](https://www.broadcom.com/products/ethernet-connectivity/switching/strataxgs/bcm78900-series) |
| Network settings | RoCE v2 needs a network without packet loss. Priority Flow Control (PFC) is one way to get it. | [Network requirements for RDMA over Converged Ethernet](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vsphere-networking/managing-network-resources/rdma/network-requirements-for-rdma-over-converged-ethernet.html) |
| Software | Distributed inference on vSphere Kubernetes Service | [Broadcom paper on distributed inference](https://www.vmware.com/docs/vcf-distributed-infer) |

What this second network needs for the building block (8 x 4) and for the expansion (8 x 8) if every server is connected:

| | 8 servers x 4 cards | 8 servers x 8 cards | Label |
|---|---:|---:|---|
| Adapters, each with 2 ports of 200 Gbit/s | 16 | 32 | assumption: one port per card, so one adapter serves two cards |
| Adapter ports and cables | 32 | 64 | follows from the row above |
| Switches with 32 ports of 400 Gbit/s | 2 | 2 | assumption: one switch port per adapter port |

With 8 cards per server the 64 adapter ports use all ports of both switches. Links between the switches and to other networks need more ports.

With this network the VKS node also gets the adapters in passthrough. Three more points then apply to the virtual machine:

- **Card and adapter on the same side of the server.** Direct transfers between an adapter and a GPU work when both sit under the same PCIe root complex, on the same Non-Uniform Memory Access (NUMA) node. The virtual machine shows the same pairing to the guest operating system.
- **At most 128 virtual CPUs in this design.** A larger virtual machine would need a virtual input-output memory management unit (IOMMU), and this design runs without one.
- **Access Control Services stay on in the ESX hypervisor.** Direct traffic between two devices is allowed for the single virtual machine, in its advanced settings. It is not switched off for the whole host.

Three consequences of this network:

- A model that runs across two servers stops when one of them fails.
- The server needs free slots for the adapters next to the GPU cards: two adapters per server with 4 cards, four adapters with 8 cards. The server vendor can confirm that.
- I have no numbers that compare one model on two servers with the same model on one server. A measurement would show the difference.

## Other ways to share a GPU

This page plans with passthrough and with Run:ai on top. There are other ways to share a GPU on VCF, from a virtual GPU (vGPU) in the hypervisor to Dynamic Resource Allocation (DRA) in Kubernetes. I describe them in [GPU sharing and partitioning techniques: from vGPU to DRA and everything in between](/posts/gpu-sharing-and-partitioning-from-vgpu-to-dra/). One measured value from my lab connects that post with this page: Gemma 4 12B with one request reached 63.9 tokens per second on a Run:ai fraction of half an RTX A5000 in passthrough, and 61 to 67 on a vGPU slice of the same size.

The Broadcom documentation also names accelerators from AMD and Intel for Private AI on VCF. They are given to a virtual machine with Enhanced DirectPath, a passthrough mode with a driver of the card vendor on the host. The posts [AI with VCF 9.1 on AMD GPUs](https://blogs.vmware.com/cloud-foundation/2026/05/05/ai-with-vcf-9-1-on-amd-gpus-build-with-open-frameworks-and-simplify-management-at-a-lower-tco/) and [Accelerating AI Workloads with Intel Gaudi 3 on VMware Cloud Foundation 9.0](https://blogs.vmware.com/cloud-foundation/2025/08/07/accelerating-ai-workloads-with-intel-gaudi-3-on-vmware-cloud-foundation-9-0/) describe them, and the compatibility guide lists them in the program ["DirectPath GPUs and Accelerators"](https://compatibilityguide.broadcom.com/search?program=sptg&persona=live). The stack and the numbers on this page apply to NVIDIA GPUs, because Run:ai is an NVIDIA product and my lab and my model use NVIDIA cards.

## What this page leaves out

This page has no prices and no cost calculation. I also do not compare adapters, switches or servers of different vendors. The control plane of the platform, storage and the management hosts are not part of the sizes.

## Method and sources

- I read the Broadcom Compatibility Guide on 26 November and on 11 December 2026 to see which programs apply. I do not copy entries from it, and the guide has the current state.
- The values of the cards come from the NVIDIA product pages of the [RTX PRO 6000 Blackwell Server Edition](https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/) (96 GB, 1,597 GB per second), the [H200](https://www.nvidia.com/en-us/data-center/h200/) (141 GB, 4.8 TB per second), [HGX](https://www.nvidia.com/en-us/data-center/hgx/) and the [DGX B200](https://www.nvidia.com/en-us/data-center/dgx-b200/) (1,440 GB and 64 TB per second for eight GPUs, 14.3 kW).
- The memory values describe a model by its layers, its attention heads and the size of its weights. I read these values in the configuration files and model cards on Hugging Face on 11 and 12 December 2026. The weights are 8-bit. The exception is gpt-oss-120b, which is calculated in the format it is published in. The cache of a request is 8-bit as well.
- My assumptions for the memory: the weights need 3 % more than their size, and each GPU keeps 10 % of its memory plus 4 GB free. The model table uses a simpler rule that is named there.
- Not on this page at the moment: numbers of concurrent users and speed values. They need a model for the output speed and for the time to read the input. I am comparing my model with published measurements first.
- Not in the memory values: the memory a prefix cache needs for waiting sessions, and the embedding and reranker models for RAG.
- The context of the coding agents leans on Liu et al., [Agentic Coding in the Wild: Characterizing GitHub Copilot Traces at Production Scale](https://arxiv.org/abs/2608.00101), arXiv 2608.00101, version 2 of 20 November 2026, read on 26 November 2026. The traces come from the coding agents of one cloud service. Other agents and other users have other values.
- Power: 600 W per PCIe card is the highest value from the data sheets. A server without cards with 1.5 kW and the two switches of the host network with 1.0 kW are my assumptions. The values for HGX systems are described in the section on HGX systems. These are the highest values, not an average over the day. Cooling and the optional second network are not included.
- Run:ai on VCF: [Deploying NVIDIA Run:ai on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/07/31/deploying-nvidia-runai-on-vmware-cloud-foundation/) with its [technical paper](https://www.vmware.com/docs/vmw-private-ai-nvidia-run-ai-technical-paper), and the NVIDIA post [NVIDIA Run:ai Is Now Open Source as Part of NVIDIA DSX AI Factory Platform](https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/).
- NVIDIA source for the models in bold: [supported models for NIM](https://docs.nvidia.com/nim/large-language-models/latest/supported-models.html).

If you find an error, please [mail me](/imprint/).

## Change log

**Edition 3, December 2026**

- New: a section on where the agents run. It describes the agent loop, how long different agents run, what the runtime around the models needs and which building blocks VCF has for it, with one measured example from my lab.
- From this edition on, changes are collected into editions. A correction is made at once and gets its own line here.
- 19 December 2026: the promise of a monthly check is off the page. The page changes in editions when the market or my lab gives a reason.
- Correction of 26 December 2026: the power of eight HGX H200 systems is 83 kW and not 65 kW. I had assumed 8 kW per system. NVIDIA names up to 10.2 kW for its own system.

**Edition 2, December 2026**

- The page now says in the first person which choices are mine. A new section explains why the page is calculated and not tested, and how I worked with Claude on it.
- The page now describes one architecture: NVIDIA Run:ai on VCF, with the GPUs in passthrough on the nodes of a VKS cluster. A picture shows the stack.
- New: five workloads, each with one model and one pool of instances. The values are calculated per workload.
- The capacity values of the first edition are replaced. They came from an earlier model that calculated one use at a time with one model of the 27B class, for example about 1,100 chat users on the building block with the RTX PRO 6000. The numbers of users that replaced them are off the page as well, as the next line says.
- 17 December 2026: the numbers of concurrent users are off the page. They were model values that are not compared with measurements yet, and they fell by more than half on that day when the model began to count the time for reading the input. The page now shows memory values: the cache per request and the number of requests that fit. The user numbers come back as ranges once the model is compared with measurements.
- Correction of 17 December 2026, replaced by the line above: the capacity values are lower than in the version I published earlier that day. The model now counts the time an instance needs to read the input of each request, with an assumed share of the input from a prefix cache. Before, it sized by memory and output speed only. Example: the building block with the RTX PRO 6000 now fits for about 350 concurrent users instead of 860, and with the H200 NVL for about 820 instead of 2,700.
- New: HGX systems with HGX H200, B200 and B300 as the stage after the expansion, and seven more models in the model table.
- The section on the virtual machine moved up and now covers passthrough for the VKS nodes in general.
- Virtual GPUs and the accelerators from AMD and Intel are now a short section near the end. The table with a PCIe card of each partner and the AMD and Intel columns of the model table are gone.
- Naming: the page uses the name AI Services in VCF instead of Private AI Services, as the [Broadcom product page](https://www.vmware.com/products/cloud-infrastructure/vcf-private-ai-services) does.

**Edition 1, November 2026**

- First edition with two card variants, two sizes (starter block and building block), open-weight models, a capacity model, four stages and power values.
- Accelerators from AMD, Intel and NVIDIA, with a PCIe card of each partner in the model table.
- Second network: a section describes an optional second network for models across servers.
- The page covers technical aspects only.
- Correction: the capacity values for the RTX PRO 6000 are lower than in the first version. The compute value I used for this card was not on the same basis as the value for the H200 NVL, so I replaced it. The agent values are now shown as a range, and the values for the H200 NVL are described as an upper limit.
