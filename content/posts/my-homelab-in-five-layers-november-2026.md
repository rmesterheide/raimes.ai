---
title: "My homelab in five layers, November 2026"
date: 2026-11-03T08:10:00+01:00
draft: false
written_with_claude: true
cover:
  image: "/images/covers/my-homelab-in-five-layers-november-2026.jpg"
  alt: "My homelab in five layers, November 2026"
categories: ["homelab-ai"]
tags: ["homelab", "claude-code", "private-ai"]
summary: "The October picture of my house, redrawn three weeks later: the big server is back on with a job, one gateway instead of two, and two new cloud boxes that only the lab depends on. The layers held, the boxes inside them changed."
---

{{< naming-note >}}

Every few months I draw the whole setup on one page. Not because anything is finished, but because the drawing shows what the week-by-week work hides: which parts have one job, which parts have three, and where the house would notice if a machine went away.

Here is the November 2026 version, with five layers. The [October version](/posts/my-homelab-in-five-layers/) appeared on 15 October 2026. Three weeks later three of the five layers had changed enough that the picture was wrong, so here is the post again with a new card and a section on what changed. The [October card](/images/homelab-october-2026/architecture-card.svg) stays online for comparison.

![My homelab in five layers, November 2026](/images/homelab-november-2026/architecture-card.svg)

[Full-size PNG](/images/homelab-november-2026/architecture-card.png), 2400 × 3000 px.

## What changed since October

**The big server is back on, with a job.** In October the EPYC server was the grey box in the compute layer: 32 cores, 512 GB of memory, not switched on this year. Since 19 October it runs vSphere 9.1.1 with a Supervisor cluster, vSphere Kubernetes Service (VKS) and Private AI Services (PAIS) 3.0. A used RTX A5000 went in on 27 October, first in passthrough, since 31 October as NVIDIA virtual GPU (vGPU). Today the card is cut into six slices and each slice serves one model endpoint behind the same gateway. VMware Cloud Foundation (VCF) Operations watches the card. The whole route is written up in the series that starts with [part 1](/posts/kubernetes-api-on-vsphere-in-one-evening/). The lab has its own VLANs and its own DNS zone, it is started and stopped by script, and nothing in the house depends on it. That last sentence is the rule from October, and it still holds.

**One gateway instead of two.** The network layer used to be a UDM Pro Max behind the provider's 10G router, which meant double network address translation (NAT) and no IPv6 in the house. On 20 October a UniFi Cloud Gateway Fiber replaced both. It dials the Point-to-Point Protocol over Ethernet (PPPoE) connection itself. The public IPv4 address sits on the gateway, and IPv6 arrived on 23 October. The daily speed test from the 4090 now reads about 8 Gbit/s down and 6 Gbit/s up, against a tariff of 10 and 1. The old chain capped the upload at 1 Gbit/s, so the limit was the second router, not the provider. The camera recordings moved to a separate UniFi Network Video Recorder (UNVR). The 10G backbone is unchanged, the EPYC host now hangs on it too.

**The 3090 is gone.** In October it was retired and for sale. It was sold on 22 October, and the plan to move its card into the EPYC server was replaced by the A5000. The 4090 workstation, which in October "ran only on demand", has run around the clock since 4 October. It carries the voice chain, and at night it draws the pictures and the ten-second clips for the kitchen tablet.

**The cloud layer has two new boxes the lab depends on.** NVIDIA's licensing portal hands out the vGPU licences (an evaluation until January 2027, with a cloud licence server and 24-hour leases), and Broadcom's registry delivers the PAIS images. Both are lab dependencies, not household ones. The rule for the house is unchanged: nothing in it needs the cloud layer.

**Smaller changes.** My five-year-old now talks to the voice box through Whisper on the 4090 instead of a cloud speech-to-text service, because the cloud service misheard one-word answers. The kitchen tablet shows twenty jungle animals until 7 November, then the dinosaurs return. Home Assistant shows the blog's visitor numbers as five circles.

The rest of the post is the October text, corrected where the facts changed. If you read it in October, you can stop here.

## Starting point: everything ran on the laptop

Until two weeks ago the MacBook was the centre. It held the notes, the project folders, the Claude Code sessions and the background jobs: the notes sync, the nightly documentation backup, the workers for my cloud apps. When the lid closed, the jobs stopped.

Most of the hardware had been there for years: the UniFi network with 10 Gbit between the racks, the Synology network-attached storage (NAS), a GPU server, the EPYC box. This year added a second GPU workstation, a Mac mini and two datacenter SSDs. The hardware was fine. The problem was that the laptop was still the only place that knew everything.

## What broke

Three things, each in its own layer.

**The context had no home.** Claude Code keys its memory to the project folder on the machine where a session runs. With sessions on the laptop and services on the Mac mini, the two machines had two memories, and the services on the Mini could not reach the project folders at all. Every job that needed them needed the laptop open.

**The storage was slower than it looked.** The NAS sat on a 10 Gbit link that measured 6.4 Gbit/s raw. Large copies were still slow. The two consumer SSDs inside started at 459 MB/s and fell to 25 MB/s within three minutes of sustained writes, which is typical once the cache of single-level cell (SLC) flash is full. The network was never the bottleneck, the drives were.

**The cloud charged for reads.** Two small apps of mine run on Cloud Run with a bucket mounted as a file system. Every directory listing was a billed operation, and a worker that asked "any work for me?" every ten seconds produced about 2.50 € a day with no work at all.

## What fixed it

**One always-on node holds the context.** The Mac mini became the command post. Claude Code runs there, headless, encrypted disk, on the 10 Gbit switch. Two accounts split the roles. One account runs the interactive sessions with full context: projects, memory, skills, SSH keys to every other machine. The other account runs the unattended jobs as LaunchDaemons: morning report, a news radar, the workers for the two cloud apps, a sensor for the kitchen tablet, a nightly git backup of all documentation. That account has no mail, no passwords and read-only rules. The MacBook and the iPhone only steer. The session never leaves the Mini, and a small mod above the prompt shows the host name and account so I can see where I am.

**Every other layer got exactly one job.** The RTX 4090 workstation does the heavy work for voice and images and runs around the clock. Whisper transcribes a spoken command in 0.07 seconds, a local 14B model answers, a local text-to-speech engine speaks. The old 3090 that used to share these jobs was sold. The third machine in that layer is a 32-core EPYC server with 512 GB of error-correcting code (ECC) memory and local NVMe, built in 2024 for nested VCF Holodeck deployments ([the build story is on Medium](https://medium.com/@rmesterheide/why-i-switched-from-intel-to-amd-epyc-for-my-homelab-9cc182dfe230)). In October it was powered off. Now it is the vSphere lab with the A5000, see above. The NAS got a second volume on two datacenter SSDs with power-loss protection and no drop in write speed, and since October it also serves a Network File System (NFS) datastore to the lab. Home Assistant stays on a Raspberry Pi. It is the broker in the voice path, not the compute, so it never needed more hardware.

**The cloud got a cap and a cache.** The apps now serve reads from memory and write through only on changes. Bucket operations fell from about 5,600 per two minutes to under ten. A budget function detaches billing from the project at 50 € and was tested with a fake alert before I trusted it. The rest of the cloud layer is kept simple on purpose: GitHub holds the private repos, receives the nightly documentation backup and pushes this blog to a Hetzner web host through Actions (the server writes anonymised logs, so I get visitor numbers without a tracker; moved on 2026-10-17, GitHub Pages before); GoDaddy holds the domains and DNS. I built it so that nothing in the house depends on the cloud layer.

## The layer the family touches

The bottom layer is the only one anybody else in the house notices. A Home Assistant Voice box in the kitchen with two wake words: one chain listens through Whisper on the 4090 and answers through Claude Haiku for my five-year-old, the other stays entirely in the house and answers in about a second. In practice only the five-year-old talks to the box. Next to it stands a kitchen tablet. It shows animal cards, a new story every morning and a short clip per animal, and it has a quiz and a counting game where the box asks and the child answers. The box speaks only when a button is pressed. I chose this on purpose.

The four layers above keep this one running when I am not home.

## Try it: draw your own card

The picture above is not a screenshot of a diagram tool. It is an SVG written by a short Python script and rendered to PNG by headless Chrome, so it lives next to the documentation and gets rebuilt when something changes. The render step is the part people ask about. On a Mac with Google Chrome installed:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --user-data-dir=/tmp/chrome-render --force-device-scale-factor=2 \
  --window-size=1200,1500 --hide-scrollbars \
  --screenshot=<output>.png "file://<path-to>/card.html"
```

`card.html` is a one-line wrapper that removes the browser margin, otherwise the bottom 8 px of the drawing are cut off:

```html
<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;padding:0;background:#0b0f14;overflow:hidden}img{display:block}</style>
</head><body><img src="file://<path-to>/card.svg" width="1200" height="1500"></body></html>
```

Expected result: a 2400 × 3000 px PNG, crisp text, no scrollbar, the same file every time you run it. To update the card, change the SVG and run the command again. This November version took one evening: edit the text in the script, run it, render, done. The source of my card is in the private homelab repo; the SVG itself is [linked above](/images/homelab-november-2026/architecture-card.svg) if you want a starting point.

## What I would do differently

Benchmark the drives before blaming the network. The 10 Gbit gear had been in place for years and was never the problem. A month of measurements proved that, and the fix was two SSDs.

Decide the always-on node before buying GPUs. The two workstations were bought as the future home of everything. In the October picture they did one job each, one of them was leaving, and the biggest machine in the house was powered off. In the November picture the biggest machine is back on, but as a lab with a question to answer, not as the home of everything.

And draw the card earlier. Drawn after the move, the picture makes the one-job-per-layer rule look obvious. If I had drawn it before, I would have skipped the detour through two GPU machines. Redrawing it three weeks later showed something else: the layers held, only the boxes inside them changed.
