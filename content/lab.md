---
title: "What runs in my lab"
date: 2026-12-19T12:00:00+01:00
draft: false
url: /lab/
written_with_claude: true
ShowToc: false
ShowReadingTime: false
ShowBreadCrumbs: false
summary: "The parts of my lab, what runs on each of them today, and the post where I wrote about it. One host, one GPU, everything built from Git."
---

<style>.post-content table{font-size:.9em}.post-content table th,.post-content table td{padding:6px 9px}@media (max-width:500px){.post-content table{font-size:.76em}.post-content table th,.post-content table td{padding:4px 5px!important;min-width:0!important}}</style>

**As of 19 December 2026.** My homelab in five layers, from the cloud services at the top to the kitchen tablet at the bottom. Inside it sits the lab: one host, one GPU, everything built from Git. I update this page when the lab changes.

**Now:** I measure small models on CPU and compare them with the models on the GPU. Both run on the same cluster. A coding agent in the lab takes issues from a Git server and opens pull requests. Its model calls go through the same gateway as the calls of all other teams.

## The whole homelab

<picture><source media="(max-width: 700px)" srcset="/images/lab/homelab-portrait-light.svg"><img src="/images/lab/homelab-light.svg" alt="My homelab in December 2026 in five layers. Cloud: Google Cloud with two own apps and a hard cap on the budget, Claude for Claude Code and for the voice box, GitHub and Hetzner for code and this blog, Nabu Casa for remote access to Home Assistant, OpenRouter for image models per call, never with photos of the kid. Command post: a Mac mini that is always on and runs Claude Code, with a second account for services, steered from a MacBook and an iPhone. Compute: an RTX 4090 workstation for speech recognition and the voice, and for pictures at night, and the EPYC 7713 lab server with VMware Cloud Foundation (VCF) 9.1.2 on a single host and an RTX A5000 in passthrough. Network and storage: a UniFi fibre gateway with 8 / 1 Gbit/s measured, a 10 GbE backbone, a Synology NAS with enterprise SSDs. Home and voice: Home Assistant on a Raspberry Pi 5, the kid's voice box in the kitchen and a kitchen tablet for my five-year-old. Four numbers: 0.07 seconds for Whisper per voice command, 8 / 1 Gbit/s fibre, 168 tokens per second for four requests on half an RTX A5000, 9 minutes for a vSphere Kubernetes Service (VKS) cluster built from Git." loading="lazy"></picture>

Earlier versions of this picture are in the posts of [October](/posts/my-homelab-in-five-layers/) and [November](/posts/my-homelab-in-five-layers-november-2026/).

## The lab stack in one picture

<picture><source media="(max-width: 700px)" srcset="/images/lab/lab-stack-portrait-light.svg"><img src="/images/lab/lab-stack-light.svg" alt="The lab in six layers from top to bottom. agentgateway: one address for all models, an API key and a token budget per team. Models: models on fractions of the GPU and small models on a CPU node pool. NVIDIA Run:ai 3.0, the open source release, with projects, quotas and GPU fractions. A vSphere Kubernetes Service cluster with Kubernetes 1.36, built from Git with ArgoCD. VMware Cloud Foundation 9.1.2 on a single host, with VCF Automation and its catalog. One server: AMD EPYC 7713, 512 GB memory plus memory tiering on Optane, NVIDIA RTX A5000 in passthrough." loading="lazy"></picture>

## Parts of the lab and where I wrote about them

| Part | What runs | Status | Post |
|---|---|---|---|
| Host | AMD EPYC 7713, 512 GB memory, memory tiering on Optane | running | [From Intel to AMD EPYC](/posts/from-intel-to-amd-epyc-two-years-later/) |
| GPU | NVIDIA RTX A5000, 24 GB, in passthrough to one vSphere Kubernetes Service (VKS) node | measured | [A refurbished RTX A5000](/posts/rtx-a5000-behind-the-same-service-name/) |
| VMware Cloud Foundation (VCF) | 9.1.2 on one host | measured | [Upgrade to 9.1.2, every step measured](/posts/single-host-vcf-upgrade-to-9-1-2-every-step-measured/) |
| vSphere Kubernetes Service (VKS) | one cluster with Kubernetes 1.36 and seven worker nodes | running | [Run:ai and agentgateway on VKS](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/) |
| GitOps | ArgoCD, one repository holds the platform | running | [The ArgoCD service in VCF Automation](/posts/argo-cd-gitops-service-in-vcf-automation-part-1/) |
| Scheduler | NVIDIA Run:ai 3.0, GPU fractions per team | measured | [Run:ai and agentgateway on VKS](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/) |
| Gateway | agentgateway, keys and token budgets per team | measured | [What agentgateway checks](/posts/what-agentgateway-checks-before-a-model-sees-a-prompt/) |
| Self-service | catalog item "Model Endpoint" in VCF Automation | measured | [A model endpoint from the catalog](/posts/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/) |
| Coding agent | takes issues from a Git server and opens pull requests | measured | [Where do the agents run?](/building-block/#where-do-the-agents-run) |
| CPU inference | small models on a CPU node pool | running | not written up yet |

**running** means it runs in the lab today. **measured** means a post has the numbers, with the date and the hardware.

## Change log

- **19 December 2026:** first version, with the homelab picture of December.
