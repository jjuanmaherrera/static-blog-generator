---
title: Kubernetes Knowledge Check
description: Test your Kubernetes expertise with these quick questions.
tags: [kubernetes, quiz]
---

Test your knowledge of Kubernetes with this quick quiz. Each question has a toggleable answer with explanation and references.

::: question
What is the primary purpose of a Kubernetes Pod?

A Pod is the smallest deployable unit in Kubernetes that can be created and managed. It represents a single instance of a running process in your cluster and can contain one or more containers that share storage and network resources.
:::

::: question
Which command is used to view the logs of a specific pod?

Use the following command:
`kubectl logs <pod-name>`

You can also specify a container if the pod has more than one:
`kubectl logs <pod-name> -c <container-name>`
:::

::: question
What is the difference between a `Deployment` and a `ReplicaSet`?

A **ReplicaSet** ensures that a specified number of pod replicas are running at any given time.

A **Deployment** is a higher-level object that manages ReplicaSets. It provides declarative updates for Pods and ReplicaSets, allowing you to perform rolling updates and rollbacks easily.
:::

::: question
How do you check the status of all nodes in a cluster?

`kubectl get nodes`

This command provides a list of all nodes, their status (Ready/NotReady), roles, age, and version.
:::

::: question
What does the `kubectl apply -f <file>` command do?

It applies a configuration to the cluster from a file. This is a **declarative** operation; Kubernetes looks at the desired state defined in the file and makes changes to the cluster to match that state.

See the [Kubernetes documentation](https://kubernetes.io/docs/reference/kubectl/api-resources/) for more details.
:::

Good luck with your Kubernetes journey!
