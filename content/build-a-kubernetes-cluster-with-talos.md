---
title:  Building a Kubernetes Cluster with Talos Linux.
description: Deploy a Kubernetes cluster with Linux Talos on Dell 3060 Micro
tags: [Kubernetes]
---

Talos Linux is an operating system built for one job: running Kubernetes. There is no SSH, no shell and no package manager. You configure the whole machine through an API, using a single CLI tool called `talosctl`. That makes it a great fit for a small homelab: every node is configured declaratively, and rebuilding one is a matter of re-applying a YAML file.

In this post I walk through how I built a Kubernetes cluster on four Dell 3060 mini PCs, from bootable USB to a healthy `kubectl get nodes`.

## Prerequisites

### A bootable Talos image

Head to [factory.talos.dev](https://factory.talos.dev/) and create a bootable asset with the wizard, picking the options that match your hardware or VM.

One thing to keep in mind: Talos has no package manager, so anything your hardware needs (firmware, drivers, system extensions) has to be selected in the Image Factory *before* you build the image. You can't install it later.

I downloaded the image and wrote it to a USB stick, which I used to boot and install each host in turn.

### Tooling on your workstation

Install `talosctl`. The [official guide](https://docs.siderolabs.com/talos/v1.14/getting-started/talosctl) covers every installation option, but on macOS with Homebrew it looks like this:

```bash
brew tap siderolabs/tap
brew trust siderolabs/tap
brew install siderolabs/tap/talosctl
```

You'll also need:

- `kubectl`
- the Cilium CLI (`cilium`)
- an editor for the YAML configs: VS Code, Vim, whatever you like

## Configuring the control plane

Boot the first host from the USB stick. Talos will start in maintenance mode and wait for a configuration, listening on the IP it got from your network (check your router or the console output).

### Find the install disk

Ask the node which disks it sees:

```bash
talosctl get disks --insecure --nodes <control-plane-ip>
```

The `--insecure` flag is needed because the node doesn't have any certificates yet. Note the disk you want Talos installed on (for example `sda`).

### Generate the cluster configuration

```bash
talosctl gen config <cluster-name> https://<control-plane-ip>:6443 --install-disk /dev/<disk>
```

This creates three files:

- `controlplane.yaml`: the machine configuration for control plane nodes
- `worker.yaml`: the machine configuration for worker nodes
- `talosconfig`: the client configuration `talosctl` uses to talk to your cluster

Keep these safe. They contain the secrets for your cluster.

### Optional tweaks

**Set a hostname.** Add a `HostnameConfig` document to the configuration:

```yaml
apiVersion: v1alpha1
kind: HostnameConfig
hostname: dell-01
```

**Allow workloads on the control plane.** By default the control plane node is tainted so regular pods don't land on it. With a small cluster of mini PCs I want every node to pull its weight, so I removed the taint by commenting out (or deleting) these lines in `controlplane.yaml`:

```yaml
# taints:
#    node-role.kubernetes.io/control-plane: NoSchedule
```

### Install the control plane

```bash
talosctl apply-config --insecure --nodes <control-plane-ip> --file controlplane.yaml
```

The node installs Talos to disk and reboots. Remove the USB stick when it does so it doesn't boot from it again.

## Configuring the worker nodes

Repeat the process for each worker. Boot the host from the USB stick and look up its disks:

```bash
talosctl get disks -n 192.168.1.195 --insecure
```

```text
NODE            NAMESPACE   TYPE   ID    VERSION   SIZE     READ ONLY   TRANSPORT   ROTATIONAL   MODEL
192.168.1.195   runtime     Disk   sda   2         128 GB   false       sata                     SK hynix SC311 S
192.168.1.195   runtime     Disk   sdb   7         15 GB    false       usb         true         Cruzer Blade
```

Here `sda` is the 128 GB SATA SSD, which is where Talos goes. `sdb` is the USB stick I booted from, so make sure you don't pick that one.

Then apply the worker configuration:

```bash
talosctl apply-config --insecure --nodes <worker-ip> --file worker.yaml
```

Do this for every worker. In my case that's three workers plus the control plane, for a total of four nodes.

## Bootstrapping etcd

Once the machines have rebooted into their installed system, bootstrap the etcd cluster. This is done **once**, against a single control plane node:

```bash
talosctl bootstrap --nodes <control-plane-ip> --talosconfig=./talosconfig
```

Then check that everything is healthy:

```bash
talosctl --nodes <control-plane-ip> --talosconfig=./talosconfig health
```

## Connecting to the cluster

Fetch the kubeconfig:

```bash
talosctl kubeconfig --nodes <control-plane-ip> --talosconfig=./talosconfig
```

And check the nodes:

```bash
kubectl get nodes
```

You should see all four nodes listed. At this point you have a working Kubernetes cluster.

## Useful commands

Since there's no SSH, `talosctl` is how you look inside a node.

**Talos dashboard.** The same view you'd see with a monitor plugged into the server:

```bash
talosctl dashboard -n <control-plane-ip> -e <control-plane-ip> --talosconfig=./talosconfig
```

**Follow logs** of a service, here etcd:

```bash
talosctl logs -f -n <control-plane-ip> -e <control-plane-ip> --talosconfig=./talosconfig etcd
```

**Service status:**

```bash
talosctl -n <control-plane-ip> -e <control-plane-ip> --talosconfig=./talosconfig services
```

## Wrapping up

The whole setup comes down to a handful of commands: build an image, generate configs, apply them to each node, bootstrap etcd once, and grab your kubeconfig. Because everything lives in YAML files, reinstalling a node is just booting it again and re-applying its config.

Next up is networking: I installed the Cilium CLI for that, which will be the next step for this cluster.
