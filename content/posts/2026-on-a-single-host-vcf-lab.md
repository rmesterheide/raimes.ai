---
title: "My highlight of 2026: VMware Cloud Foundation on a single host, and a thank you to William Lam"
date: 2026-12-29T09:13:00+01:00
draft: false
written_with_claude: true
cover:
  image: "/images/covers/2026-on-a-single-host-vcf-lab.jpg"
  alt: "My highlight of 2026: VMware Cloud Foundation on a single host, and a thank you to William Lam"
  hiddenInSingle: true
categories: ["vmware"]
tags: ["homelab", "vcf", "vks", "private-ai"]
summary: "Since 12 November 2026 my lab runs a complete VMware Cloud Foundation fleet on one physical host, built along William Lam's single-host path. This look back shows what ran on that one host in seven weeks, what I learned from it, what it cannot show, and how it compares with Holodeck for my purpose. It ends with a thank you."
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7543591938596192256/"
---

Since 12 November 2026 my lab runs a complete VMware Cloud Foundation (VCF) fleet on one physical host. I built it along the single-host path that William Lam documents in [VCF 9.1.1 - Single ESX Host for VCF Fleet, VCF Workload Domain or VCF Cluster](https://williamlam.com/2026/09/vcf-9-1-1-single-esx-host-for-vcf-fleet-vcf-workload-domain-or-vcf-cluster.html). When I look back at 2026, this setup is my personal highlight. This post explains why, using numbers from the lab.

A VCF fleet on one host is a lab setup and not a supported deployment. The supported sizes are in the Broadcom documentation: [VCF Fleet Sizing Models](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/design/vmware-cloud-foundation-concepts/vcf-fleet-sizing-models-9-x.html).

## Before November: Holodeck and plain vSphere

The host is a self-built tower from 2024. For two years it ran Holodeck. I used every release from the first one for VCF 5.x to Holodeck 9.0.2. [Holodeck](https://vmware.github.io/Holodeck/latest/) deploys nested VCF environments on an ESX host or a vSphere cluster. According to its own description, it is for testing and training. It helps people understand how VCF works across many use cases and capabilities. That is what I used it for: upgrades, Kubernetes on the Supervisor, NSX topologies.

In October 2026 my goal changed. I no longer wanted to test VCF itself. I wanted to test things that run on top of it: model endpoints, GPU sharing, GitOps, a gateway for AI requests. I started on plain vSphere 9.1.1 with a Supervisor. That worked. For what I wanted to show, I also needed VCF Automation with its catalog and networking with Virtual Private Clouds (VPC).

## What changed on 11 November

On the evening of 11 November I reinstalled the host and started the VCF Installer with the single-host settings from William Lam's repository [vcf-91-in-box](https://github.com/lamw/vcf-91-in-box). The fleet deployment took 5 hours 13 minutes 40 seconds. The details are in [One host, one evening](/posts/single-host-vcf-fleet-build-night/).

The difference to a nested lab is simple. The host runs ESX directly, and the management components run as normal VMs on it. No nested hosts use memory and cores, so more is left for workloads. The one GPU in the host is available to those workloads.

## What ran on the one host in seven weeks

{{< figure src="/images/2026-on-a-single-host-vcf-lab/single-host-timeline-light.svg" alt="Timeline from 11 November to 20 December 2026 with seven stations: fleet built on one host in 5 hours 14 minutes, model endpoint ordered from the catalog, ArgoCD service in VCF Automation, NVIDIA NIM as a catalog item, upgrade from 9.1.1 to 9.1.2, NVIDIA Run:ai and agentgateway on vSphere Kubernetes Service, AgentMinder on vSphere Kubernetes Service. Below it a band for the one physical host with 64 cores, 512 GB of DRAM and one GPU." caption="Seven weeks on one host." >}}

| Date | What I built or tested | Post |
|---|---|---|
| 13 November | Model endpoint ordered from the VCF Automation catalog | [Model endpoints as a service](/posts/providing-model-endpoints-as-a-service-with-vcf-automation/) |
| 24 November | ArgoCD service in VCF Automation | [ArgoCD service](/posts/argo-cd-gitops-service-in-vcf-automation-part-1/) |
| 1 December | NVIDIA NIM as a catalog item, rolled out by ArgoCD | [NIM as a catalog item](/posts/nvidia-nim-as-a-catalog-item-in-vcf-automation-part-2/) |
| 6 and 7 December | Upgrade of the fleet from 9.1.1 to 9.1.2, every step measured | [Upgrade](/posts/single-host-vcf-upgrade-to-9-1-2-every-step-measured/), [fixes after it](/posts/single-host-vcf-lab-fixes-after-the-upgrade-to-9-1-2/) |
| 14 December | NVIDIA Run:ai and agentgateway on vSphere Kubernetes Service (VKS) | [Run:ai and agentgateway](/posts/run-ai-and-agentgateway-on-vks-gpu-fractions-and-one-gateway/), the first of three posts |
| 20 December | AgentMinder on its own VKS cluster | [AgentMinder on VKS](/posts/agentminder-on-vks-a-first-agent-with-read-access/) |

The dates are the dates of the posts, except for the upgrade. The current state of the lab is on the page [What runs in my lab](/lab/).

## What the host carries today

At the build, the fleet had 76 virtual CPUs (vCPUs) and 251 GB of memory. I read the host again on 28 December 2026:

| Value on 28 December 2026 | Number |
|---|---|
| vCPUs configured on 64 cores | 235 |
| Memory configured on 512 GB of DRAM | 889 GiB |
| of that, management VMs | 303 GiB |
| of that, VKS clusters, AI Services in VCF and Supervisor Services | 586 GiB |
| Memory consumed | 565 GB, 79 GB of it on the Optane memory tier |
| CPU usage over the last day | 51 percent |

The host showed no ballooning and no swapping. Most of the configured memory belongs to the workloads on top of the fleet.

## What I learned with the full stack

I learned three things on this setup.

- **Self-service as a user sees it.** In VCF Automation I built catalog items and ordered them with a restricted test user. Today the catalog in my lab has 13 items.
- **Lifecycle of a whole fleet.** I upgraded eleven management components, SDDC Manager, NSX, vCenter and ESX from 9.1.1 to 9.1.2 and measured each step.
- **Cold start of a whole fleet.** With only one host, I power off everything for each host patch and start it again. I now know the order and what I check after it.

## What one host cannot show

This lab cannot show anything that needs more than one host. Examples are vMotion, a second workload domain, and vSAN or a cluster after a host is lost. After the upgrade I made six fixes in the lab. Three of them were caused by having only one host, so they come from my setup. For tests of VCF itself, with all its capabilities, Holodeck stays the tool I would use.

For my goal in 2026, to test things on top of a VCF stack, the single host was the right choice for me.

## What I wrote down and shared

Since 12 November, ten posts on this blog have come from this one fleet. Each post has the steps, the measured numbers and the errors I ran into. All of them build on William Lam's single-host path.

I also used these posts as the basis for my vExpert 2027 application, which I sent on 26 December. vExpert is a recognition for community work, not a technical certification. Applications for 2027 are open until 22 January 2027 in the [vExpert Application Portal](https://vexpert.vmware.com/).

## Thank you, William

William, thank you for documenting the single-host path and for the repository that goes with it. It gave my lab a complete VCF stack on hardware I already had. For my own learning and for this blog, it was the most useful thing I learned in 2026.

## Sources

- William Lam: [VCF 9.1.1 - Single ESX Host for VCF Fleet, VCF Workload Domain or VCF Cluster](https://williamlam.com/2026/09/vcf-9-1-1-single-esx-host-for-vcf-fleet-vcf-workload-domain-or-vcf-cluster.html), [vcf-91-in-box](https://github.com/lamw/vcf-91-in-box).
- Broadcom: [VCF Fleet Sizing Models](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/design/vmware-cloud-foundation-concepts/vcf-fleet-sizing-models-9-x.html).
- Holodeck: [Getting Started](https://vmware.github.io/Holodeck/latest/).
- vExpert: [vExpert Application Portal](https://vexpert.vmware.com/).
