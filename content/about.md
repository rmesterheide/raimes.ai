---
title: "About"
ShowToc: false
ShowReadingTime: false
---

<img src="/images/raiko.jpg" class="about-photo" alt="Raiko Mesterheide" width="128" height="128">

I'm Raiko, a solutions architect for infrastructure at Broadcom. My job is to
make a private cloud platform get used: enterprise customers go from "we have
VMware Cloud Foundation" to teams that actually run their workloads on it, with
the processes and the operating model that keep it running. That means cloud
native in the Cloud Native Computing Foundation (CNCF) sense, Kubernetes on
vSphere Kubernetes Service (VKS), and lately Private AI on top. I try things out
in my homelab: two GPUs, local models, and a Mac mini that is
always on and runs Claude Code. The [lab page](/lab/) shows what
runs there today. Opinions here are mine, not my
employer's.

This site is where I document what I learn about:

- **Claude Code** as a daily tool: workflows, skills, memory, the things that
  went wrong and how I fixed them.
- **Private AI**: running models on my own hardware, at home and in a VMware
  Cloud Foundation lab.
- **Homelab infrastructure**: network, storage and the services that everything
  else depends on.

Everything here is written in English so it is useful to as many people as
possible. The site is built with [Hugo](https://gohugo.io) and the [PaperMod](https://github.com/adityatelange/hugo-PaperMod) theme and hosted on
a Hetzner web hosting package in Nuremberg, Germany. The source is on
[GitHub](https://github.com/rmesterheide/raimes.ai).

## How this site is written

Every post here is written with Claude Code, and this is how the work is split.

I choose the topics, run the measurements and give the talks myself. The opinions are mine. The drafts start from my notes: speaker notes, lab logs, benchmark results, the project notes I keep next to the code. Claude Code turns those into a first version of the text. I read every draft, shorten it and correct what is wrong. I publish only what I would say myself, and I am responsible for any mistakes.

Numbers come from my own measurements or from a named public source. Where a number depends on the setup, the post says so, including the hardware it was measured on. When I find an error after publishing, I correct it in the post with a date, not silently.

Posts written this way carry a short note at the end that links here. I keep the note because this site is about working with Claude Code, and the posts are an example of that work. The drafting rules are in the [repository](https://github.com/rmesterheide/raimes.ai).

## How this site runs

Every push to the main branch of the repository builds and deploys the site. I read each post first on a private preview, and Claude checks the language in a separate pass. The page-view counter sets no cookie and stores no IP address.
