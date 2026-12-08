---
title: "Single-host VMware Cloud Foundation lab: the fixes it needed after the upgrade to 9.1.2"
date: 2026-12-08T22:49:51+01:00
draft: false
written_with_claude: true
cover:
  image: "/images/covers/single-host-vcf-lab-fixes-after-the-upgrade-to-9-1-2.jpg"
  alt: "Single-host VMware Cloud Foundation lab: the fixes it needed after the upgrade to 9.1.2"
categories: ["vmware"]
tags: ["homelab", "vcf", "upgrade", "lifecycle", "supervisor", "day-2", "claude-code"]
summary: "My single-host VMware Cloud Foundation lab is a learning environment. After the upgrade to 9.1.2 it needed six fixes before everything answered again. Three of them follow from the one host: a Supervisor that did not start after a full cold start, a Supervisor upgrade that waited for a host in maintenance mode, and leftover pod objects. A fourth probably does: three worker VMs without a network connection. This post lists each fix with what I saw, why one host causes it, and what I did in the lab. It ends with the upgrade of AI Services in VCF to 3.1 and a lab where everything answers on 9.1.2."
---

The upgrade in the [last post](/posts/single-host-vcf-upgrade-to-9-1-2-every-step-measured/) ended when the components showed 9.1.2. My lab was not finished at that point. In the two days around it, the Supervisor did not start after a cold start, its upgrade waited in one step for a night, three endpoints did not answer for a day, and one page of SDDC Manager did not load.

This post lists the six fixes that followed. The lab is the same single-host VMware Cloud Foundation (VCF) fleet as before, so for each fix I say whether it follows from the one host. The post ends with the upgrade of AI Services in VCF to 3.1.

{{< tldr >}}
- **Three of the six fixes follow from the one host, and a fourth probably does.** On one host, a host patch is a cold start of everything. Most of what I fixed comes from that cold start.
- **The Supervisor did not start after the cold start.** I had patched the host before the Supervisor upgrade. The documentation lists the Supervisor first. A second cold start, with the control plane VM on the new version, showed "Running" six minutes after power-on.
- **The Supervisor upgrade waited in its host step.** The step needs the host in maintenance mode. On one host with running VMs that does not happen. In the lab, I completed it from the shell.
- **Three worker VMs ran for about 25 hours without a network connection.** The probe script recorded it the whole time. Nothing in my setup reported it.
- **The upgrade of AI Services in VCF to 3.1 took 3 minutes 51 seconds.** The model gateway did not answer for about 2 minutes. A model endpoint from the unchanged catalog item was ready 7 minutes 38 seconds after the order.
{{< /tldr >}}

Every fix here is a lab step. None of them is a documented procedure. In a real environment, a component that does not start is a support case.

## The six fixes in one table

| Fix | What I saw | From the one host? |
|---|---|---|
| Supervisor after the cold start | Supervisor API away for 3 h 54 min | yes, with my order of steps |
| Supervisor upgrade, host step | upgrade waited for about 15 hours | yes |
| Leftover pod objects | 45 and 22 pod objects in a failed state | yes |
| Worker VMs without network | three endpoints away for 24 h 56 min | probably, not established |
| Locked `root` account on vCenter | SDDC Manager page did not load | no |
| Cluster version of AI Services in VCF | version change did not start | no |

The last two are not about the one host. I list them because they were part of the same two days.

## Fix 1: the Supervisor after the cold start

On one host, the host cannot enter maintenance mode while VMs run on it. So I patched ESX with all 42 VMs powered off. That includes vCenter and the one Supervisor control plane VM.

At that moment vCenter was on 9.1.2 and the Supervisor was still on 9.1.1. Broadcom's [Upgrading to VMware Cloud Foundation 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/deployment/upgrading-cloud-foundation.html) lists the Supervisor before ESX. I had it the other way round.

After the cold start, vCenter powered the control plane VM on by itself. The VM booted, but its Kubernetes API port stayed closed and the VM was almost idle. In the vSphere Client the Supervisor showed "Configuring" with an error.

What I found, in the order I found it:

1. **Inside the control plane VM, the boot waited for one unit.** `systemctl list-jobs` showed it. The unit waits for a key file, and the kubelet starts after it.
2. **Nothing inside the VM writes that file.** It comes from vCenter.
3. **On vCenter, the log of the Workload Control Plane service showed that its work for this Supervisor failed after the cold start.** It tried to read from the Supervisor API, which was not up.

My reading: each side waited for the other. I had created this state myself, with a full power-off between the vCenter upgrade and the Supervisor upgrade.

In the lab only, I placed the key by hand. I do not describe that step here, because it is not a documented procedure. In a real environment this is a support case, and the notes above are what I would send with it. The Supervisor reported "Running" four minutes after the key was in place.

| Fact | Value |
|---|---|
| Supervisor API not answering | 15:13 to 19:07, 3 h 54 min |
| Of that, the planned window | about 40 min |
| Until I looked inside the control plane VM | about 2 h 15 min |
| From the first look inside to the cause | about 45 min |
| Second cold start, control plane VM on the new version | "Running" 6 min after its power-on |

The last row is the important one for me. The same evening the lab went through a second cold start, see fix 2. By then the control plane VM was on the new version. The Supervisor came up by itself, with no manual step.

What I take from it: on one host, every host patch restarts the whole control plane. So the order matters more than on a cluster where the hosts are patched one by one. A cold start in November, with everything on one version, worked. The second cold start of this evening worked too. The one in between, with vCenter one version ahead of the control plane VM, did not.

How a Supervisor shutdown and start is documented: [Shut Down a Workload Domain with vSphere Supervisor](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/vcf-shutdown/shut-down-a-workload-domain-with-vsphere-supervisor.html) and [Start a Workload Domain with vSphere Supervisor](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/sddc-startup/start-a-workload-domain-with-vsphere-supervisor.html).

## Fix 2: the host step of the Supervisor upgrade

I started the Supervisor upgrade in the vSphere Client under Kubernetes Infrastructure, tab Updates. The first half ran as described in [How vSphere Supervisor Updates Work](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/vsphere-supervisor-installation-and-configuration/updating-vsphere-supervisor/updating-the-vsphere-with-tanzu-environment/how-vsphere-iaas-contro-plane-updates-work.html): a new control plane VM is created, joins, and the old one is removed.

| Step | Time |
|---|---|
| Upgrade started | 19:52:04 |
| New control plane VM powered on | 19:54:58 |
| New node ready on v1.34.11 | about 19:58 |
| Old control plane VM removed | 20:07:10 |
| Supervisor API not answering | one probe round |

All 90 pods kept running. Then the upgrade reached the step "upgrade host" and stayed there.

In this step the Supervisor updates its agent on each ESX host, the spherelet. It adds the new component to the cluster image in vSphere Lifecycle Manager (vLCM) and asks for a remediation. The [Supervisor release notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vmware-vsphere-supervisor-release-notes.html) say that hosts enter maintenance mode one at a time for this. My lab has one host, and vCenter runs on it. So the remediation found no host that could enter maintenance mode, and the upgrade retried about every six minutes.

What I did, in three parts (all lab only):

1. **A second window with everything off.** All 42 VMs were down after 10 minutes 20 seconds. I installed the one component from the shell in 50 seconds, with no reboot. The Supervisor API did not answer for 18.6 minutes, counted from the shutdown to its first answer after the cold start.
2. **I started the upgrade again** on the Updates page. It went straight to the host step and waited there again. The component was on the host now, but the remediation still looked for a host that could enter maintenance mode.
3. **The next morning I applied the full software specification of the cluster image on the host,** including the block for the Supervisor solution. I had exported the image as an offline bundle before.

```bash
# lab only, on the running host, after a dry run
esxcli software apply -d /vmfs/volumes/<datastore>/<image-bundle>.zip \
  -s software-spec-with-solution.json
```

The command ran 14 seconds and answered "Host is not changed." No package was installed or removed. At the next retry, about six minutes later, the compliance scan said "compliant". One minute after that the upgrade was complete, at 11:18 on 8 December.

My reading: in part 1 I had installed the component alone. The host then had the right package, but no record that it belongs to the Supervisor solution. The full specification wrote that record.

One more detail. I ran every `esxcli software` command with `--dry-run` first. The specification as I had exported it had no solution block. The dry run with that file said it would **remove** the new spherelet. I only saw that because of the dry run.

From the first click to "complete", the upgrade took 15 hours and 26 minutes on the clock. The control plane part took 15 minutes of that.

## Fix 3: leftover pod objects after a cold start

A cold start on one host powers off every vSphere Pod at the same moment. After both cold starts the Supervisor created new pods, and the old pod objects stayed in the list with a state like "NotFound" or "ProviderFailed".

```bash
kubectl get pods -A | awk '$4!="Running" && $4!="Completed"'
```

After the first cold start there were 45 such objects, and new pods stayed "Pending" for 12 minutes. In the lab I restarted the spherelet on the host and deleted the 45 objects. Three minutes later 90 pods were running.

After the second cold start there were 22. Before I deleted them, I checked that each one had a running replacement from the same ReplicaSet. A dry run on the server did that. After the delete: 90 pods running, every deployment at its full replica count.

I know this pattern from the first cold start of this lab in November. On one host it is part of every cold start.

## Fix 4: three worker VMs without a network connection

On the evening of 8 December I found three endpoints that had not answered for a day: fleet lifecycle, the identity broker and the VCF services runtime. Log management was away as well.

The services runtime has four node VMs in my lab. Three of them are workers. In vCenter, the network adapter of all three workers was not connected. The setting "connect at power on" was enabled. The VMs were running, and they had no IP address.

```bash
# lab only
govc device.info -vm <worker-vm> ethernet-0     # Connected: false
govc device.connect -vm <worker-vm> ethernet-0
```

| Fact | Value |
|---|---|
| Three adapters connected | within 11 s |
| All four nodes ready | 43 s later |
| Fleet lifecycle, identity broker, services runtime answering | about 1.5 min later |
| Log management answering | about 14 min later |
| Three endpoints not answering in total | 24 h 56 min |

I have not established why the adapters were disconnected. What I know: during the second cold start I powered these VMs on by hand through the host and not through vCenter. On a cluster with more hosts, a host patch does not need a cold start by hand.

More useful to me than the fix is this: the probe script had logged these three endpoints as down for the whole 24 hours and 56 minutes. During that day I upgraded the Supervisor and worked on the services above it, and all of that worked. The script writes a log and sends no alert, so I did not see the three rows until I looked for something else.

## Fix 5: a locked `root` account on vCenter

This one is not about the one host. The vSphere Client showed a banner that one account was disconnected. The page of SDDC Manager stayed at "initializing".

The cause was the `root` account of the vCenter appliance. It was locked after three failed attempts. I have not established which action caused them. SDDC Manager opens an SSH session to vCenter with this account, so its page waited.

On the vCenter appliance, from the shell of the SSO administrator:

```bash
sudo /usr/sbin/faillock --user root          # shows the failed attempts
sudo /usr/sbin/faillock --user root --reset
```

I changed the password in VCF Operations under Manage > Fleet Management > Passwords. The same action updated the stored password in SDDC Manager. I did not have to enter it there. After a restart of the SDDC Manager appliance, all five of its services were up 3 minutes 20 seconds later, and the banner was gone.

On 7 December the same account had cost the most time in fix 1. The way to the control plane VM of the Supervisor leads through a shell on vCenter, and I could not log in. Since then, a tested shell login on vCenter is a precondition for every window in my lab.

## The upgrade of AI Services in VCF to 3.1

With the Supervisor on the new version, the service on top of it was next. This upgrade needed no fix of its own.

I upgraded the service in the vSphere Client under Kubernetes Infrastructure, tab Services, on the card named "Private AI Services". Three steps:

1. **Add New Version.** I uploaded the service definition file of version 3.1. The Supervisor verified the images in the package within seconds.
2. **Precheck.** The result came at once: compatible, signature verified.
3. **Manage Service.** A wizard with three pages: Configure, Validate, Review. I chose version 3.1 and left the service configuration as it was.

| Fact | Value |
|---|---|
| Service on the Supervisor configured | 47 s after FINISH |
| Instance in the namespace ready | 3 min 51 s after FINISH |
| Model gateway not answering | about 2 min |
| Pods running on the Supervisor afterwards | 90, as before |

I did not have to start anything else. The instance in the namespace followed the service by itself. It ran a database migration job and pulled version 3.1 for its eight deployments. The control plane node of its vSphere Kubernetes Service (VKS) cluster was replaced in under three minutes.

Then I tested from the user side. I ordered a model endpoint from the same catalog item in VCF Automation that I had used before the upgrade. I did not change the template.

![The request form of the catalog item LLM Endpoint in VCF Automation, version 16: project, deployment name, model Qwen3 8B, context window 8192 tokens, four parallel request slots, an 8 GB virtual GPU (vGPU) slice, and the model name in the gateway.](/images/single-host-vcf-lab-fixes-after-the-upgrade-to-9-1-2/request-form.png)

| Fact | Value |
|---|---|
| Order to endpoint ready | 7 min 38 s |
| GPU slice | 8 GB, licensed |
| Request 1 through the gateway | 21 tokens in, 46 out (1 : 2.2), 0.53 s |
| Request 2 through the gateway | 24 tokens in, 61 out (1 : 2.5), 0.65 s |

These are two short requests to see that the path works. They are not a benchmark.

Before these two requests, a first attempt had answered with an error. The cause was mine: a route that I had made by hand in November still held the same routing name. I deleted that route, and the route of the new endpoint was ready in the same second.

## Fix 6: the Kubernetes version of the AI Services cluster

One step was left, and it is not about the one host either. After the upgrade of the service, the VKS cluster of the service kept its Kubernetes version. Changing the version is a separate step.

In my lab, that version change did not start. The cluster had one add-on that was not reconciled, and in my lab the cluster did not begin the upgrade in that state. My lab tooling had shown this add-on as a warning before. I had not looked at it, because everything worked.

In the lab only, I switched the automated monitoring off for this one cluster with a label. The price: VCF Operations gets no metrics from this cluster for now. I do not recommend that for a real environment. There, the add-on gets repaired first.

| Fact | Value |
|---|---|
| Label set | 20:14:00 |
| Version change started | 13 s later |
| New control plane node running | 20:20:17 |
| Worker replaced | 20:22:19 to 20:24:50 |
| Model endpoint ready again | 20:30:23 |
| From the label to the endpoint | 16 min 23 s |

The node with the GPU came back with the new guest driver, and the model endpoint answered again without a new order.

## What I read after a cold start now

For most of these fixes there was something I could have read earlier. So this is the list I go through after a cold start of this lab. Every item only reads.

- **A summary of the probe log over all endpoints,** not only the endpoints I work on that day.
- **The nodes of the services runtime** and the network adapter of each node VM.
- **Pods that are not "Running" or "Completed",** with the one line from fix 3.
- **The add-on conditions of each VKS cluster.** In my lab, a warning there stopped the version change.
- **A shell login on vCenter,** and the failed attempts of `root`.
- **The version pairs.** Before a window I write down which components are on different versions at that moment.

## What I do differently at the next patch

- **Supervisor before the host.** In the order the documentation lists. On one host this still ends in a window for the host step, so I plan that window from the start.
- **One window, not two.** The host patch and the host step of the Supervisor upgrade both need everything off. I had two cold starts on one evening.
- **Dry run for every command on the host.** One dry run in fix 2 showed a removal that I did not expect.
- **No warning stays unread because things work.** Two of the six fixes had been visible in my own tooling before I looked.

## Where the lab stands now

| Layer | State on the evening of 8 December |
|---|---|
| Management components, SDDC Manager, NSX, vCenter, ESX | 9.1.2 |
| Supervisor | upgraded, control plane on v1.34.11 |
| AI Services in VCF | 3.1, instance ready |
| VKS cluster of AI Services | v1.35.10, model endpoint ready |
| Endpoints of the probe | all answering since 22:08 |

The upgrade started on 6 December at 15:13 with the first click. With the state in this table, it is complete.

## What comes next

VCF 9.1.2 brings new functions. Next I validate its highlights in this lab, one at a time.

## Documentation

- Broadcom: [Upgrading to VMware Cloud Foundation 9.1.x](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/deployment/upgrading-cloud-foundation.html), with the order of the components
- Broadcom: [How vSphere Supervisor Updates Work](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/vsphere-supervisor-installation-and-configuration/updating-vsphere-supervisor/updating-the-vsphere-with-tanzu-environment/how-vsphere-iaas-contro-plane-updates-work.html) and the [VMware vSphere Supervisor 9.1 Release Notes](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-service-administration-and-development/9-1/release-notes/vmware-vsphere-supervisor-release-notes.html)
- Broadcom: [Shut Down a Workload Domain with vSphere Supervisor](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/vcf-shutdown/shut-down-a-workload-domain-with-vsphere-supervisor.html) and [Start a Workload Domain with vSphere Supervisor](https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/fleet-management/vcf-shutdown-and-startup/sddc-startup/start-a-workload-domain-with-vsphere-supervisor.html)
- William Lam: [VCF 9.1.1 - Single ESX Host for VCF Fleet, VCF Workload Domain or VCF Cluster](https://williamlam.com/2026/09/vcf-9-1-1-single-esx-host-for-vcf-fleet-vcf-workload-domain-or-vcf-cluster.html), the guide my lab is built on
- My last post: [Single-host VMware Cloud Foundation lab: upgrade to 9.1.2, every step measured](/posts/single-host-vcf-upgrade-to-9-1-2-every-step-measured/)
