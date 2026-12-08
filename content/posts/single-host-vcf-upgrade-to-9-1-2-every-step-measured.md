---
title: "Single-host VMware Cloud Foundation lab: upgrade to 9.1.2, every step measured"
date: 2026-12-08T06:40:17+01:00
draft: false
written_with_claude: true
cover:
  image: "/images/covers/single-host-vcf-upgrade-to-9-1-2-every-step-measured.jpg"
  alt: "Single-host VMware Cloud Foundation lab: upgrade to 9.1.2, every step measured"
categories: ["vmware"]
tags: ["homelab", "vcf", "upgrade", "lifecycle", "nsx", "claude-code"]
summary: "I upgraded my single-host VMware Cloud Foundation lab from 9.1.1 to 9.1.2. A small script asked 15 endpoints every 30 seconds during the whole run. So this post has two numbers for every step: how long the step ran, and how long its endpoint did not answer. The upgrades of the eleven management components took about seven hours in total, and their own endpoints did not answer for 15 minutes at most. I patched the host with everything powered off. The longest gaps were on the workload path. The lab has one NSX edge and one Supervisor control plane VM."
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7535943554720976896/"
---

My lab is a single-host VMware Cloud Foundation (VCF) fleet, the one from the [build night post](/posts/single-host-vcf-fleet-build-night/). It follows William Lam's guide [VCF 9.1.1 - Single ESX Host for VCF Fleet, VCF Workload Domain or VCF Cluster](https://williamlam.com/2026/09/vcf-9-1-1-single-esx-host-for-vcf-fleet-vcf-workload-domain-or-vcf-cluster.html). On 6 and 7 December 2026 I upgraded it from 9.1.1 to 9.1.2.

One host means: one ESX host, one NSX edge node, one Supervisor control plane VM. Nothing can move to a second host during a patch. I wanted to know what that costs in minutes. So this post answers one question: **for each step of the upgrade, how long did it run, and which endpoint did not answer for how long?**

{{< tldr >}}
- **The upgrades of the eleven management components took about seven hours in total.** Their own endpoints did not answer for minutes: VCF Operations 12 minutes, VCF Automation 15 minutes in three gaps, log management 2 minutes.
- **vCenter with the reduced downtime upgrade took 34.5 minutes.** Its API did not answer for 1.5 minutes.
- **I patched ESX with everything powered off.** Shutting down 42 VMs took 11 minutes 32 seconds, the update 36 seconds, the reboot 4 minutes 27 seconds. VCF Automation answered again 16 minutes after I started the cold start.
- **The two long gaps were on the workload path.** About 2 hours while the one NSX edge was in its upgrade step, and 3 hours 54 minutes from the shutdown for the host patch until the Supervisor API answered again.
{{< /tldr >}}

A single-host fleet is a lab build. It is not a supported design, and I patched the host my own way. For a real environment, the procedure is in Broadcom's [Upgrading to VMware Cloud Foundation 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/deployment/upgrading-cloud-foundation.html).

## How I measured

A shell script on a Mac mini sent one HTTP GET to 15 endpoints every 30 seconds, with a timeout of 5 seconds. Any HTTP status below 500 counts as an answer. The script started before the first click and wrote one line per endpoint and round.

Three limits of this method:

- **It tests reachability, not function.** Three endpoints (fleet lifecycle, identity broker, VCF services runtime) answer 404 at `/`, and that counts as an answer. I did not test logins.
- **A gap runs from the first failed round to the first good round.** So every gap can be up to 30 seconds too long.
- **Run times come from the task lists and status pages** of VCF Operations, at the resolution they show.

Before the first step I removed the GPU workloads: two catalog orders, one vSphere Kubernetes Service (VKS) cluster and the ArgoCD instances. The lab has no backups and no snapshots. That is a lab decision and nothing I would copy.

![Chart with one row per endpoint and a time axis from 6 December 15:00 to 7 December 20:00. Most rows show short gaps. All rows show a gap during the host patch on 7 December after 15:00. The last row, the workload path behind the one NSX edge, shows two long gaps marked a and b.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/downtime-per-endpoint.svg)

The chart shows the whole run. The sum on the right includes the window in which everything was powered off for the host patch. SDDC Manager is grey at the start, because it was powered off in my lab until its own step.

The last row shows the workload path behind the one NSX edge. For this row I probed the Supervisor API. The model gateway behind it is probed as well and answered again a little later in both gaps. Gap a happened during the edge step. Gap b began with the shutdown for the host patch and ended after the cold start. Both have their own section below. One more detail from the log: at 04:40 the gateway did not answer for about one minute while no step was running. I did not look for the cause.

## The bits: 113 GB into the offline depot

The lab has no direct connection to the Broadcom depot. The binaries go into an offline depot on my VCF Infrastructure Services (VIS) appliance. VIS is a community Fling for labs and proofs of concept. It is not a supported way to run a depot or Harbor in production.

The VCF Download Tool loaded 22 bundles with 113.4 GB in 30 minutes and 1 second, about 63 MB/s on average. The metadata sync in VCF Operations was done within the same minute. After the sync, the Upgrade tab showed "Upgrade is available" for fleet lifecycle.

The versions are in the [VMware Cloud Foundation 9.1.2.0 Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-2-0-release-notes.html) and in the [Bill of Materials 9.1.2](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-2-0-release-notes/vmware-cloud-foundation-9-1-2-0-bill-of-material.html).

## Day 1: eleven management components in VCF Operations

The management components are upgraded in VCF Operations under Build > Lifecycle > VCF Management. The order in my lab:

1. **Fleet lifecycle first.** The dialog for the target versions says to update fleet lifecycle first.
2. **Set the target version.** I set the VCF global version to "9.1.2.* (Latest)" and saved. Saving stores the plan. Nothing starts.
3. **Prechecks.** I ran them for all eleven components at once.
4. **One component at a time,** each with its own UPGRADE button.

![The Upgrade tab of VCF Management in VCF Operations. Target VCF version 9.1.2.*, the buttons RUN PRECHECKS (ALL) and UPGRADE (ALL), and one row per component with its upgrade path and the status Ready for upgrade.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/upgrade-tab-target-version.png)

The prechecks for all eleven components took 46 minutes on this host. A click on the task name shows the subtasks. There I saw that staging the precheck binaries took most of the time. For the software depot component, this subtask alone ran 17 minutes. For fleet lifecycle, staging took 3 minutes and the prechecks 4 minutes.

| Step | Run time | Own endpoint not answering |
|---|---|---|
| Fleet lifecycle | 25 min | none seen |
| Prechecks, all eleven | 46 min | none |
| VCF Operations | 51 min | API 12 min, UI 10 min |
| VCF services runtime | 57 min | 1 to 2 min |
| Identity broker | 25 min | none seen |
| Salt RaaS | 26 min | none |
| Salt master | 22 min | none |
| Log management | 33 min | 2 min |
| Software depot | 26 min | none |
| SDDC lifecycle | 24 min | none |
| Telemetry | 23 min | none |
| VCF Automation | 112 min | 15 min in three gaps |

"None seen" stands where the endpoint is one of the three that answer 404. The eleven upgrades add up to 424 minutes, so about seven hours of run time. SDDC lifecycle in this table is a management component. It is not SDDC Manager, which follows on day 2. On the clock it was 15:13 to 01:14, with breaks between the clicks.

Each upgrade runs through the same subtasks: stage the plugin, run the prechecks, stage the package, prepare, perform the upgrade. The picture shows them for the software depot component.

![Subtask list of the software depot upgrade with start and completion times: set upgrade context, stage plugin, run prechecks, stage package, prepare for upgrade, perform upgrade.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/component-upgrade-subtasks.png)

Three things I noted during the upgrades:

- **The services runtime upgrade replaced its node VMs.** During its 57 minutes, the runtime, the identity broker and fleet lifecycle did not answer for 1 to 2 minutes, and log management for about 4 minutes.
- **The VCF Automation task does two upgrades in one run.** Every stage appears twice in the subtask list: first the platform of the Automation node, then the application. The node VM was replaced as well. That explains the 112 minutes and the three gaps of 5.8, 5.3 and 3.5 minutes.
- **The migration service engine had no upgrade run of its own.** After VCF Automation was done, the Upgrade tab said that all components are at their target versions.

![The Components table in VCF Operations with all eleven management components on version 9.1.2.0. The column with the host names is blurred.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/components-all-on-912.png)

## Day 2: SDDC Manager

SDDC Manager, NSX, vCenter and ESX are upgraded from the page of the management domain, under Build > Lifecycle > VCF Instances. I ran the prechecks and the plan from this page, one component at a time.

SDDC Manager had been powered off in my lab since mid November. After the power-on, its web server answered after 34 seconds and its API after about 2 minutes.

| Fact | Value |
|---|---|
| Bundle download from the lab depot (2 GB) | about 1 min |
| Precheck, SDDC Manager only | 65 s, 0 errors |
| Upgrade, by the status page | 17 min 24 s |
| Endpoint not answering | one round of 30 s |

The dialog "Run Prechecks" preselects all four components of the domain. A note in the dialog says that the NSX prechecks upgrade the NSX Upgrade Coordinator to the target version and roll it back afterwards. I unchecked all components except the one I was about to upgrade.

![Status page of the SDDC Manager upgrade in VCF Operations: Upgrade applied, elapsed time 17 minutes 24 seconds.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/sddc-manager-elapsed-time.png)

## NSX: the manager, then the one edge

The NSX plan has two steps: the NSX Manager nodes, then the edge clusters together with the finalize step.

| Fact | Value |
|---|---|
| Bundle download (7.23 GB) | about 3 min |
| Precheck, NSX only | 8 min, 57 of 58 checks green |
| Manager step | 27 min 23 s |
| NSX API not answering | about 8 min in two gaps |
| Edge and finalize step | three runs, 74 min in sum |
| Workload path not answering | 11:16 to 13:16, about 2 h |

The one red check in the precheck is the backup configuration of NSX. That was expected, because this lab has no backup target. The check did not block the plan.

During the manager step, only the NSX API was away. The Supervisor API and all other endpoints kept answering.

In my lab the edge step had a wider effect, because the lab has one edge node. In my run, the edge node went into maintenance mode for its upgrade. While it was in maintenance mode, the Supervisor API and the model gateway behind it did not answer. Both sit in Virtual Private Cloud (VPC) networks behind the edge. This state lasted about two hours, because the first run did not finish the edge. The step needed three runs:

1. **Run 1** started at 11:12 and ended after about 46 minutes without a finished edge. I did not establish the cause. I restarted the edge node afterwards.
2. **Run 2** started at 13:06. The edge was on the new version about ten minutes later, and the Supervisor API answered again at 13:16. The run ended after 21 minutes 36 seconds with a failed post check.
3. **Run 3** only had the finalize step left: 6 minutes 26 seconds.

What I take from it: with one edge, the workload path did not answer for as long as the edge was in maintenance mode. With two edge nodes this would look different. I have not tested that.

## vCenter with the reduced downtime upgrade

The precheck for vCenter alone took 35 seconds, with 11 of 11 checks green. The configuration dialog has five pages. I chose the reduced downtime upgrade and the automatic temporary network. The line about the backup in the picture is the lab decision from above.

![Review page of the vCenter upgrade configuration: mechanism Reduced Downtime Upgrade, backup confirmation, temporary network automatic, deployment size Small with storage size Large.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/vcenter-reduced-downtime-review.png)

On this path the card offers SCHEDULE. I set the preparation to "Immediate" and the switchover to "Automatic".

| Fact | Value |
|---|---|
| Total | 34.5 min |
| Preparation (vCenter stays usable) | 27 min |
| Switchover | 7 min |
| vCenter API not answering | 1.5 min |
| vSphere Client not answering | 3 min 46 s |

The upgrade deploys a new appliance VM next to the old one and removes the old one at the end. For about half an hour, both VMs used space on the host.

Right after the switchover, fleet lifecycle, the identity broker and the services runtime did not answer for 1.5 minutes, and log management for 3 minutes. I did not look for the cause.

![The Component Versions tab of the management domain: SDDC Manager, VMware NSX and VMware vCenter on 9.1.2.0 with the status On Target. The ESX cluster below is still on 9.1.1.0.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/domain-component-versions.png)

## ESX: everything off, patch, cold start

This step works differently on one host. The ESX precheck for the cluster took 35 seconds and came back with 2 errors and 3 warnings. All five follow from the single host. The causes: the host cannot enter maintenance mode while VMs run on it, there is no second host to take them, and the cluster has fewer than three hosts.

So I patched the host from the shell, in a window with all VMs powered off. This is not the documented procedure. Broadcom documents the order for a shutdown and a start in [Shut Down the Management Domain](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/vcf-shutdown/shut-down-the-management-domain.html) and [Start the Management Domain](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/sddc-startup/start-the-management-domain.html).

First a dry run, with the host still in use:

```bash
esxcli software profile update \
  -d /vmfs/volumes/<datastore>/VMware-ESXi-9.1.2.0.25946735-depot.zip \
  -p ESXi-9.1.2.0-25946735-standard --dry-run
```

The dry run took 15 seconds. It listed 114 vSphere Installation Bundles (VIBs) to install and 114 to remove. The two NVIDIA VIBs of the host driver were in neither list, so they stay.

Then the window:

| Step | Time |
|---|---|
| Shut down all 42 VMs, 27 of them vSphere Pods, host in maintenance mode | 11 min 32 s |
| `esxcli software profile update` | 36 s |
| Reboot, from the command to a reachable host | 4 min 27 s |
| Cold start, from maintenance mode off until VCF Automation answered | 16 min 20 s |

A script of mine shuts the VMs down in a fixed order. All VMs except the four nodes of the VCF services runtime were off after 4 minutes 47 seconds. The runtime nodes took the rest of the time.

![Host details in the ESX Host Client after the reboot: hypervisor VMware ESXi 9.1.2.0.25946735, state maintenance mode, uptime 4 minutes.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/host-details-esx-912.png)

After the reboot the host ran ESX 9.1.2. The NVIDIA driver was loaded, and memory tiering was still enabled.

How long each endpoint was away in this window, from the first failed round to the first good round:

| Endpoint | Not answering |
|---|---|
| ESX host | 3.5 min |
| Offline depot registry | 24.5 min |
| vCenter API | 26.8 min |
| Services runtime, fleet lifecycle, identity broker | 29.2 min |
| SDDC Manager | 30.3 min |
| NSX Manager | 32.7 min |
| VCF Operations API | 38.5 min |
| VCF Automation | 39.7 min |
| Log management | 48.0 min |

The vCenter API answered 145 seconds after I powered the appliance on. Log management was the last one of the management layer. It answered again at 16:03, so later than VCF Automation. From the first shutdown at 15:11 to that moment it was about 52 minutes.

## The cluster image after a patch from the shell

The cluster is managed with a vSphere Lifecycle Manager (vLCM) image. After a patch from the shell, the host runs a different version than the cluster image lists. So I updated the image afterwards: three depot imports (the ESX 9.1.2 depot and the two NVIDIA components) took 5, 6 and 15 seconds. Then I set the base image to 9.1.2 with the two NVIDIA components and ran a compliance scan.

The scan took 37 seconds. The result was "compliant", with no remediation needed. So in this lab, the scan showed the host that I had patched from the shell as compliant.

## The Supervisor after the cold start

This part took longer than I expected. In my lab, the Supervisor API did not answer again after the cold start until 19:07 on 7 December. The gap had started with the shutdown at 15:13, so it ran 3 hours 54 minutes. The model gateway behind it answered again at 19:23.

I had changed the order here. Broadcom's [Upgrading to VMware Cloud Foundation 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/deployment/upgrading-cloud-foundation.html) lists the Supervisor before ESX. I did it the other way round: I patched and restarted the host while the Supervisor was still on the old version and vCenter was already on the new one. I have not tested whether the documented order would have avoided the gap.

How a Supervisor update works is described in [How vSphere Supervisor Updates Work](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/vsphere-supervisor-installation-and-configuration/updating-vsphere-supervisor/updating-the-vsphere-with-tanzu-environment/how-vsphere-iaas-contro-plane-updates-work.html). The Supervisor upgrade itself is not part of this post.

## All run times in one picture

![Bar chart with the run time of each step, in the order I ran them, in three groups: management components in VCF Operations, management domain, and the host with everything powered off. The longest bar is VCF Automation with 1 hour 52 minutes.](/images/single-host-vcf-upgrade-to-9-1-2-every-step-measured/run-time-per-step.svg)

All bars together are about 11 hours of run time. Most of this time was waiting for the upgrades to finish. The steps on the host itself were short.

## What I do differently at the next patch

- **I run the prechecks for one component right before its upgrade.** All eleven at once took 46 minutes. For fleet lifecycle alone it was 7 minutes with staging.
- **I run one component per precheck on the domain page,** so that a precheck does not touch NSX when I only look at SDDC Manager.
- **I plan a separate window for the edge step.** Everything behind the one edge is away while the step runs.
- **I upgrade the Supervisor before the host goes down,** in the order the documentation lists.
- **The host patch stays a cold start.** On one host I see no other way. The numbers above give the length of the window: about 52 minutes from the first shutdown to the last management endpoint.

## What comes next

The Supervisor upgrade and the services on top of it are the next post. After that comes AI Services in VCF.

## Documentation

- Broadcom: [Upgrading to VMware Cloud Foundation 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/deployment/upgrading-cloud-foundation.html) and [Upgrading VMware Cloud Foundation Workload Domains to 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/lifecycle-management/upgrade-workload-domains-to-vcf-5-2.html)
- Broadcom: [VMware Cloud Foundation 9.1.2.0 Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-2-0-release-notes.html) and [Bill of Materials 9.1.2](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-2-0-release-notes/vmware-cloud-foundation-9-1-2-0-bill-of-material.html)
- Broadcom: [Shut Down the Management Domain](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/vcf-shutdown/shut-down-the-management-domain.html) and [Start the Management Domain](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/sddc-startup/start-the-management-domain.html)
- Broadcom: [How vSphere Supervisor Updates Work](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/vsphere-supervisor-installation-and-configuration/updating-vsphere-supervisor/updating-the-vsphere-with-tanzu-environment/how-vsphere-iaas-contro-plane-updates-work.html)
- VMware blog: [Announcing General Availability of VMware Cloud Foundation 9.1.2](https://blogs.vmware.com/cloud-foundation/2026/11/24/announcing-general-availability-of-vmware-cloud-foundation-9-1-2/)
- William Lam: [VCF 9.1.1 - Single ESX Host for VCF Fleet, VCF Workload Domain or VCF Cluster](https://williamlam.com/2026/09/vcf-9-1-1-single-esx-host-for-vcf-fleet-vcf-workload-domain-or-vcf-cluster.html), the guide my lab is built on, and [VCF 9.1.x Upgrade Sequence with Shared NSX Manager](https://williamlam.com/2026/11/vcf-9-1-x-upgrade-sequence-with-shared-nsx-manager.html)
