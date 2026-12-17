---
title: "The Enterprise Private AI Building Block"
date: 2026-11-26T09:16:57+01:00
lastmod: 2026-12-17T00:00:00+01:00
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
summary: "This page describes a hardware architecture for NVIDIA Run:ai on VMware Cloud Foundation in building blocks. The GPUs go to the nodes of a vSphere Kubernetes Service cluster in passthrough, and every workload gets one model and one pool of instances. For two example sizes and a growth path it shows what can run on the hardware. It covers technical aspects only. Documented values, assumptions and model values are marked separately. I check it about once a month."
---

<style>.post-content table{font-size:.9em}.post-content table th,.post-content table td{padding:6px 9px}@media (max-width:500px){.post-content table{font-size:.76em}.post-content table th,.post-content table td{padding:4px 5px!important;min-width:0!important}}</style>

**Last updated:** 17 December 2026. **Data from:** 25 and 26 November 2026 and 11 and 12 December 2026. **Next check:** end of January 2027.

In most Private AI projects today, hardware is the first question. There are many ways to build such a platform, and discussions at work keep showing me new options.

On this page I think in building blocks. I describe one hardware architecture and what each choice in it means: NVIDIA Run:ai on VMware Cloud Foundation (VCF). The GPUs go to the worker nodes of a vSphere Kubernetes Service (VKS) cluster in passthrough. I call such a node a VKS node on this page. Run:ai places the models on them, and every workload gets one model and one pool of instances. For this hardware I ask the same question as before: what can run on it, and how much, from a chatbot to coding agents. The market changes fast: new accelerators and servers appear in the Broadcom Compatibility Guide, and new open-weight models are published. So I check the page about once a month, and the change log at the end says what changed.

I work as a Solutions Architect at Broadcom. This page is my personal view and not an official statement from Broadcom. It is not a sizing for your workload and not a recommendation to buy.

In my lab this stack runs on a single server with one small RTX A5000. That shows how the software works: the GPU in passthrough on a VKS node, Run:ai with GPU fractions, a gateway in front. It does not show what a large installation looks like. This page adds the larger view: the same stack in two sizes, based on VCF 9.1. The starter block has three servers with two GPU cards each. The building block has eight servers with four GPU cards each. The sizes are examples to calculate with. With servers that can take eight cards, the first size can grow into the second, and beyond it.

This page covers technical aspects only: which workloads and open-weight models fit, what my model says the sizes can handle, and what passthrough means for the virtual machine. It has no prices and no cost calculation. The calculated values come from public data sheets and from my own assumptions.

## Why this page is calculated and not tested

On this blog I usually build something in my lab first and then write about it. This page is the exception, and I want to say that openly. In my lab this stack runs on one card, and I cannot test a rack with 32 cards. I therefore decided to calculate the larger sizes instead of leaving them out.

This is how the page is made. I chose the architecture, the workloads and the assumptions. I contribute what I know about architectures, use cases, implementation, operations and operating models in large companies. Claude and I did the research together, covering data sheets, the compatibility guide, model cards and public studies. Claude also built the calculation model with me. I checked the sources and the results.

One measurement would replace most of the model values: one of the models on this page on one or two of these cards, with requests of the size the workloads use. Until I can make such a measurement, the values on this page stay labelled as model values.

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
- **Assumption:** I set the number myself. Examples are the power draw of a server without cards or the share of users with a running request.
- **Model value:** I calculated it from documented numbers and assumptions. Nothing on this page is measured on this hardware. The measurements from my lab are in the posts, and they come from one RTX A5000 with 24 GB.

The documented parts can be checked in the public sources named next to them. The model values show the order of magnitude and how it moves from month to month. The supported configuration of a server comes from the server vendor, and numbers for a specific workload come from a measurement with that workload.

## The stack in one picture

<picture><source media="(max-width: 700px)" srcset="/images/private-ai-building-block/stack-portrait.svg"><img src="/images/private-ai-building-block/stack.svg" alt="The stack in five layers from top to bottom. Layer 1: a gateway with one address for all teams, an API key and a token budget per team, and one route per workload. Layer 2: NVIDIA Run:ai with five pools, one each for coding agents, agents, chatbot, RAG and long context, each with one model and one pool of instances. Layer 3: a vSphere Kubernetes Service cluster with one VKS node per server, and each VKS node gets all GPUs of its server. Layer 4: the ESX host with the GPUs in passthrough, so the VKS node owns the GPUs, its memory is fully reserved and there is no vMotion for it. Layer 5: two kinds of server, a server with 2, 4 or 8 PCIe cards and an HGX system with 8 GPUs on one board that all go to one VKS node." loading="lazy"></picture>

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
| GPU access | passthrough (DirectPath I/O) to the VKS VKS nodes |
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

| Workload | Context (tokens) | Output (tokens) | Input from cache | Users with a running request | Target (tokens per second) |
|---|---:|---:|---:|---:|---:|
| Coding agents | 65,536 | 600 | 80 % | 70 % | 40 |
| Agents and workflows | 32,768 | 300 | 70 % | 80 % | 25 |
| Chatbot and assistant | 4,096 | 300 | 50 % | 20 % | 20 |
| Retrieval-augmented generation (RAG) and search | 16,384 | 400 | 30 % | 25 % | 20 |
| Long-context analysis | 262,144 | 1,000 | 50 % | 50 % | 10 |

How to read the columns:

- **Context** is the memory the model keeps for one running request: the prompt and the answer so far. It decides how many requests fit into the GPU memory next to the weights. In my model the input of a request is as long as its context.
- **Output** is the number of tokens the model writes for one request. A short answer means many requests per hour, and every request has to read its input first.
- **Input from cache** is the share of the input that the inference server has already read for an earlier request of the same session and keeps in a prefix cache. This is the front part of the context, which the server does not read again. It reads only the rest.
- **Users with a running request** is the share of the concurrent users of a workload that have a request running at the same moment. A coding agent calls the model almost all the time. A person in a chat reads and types in between.
- **Target** is the output speed that one running request still gets when the instance is full.

The context of the coding agents leans on a public study of GitHub Copilot traces, which reports a median prompt of 61,000 tokens for one call. The study is named under "Method and sources". All other values in the table are my assumptions. Your own values will differ. The share of the input that comes from a cache is the least certain of them. It depends on how an application builds its prompts, how long the server keeps the cache of a session, and whether the next request of a session reaches the same instance.

Each workload gets a model. I use two sets of models, because the larger models do not fit into a server with two or four cards:

| Workload | Model in the starter block and the building block | Model on HGX systems |
|---|---|---|
| Coding agents | Qwen3-Coder-30B-A3B | Qwen3-Coder-480B-A35B |
| Agents and workflows | gpt-oss-120b | DeepSeek-V3.1 |
| Chatbot and assistant | Qwen3-32B | gpt-oss-120b |
| RAG and search | Qwen3-32B | Qwen3-32B |
| Long-context analysis | Qwen3-Coder-30B-A3B | Qwen3-Coder-480B-A35B |

The choice of models is an example to calculate with, and not an assessment of the models. HGX systems are described in the growth section below.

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

## What the two sizes can handle

*Model value, not measured. The values come from the calculation model of a small planning tool of mine. I have not compared this model with published measurements yet. The measurements in my lab stop at one RTX A5000.*

The model answers one question: how many people can use a block at the same time, if every workload has its own pool and every running request still gets its target speed?

The model sizes a pool in four steps:

1. An instance of the model gets one, two, four or eight GPUs inside one server.
2. An instance divides its time between reading the input of new requests and writing the answers of the running requests. The more input a workload reads per token of output, the less time is left for writing.
3. An instance takes as many running requests as fit into the GPU memory with their context, as long as each request still reaches the target speed of the workload.
4. The pool gets as many instances as the running requests of the workload need. The model picks the number of GPUs per instance that needs the fewest GPUs in total.

I plan one server as the reserve in every size. With passthrough a VKS node is not moved to another host, so the reserve is what carries a maintenance window or a failed server. "Healthy operation" means: the pools run on the other servers. The cards in those other servers are the cards that share the load.

**The starter block** has four cards that share the load. Five pools do not fit on four cards, so I calculate it with three workloads. The mix is my assumption: coding agents for 20 % of the users, the chatbot for 50 % and RAG for 30 %. In my model this mix fits for about 33 concurrent users with the RTX and for about 110 with the H200. The coding agents use two of the four cards in both cases.

**The building block** has 28 cards that share the load. I calculate it with all five workloads. The mix is my assumption: coding agents for 10 % of the users, agents for 20 %, the chatbot for 40 %, RAG for 25 % and long-context analysis for 5 %. In my model this mix fits for about 350 concurrent users with the RTX and for about 820 with the H200. The table shows the pools.

| Workload | Model | Users, RTX | Pool, RTX | Users, H200 | Pool, H200 |
|---|---|---:|---|---:|---|
| Coding agents | Qwen3-Coder-30B-A3B | 35 | 8 instances of 1 card | 82 | 4 instances of 2 cards |
| Agents | gpt-oss-120b | 69 | 5 instances of 1 card | 160 | 5 instances of 1 card |
| Chatbot | Qwen3-32B | 140 | 1 instance of 2 cards | 330 | 2 instances of 1 card |
| RAG | Qwen3-32B | 86 | 4 instances of 2 cards | 200 | 6 instances of 1 card |
| Long context | Qwen3-Coder-30B-A3B | 17 | 5 instances of 1 card | 41 | 7 instances of 1 card |
| All five | | 350 | 28 of 28 cards | 820 | 28 of 28 cards |

All numbers in this table are rounded.

How to read these numbers:

- **The heavy workloads take most of the cards.** With the RTX the coding agents are 10 % of the users and use 8 of the 28 cards. In my model one RTX card takes 3 running requests of this workload, because the card also spends part of its time on reading the large inputs, and each request still gets 40 tokens per second. The long-context analysis is 5 % of the users and uses 5 cards. The chatbot is 40 % of the users and uses 2 cards.
- **Reading the input takes a large part of the GPU time.** In the building block with the RTX, the pools for coding agents, agents, chatbot and RAG spend 35 to 40 % of their GPU time on reading input. The pool for long context spends 78 %. With the H200 the shares are 51 to 65 % and 86 %. The shares are higher there because in my model the H200 writes about three times as fast as the RTX and reads about 1.7 times as fast, so reading takes a larger part of its time.
- **The cache share moves the result.** With no cache at all, the same mix fits for about 260 users on the building block with the RTX and for about 520 with the H200. If reading the input cost no time, it would fit for about 860 users with the RTX and 2,700 with the H200. The values in the table lie between these two cases.
- **The mix decides.** A block that serves only a chatbot handles many more users than the table shows, and a block that serves only coding agents handles fewer. A number of users without a mix says little.
- **"Concurrent users"** are the people who use a workload in the same period. The number of people with an account is several times higher.
- **The time until the first token depends on the cache.** A request of the coding agents with 65,536 tokens waits about 5 seconds on one RTX card if nothing is in the cache, and about 2 seconds with 80 % from the cache. On two H200 cards it is about 1.6 and 0.5 seconds. A request of the long-context analysis with 262,144 tokens waits about 72 seconds on one RTX card with nothing in the cache and about 53 seconds with half of it from the cache. On one H200 card it is about 43 and 32 seconds.
- **With the H200 a stage handles about two to three times the users.** Writing depends mostly on the memory bandwidth in my model, and reading on the compute value. The NVIDIA product pages give 1,597 GB per second for the RTX PRO 6000 and 4.8 TB per second for the H200. The compute values I use are 1,000 and 1,671 TFLOPS (trillions of floating-point operations per second). They are described under "Method and sources".
- **One instance stays in one server.** All values are calculated without the second network.
- **A larger model changes the numbers.** The model table above shows how many cards one instance of a larger model needs.

## From the starter block to an HGX system

*Model value. Power is the highest value for the servers and the host network. The second network is not included.*

The building block can be reached in stages. If the starter block uses servers that can take eight cards, they can be filled step by step and more servers can be added.

| Stage | Servers x cards | Cards that share the load | Power | Users, RTX | Users, H200 |
|---|---|---:|---:|---:|---:|
| Starter block | 3 x 2 | 4 | 9.1 kW | 33 | 110 |
| Pilot | 3 x 4 | 8 | 12.7 kW | 92 | 170 |
| Building block | 8 x 4 | 28 | 32.2 kW | 350 | 820 |
| Expansion | 8 x 8 | 56 | 51.4 kW | 740 | 1,700 |

One server is the reserve in every stage. The user columns show concurrent users in healthy operation and are rounded. The starter block is calculated with three workloads, the other stages with all five, as described above. So the first row cannot be compared directly with the rows below it.

### The high-end variant: HGX systems

The stage after the expansion is a different kind of server: the HGX system. It is the high-end variant of this architecture, with the most memory per GPU and the fastest connection between the GPUs. Such a system from the NVIDIA HGX line has eight GPUs on one board, and they are connected by NVLink switches. On this page such a system goes to one VKS node as a whole: one virtual machine with all eight GPUs in passthrough. An HGX system is not filled step by step, and it does not hold other cards. The compatibility guide has the current entries for these systems in the program "AI Ready Node", and each entry says what it lists for DirectPath.

I calculate with three kinds of HGX system, each time eight systems, of which seven share the load:

| System | Memory per GPU | Power of 8 systems | Users, large models | Users, models of the building block |
|---|---:|---:|---:|---:|
| HGX H200 | 141 GB | 65 kW | 260 | 1,900 |
| HGX B200 | 180 GB | 115 kW | 580 | 4,000 |
| HGX B300 | 270 GB | 113 kW | 680 | 4,000 |

The user columns use the same mix of five workloads as the building block and are rounded. "Large models" is the right column of the model sets above: Qwen3-Coder-480B-A35B for the coding agents and the long context, DeepSeek-V3.1 for the agents. In my model the instances of these models use four or all eight GPUs of a system. The last column shows the same systems with the smaller models of the building block. The B200 and the B300 get the same value there, because I use the same memory bandwidth and the same compute value for both, and the smaller models do not need the larger memory.

Where the values for the HGX systems come from:

- **Memory per GPU.** The [NVIDIA product page of the H200](https://www.nvidia.com/en-us/data-center/h200/) names 141 GB. The [page of the DGX B200](https://www.nvidia.com/en-us/data-center/dgx-b200/) names 1,440 GB for eight GPUs. The 270 GB of the B300 are part of the system name in the compatibility guide, as read on 11 December 2026.
- **Power.** For the B200 and the B300 I use the values NVIDIA names for its own systems, the DGX B200 (14.3 kW) and the [DGX B300](https://www.nvidia.com/en-us/data-center/dgx-b300/) (about 14 kW). A system of another vendor can differ. For the HGX H200 I assume 8 kW per system.
- **Memory bandwidth of the B300.** I assume 8 TB per second, the same as for the B200. I found no data sheet with this value that I could read.

Five things that the stages depend on:

- The tables count only the GPU servers. The Broadcom documentation states the minimum number of hosts for a cluster.
- Whether a server is offered with two or four cards instead of eight is something the server vendor can confirm.
- Larger models become possible with the HGX system. In my model this is the main difference to the PCIe stages, more than the number of users.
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
- The calculation model describes a GPU by three values (memory, memory bandwidth, compute) and a model by its layers, its attention heads and the size of its weights. I read these values in the configuration files and model cards on Hugging Face on 11 and 12 December 2026. The weights are 8-bit. The exception is gpt-oss-120b, which is calculated in the format it is published in. The cache of a request is 8-bit as well.
- My assumptions in this model: 70 % of the memory bandwidth and 50 % of the compute value of a card are usable. Each output step has a fixed extra time of 1.5 milliseconds. Each GPU keeps 10 % of its memory plus 4 GB free. Reading a prompt uses 40 % of the compute value.
- Reading and writing share an instance. In my model a request reads the part of its context that is not in the cache, and during that time the instance does not write. The output tokens per request and the share of the input from the cache are my assumptions for each workload. The cached part is the front of the context, so reading the rest still has to look at the cached part.
- The compute value is the one for dense 8-bit calculations, which means without sparsity. The NVIDIA page of the RTX PRO 6000 names 2 PFLOPS (quadrillions of floating-point operations per second) for 8-bit and does not say whether that is with sparsity. I read it as with sparsity and use half of it, 1,000 TFLOPS (trillions of floating-point operations per second). For the H200 NVL I use half of the 3,341 TFLOPS that NVIDIA names with sparsity. The values for the RTX PRO 6000 depend on this reading. For the B200 and the B300 the HGX page names 72 PFLOPS with sparsity for eight GPUs, and I use 4,500 TFLOPS per GPU.
- Several GPUs for one instance exchange data in every layer. For PCIe cards the model assumes direct transfers between the cards. For the H200 NVL it assumes NVLink bridges over groups of four cards, and for HGX systems the NVLink switches on the board.
- Not in the model: the memory a prefix cache needs and the share it really reaches, speculative decoding, separate pools for reading and writing, and the embedding and reranker models for RAG. The cache share is a plain input.
- The context of the coding agents leans on Liu et al., [Agentic Coding in the Wild: Characterizing GitHub Copilot Traces at Production Scale](https://arxiv.org/abs/2608.00101), arXiv 2608.00101, version 2 of 20 November 2026, read on 26 November 2026. The traces come from the coding agents of one cloud service. Other agents and other users have other values.
- Power: 600 W per PCIe card is the highest value from the data sheets. A server without cards with 1.5 kW and the two switches of the host network with 1.0 kW are my assumptions. The values for HGX systems are described in the growth section. These are the highest values, not an average over the day. Cooling and the optional second network are not included.
- Run:ai on VCF: [Deploying NVIDIA Run:ai on VMware Cloud Foundation](https://blogs.vmware.com/cloud-foundation/2026/07/31/deploying-nvidia-runai-on-vmware-cloud-foundation/) with its [technical paper](https://www.vmware.com/docs/vmw-private-ai-nvidia-run-ai-technical-paper), and the NVIDIA post [NVIDIA Run:ai Is Now Open Source as Part of NVIDIA DSX AI Factory Platform](https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/).
- NVIDIA source for the models in bold: [supported models for NIM](https://docs.nvidia.com/nim/large-language-models/latest/supported-models.html).

If you find an error, please [mail me](/imprint/).

## Change log

**December 2026, second edition**

- The page now says in the first person which choices are mine. A new section explains why the page is calculated and not tested, and how I worked with Claude on it.
- The page now describes one architecture: NVIDIA Run:ai on VCF, with the GPUs in passthrough on the nodes of a VKS cluster. A picture shows the stack.
- New: five workloads, each with one model and one pool of instances. The capacity values are calculated for a mix of workloads.
- The capacity values of the first edition are replaced. They came from an earlier model that calculated one use at a time with one model of the 27B class, for example about 1,100 chat users on the building block with the RTX PRO 6000. The new values come from a different model with different assumptions, so the two sets of numbers cannot be compared.
- Correction of 17 December 2026: the capacity values are lower than in the version I published earlier that day. The model now counts the time an instance needs to read the input of each request, with an assumed share of the input from a prefix cache. Before, it sized by memory and output speed only. Example: the building block with the RTX PRO 6000 now fits for about 350 concurrent users instead of 860, and with the H200 NVL for about 820 instead of 2,700. The workload table has two new columns for this.
- New: HGX systems with HGX H200, B200 and B300 as the stage after the expansion, and seven more models in the model table.
- The section on the virtual machine moved up and now covers passthrough for the VKS nodes in general.
- Virtual GPUs and the accelerators from AMD and Intel are now a short section near the end. The table with a PCIe card of each partner and the AMD and Intel columns of the model table are gone.
- Naming: the page uses the name AI Services in VCF instead of Private AI Services, as the [Broadcom product page](https://www.vmware.com/products/cloud-infrastructure/vcf-private-ai-services) does.

**November 2026, first edition**

- First edition with two card variants, two sizes (starter block and building block), open-weight models, a capacity model, four stages and power values.
- Accelerators from AMD, Intel and NVIDIA, with a PCIe card of each partner in the model table.
- Second network: a section describes an optional second network for models across servers.
- The page covers technical aspects only.
- Correction: the capacity values for the RTX PRO 6000 are lower than in the first version. The compute value I used for this card was not on the same basis as the value for the H200 NVL, so I replaced it. The agent values are now shown as a range, and the values for the H200 NVL are described as an upper limit.
