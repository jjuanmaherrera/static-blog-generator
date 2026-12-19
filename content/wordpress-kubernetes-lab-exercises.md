---
title: Hands-on Lab Kubernetes Exercise - WordPress
description: Hands-on lab experience deploying a application end-to-end.
tags: [kubernetes, cka]
---

## Goal and lab assumptions

Build WordPress backed by MySQL in Kubernetes, starting from an empty namespace. You will create storage, configuration, credentials, Deployments, Services, RBAC, Ingress, and NetworkPolicies, then validate persistence and troubleshoot failures.

Assumptions:
- Use a disposable Kubernetes v1.37 lab cluster.
- A default StorageClass is available, or you can provision PVs manually.
- An Ingress controller is needed for the Ingress exercise.
- A CNI plugin that enforces NetworkPolicy is needed for the network-policy exercises.
- Use test credentials only. Do not commit Secret values to Git.
- Example images: `mysql:8.4` and `wordpress:6`; pin exact versions or digests in controlled environments.
- Start with one WordPress replica. Do not scale it with a `ReadWriteOnce` uploads volume; multiple replicas need shared storage such as `ReadWriteMany` or a different uploads architecture.

## Target architecture

![Kubernetes - Wordpress example](images/k8s-deployment-wordpress-example-diagram.png)

> WordPress does not need Kubernetes API access to serve web traffic. The RBAC task is a separate least-privilege exercise; do not grant broad permissions just to make WordPress run.

---

## Exercise 0 — Inspect the cluster

::: question
1. Display your current context and cluster information.

`kubectl get nodes -o wide`
:::


2. List nodes and verify they are Ready.
3. Inspect StorageClasses and identify the default.
4. Check whether an IngressClass exists.
5. Determine whether your CNI enforces NetworkPolicy.
6. Create a working directory for manifests.

**Pass criteria:** You know which storage class to use and whether Ingress and NetworkPolicy tasks are supported.

Useful commands: `kubectl config current-context`, `kubectl cluster-info`, `kubectl get nodes -o wide`, `kubectl get storageclass`, `kubectl get ingressclass`, `kubectl get pods -A`.

## Exercise 1 — Create the namespace

1. Create a namespace named `wordpress`.
2. Add an application label to it.
3. Set it as your current namespace, or use `-n wordpress` consistently.
4. Verify that resources are isolated in this namespace.

**Pass criteria:** The namespace exists and is labelled.

## Exercise 2 — Provision persistent storage

Create two PVCs in `wordpress`:

| PVC | Capacity | Access mode | Mount purpose |
|---|---:|---|---|
| `mysql-pvc` | 5Gi | `ReadWriteOnce` | MySQL data directory |
| `wordpress-pvc` | 5Gi | `ReadWriteOnce` | WordPress files and uploads |

Tasks:

1. Inspect the StorageClass provisioner and volume binding mode.
2. Create both claims using the appropriate StorageClass.
3. Wait for them to become Bound.
4. Describe each PVC and inspect events.
5. Find the PVs associated with the claims and record their reclaim policy.

**Pass criteria:** Both PVCs are Bound and you can identify their PVs.

**Troubleshoot:** If a PVC stays Pending, inspect events. Check for a missing StorageClass, unavailable provisioner, unsupported access mode, insufficient capacity, or delayed binding.

## Exercise 3 — Create the database Secret

Create `wordpress-db-secret` with keys:
- `MYSQL_ROOT_PASSWORD`
- `MYSQL_DATABASE` (use `wordpress`)
- `MYSQL_USER` (use `wpuser`)
- `MYSQL_PASSWORD`

Tasks:
1. Create the Secret imperatively or from YAML.
2. Verify the keys exist without printing decoded values.
3. Explain why passwords belong in a Secret rather than a ConfigMap.
4. Explain why base64 is encoding, not encryption.
5. Find out how your cluster protects Secrets at rest and restricts access to them.

**Pass criteria:** The Secret exists with all four keys, and your verification does not reveal credentials.

## Exercise 4 — Create application configuration

Create a ConfigMap named `wordpress-config` with:
- `WORDPRESS_DEBUG` set to `0`
- `WORDPRESS_CONFIG_EXTRA` containing a valid PHP configuration fragment that disables file editing in the WordPress dashboard.

Tasks:
1. Create and inspect the ConfigMap.
2. Explain which settings are safe for a ConfigMap and which must be Secret values.
3. Decide how the Deployment will inject these values into the container.

**Pass criteria:** The ConfigMap exists and contains non-sensitive configuration.

## Exercise 5 — Deploy MySQL

Create a Deployment named `mysql` with:
- One replica and image `mysql:8.4`
- Container port `3306`
- Environment variables sourced from `wordpress-db-secret`
- `mysql-pvc` mounted at `/var/lib/mysql`
- CPU and memory requests and limits
- A readiness probe that verifies MySQL is ready to accept connections
- A liveness probe with suitable startup delay and thresholds

Tasks:
1. Write and apply the manifest.
2. Watch the Pod until Ready.
3. Inspect events and logs.
4. Confirm the PVC is mounted.
5. Verify initialization without exposing passwords.

**Pass criteria:** One MySQL replica is available, its Pod is Ready, and the data volume is mounted.

**Troubleshoot:** Investigate a wrong Secret key, unbound PVC, insufficient memory, or incorrect mount path using `describe`, events, and logs.

## Exercise 6 — Expose MySQL internally

Create a Service named `mysql`:
- Type `ClusterIP`
- Port and targetPort `3306`
- Selector matching the MySQL Pod labels

Tasks:
1. Create the Service.
2. Inspect its selector and endpoints.
3. Launch a temporary diagnostic Pod in the namespace.
4. Resolve `mysql` using cluster DNS.
5. Test TCP connectivity to `mysql:3306`.
6. Explain why MySQL should not be publicly exposed for this lab.

**Pass criteria:** The Service has a ready endpoint, DNS resolves, and TCP connectivity succeeds.

## Exercise 7 — Configure ServiceAccount and RBAC

1. Create ServiceAccount `wordpress-sa`.
2. Create a namespace Role that permits only `get`, `list`, and `watch` on Pods.
3. Bind it to `wordpress-sa` with a RoleBinding.
4. Use `kubectl auth can-i` to verify that listing Pods is allowed.
5. Verify that creating Pods, reading Secrets, and modifying Deployments are denied.
6. Explain Role versus ClusterRole and RoleBinding versus ClusterRoleBinding.
7. Configure the WordPress Deployment to use this ServiceAccount.
8. Disable automatic API token mounting in the WordPress Pod unless the workload actually needs Kubernetes API access.

**Pass criteria:** The allowed action is authorized, prohibited actions are denied, and no broad permissions are granted.

## Exercise 8 — Deploy WordPress

Create Deployment `wordpress` with:
- One replica and image `wordpress:6`
- Container port `80`
- ServiceAccount `wordpress-sa`
- `WORDPRESS_DB_HOST` set to `mysql:3306`
- `WORDPRESS_DB_NAME`, `WORDPRESS_DB_USER`, and `WORDPRESS_DB_PASSWORD` sourced from the matching Secret keys
- `WORDPRESS_DEBUG` and `WORDPRESS_CONFIG_EXTRA` sourced from the ConfigMap
- `wordpress-pvc` mounted at `/var/www/html`
- CPU and memory requests and limits
- A readiness probe for the HTTP endpoint
- A liveness probe with suitable initial delay and thresholds

Tasks:
1. Write and apply the Deployment.
2. Wait for the Pod to become Ready.
3. Inspect environment variable sources without exposing Secret values.
4. Confirm the volume mount.
5. Inspect rollout status and logs.
6. Verify WordPress can connect to MySQL.

**Pass criteria:** The Deployment has one available replica, the Pod is Ready, the PVC is mounted, and WordPress connects to the database.

**Troubleshoot:** Intentionally break one database environment variable reference. Diagnose the failure and restore the correct reference.

## Exercise 9 — Expose WordPress inside the cluster

Create Service `wordpress`:
- Type `ClusterIP`
- Port `80`, targetPort `80`
- Selector matching the WordPress Pod labels

Tasks:
1. Create the Service and inspect its endpoints.
2. Use a temporary curl-capable Pod to request `http://wordpress`.
3. Inspect the HTTP status and headers.
4. Explain ClusterIP versus NodePort versus LoadBalancer.

**Pass criteria:** The Service has a ready endpoint and an in-cluster client receives an HTTP response.

## Exercise 10 — Configure Ingress (optional if no controller)

1. Identify the installed IngressClass.
2. Create Ingress `wordpress`.
3. Route host `wordpress.example.test`, path `/`, to Service `wordpress` port `80`.
4. Set the correct IngressClass.
5. Inspect its address and events.
6. Test using the controller address and a Host header; use a temporary hosts-file entry if needed.
7. Explain where TLS configuration belongs and what a TLS Secret contains.

**Pass criteria:** Requests for `wordpress.example.test` reach the WordPress application.

**Optional:** Configure HTTPS using a lab certificate and TLS Secret.

## Exercise 11 — Apply NetworkPolicies

Requires a CNI that enforces NetworkPolicy; otherwise objects may be accepted but have no effect.

Create policies implementing this intent:
1. Deny unsolicited ingress to application Pods by default.
2. Allow approved Ingress/controller traffic to WordPress on TCP `80`.
3. Allow WordPress Pods to connect to MySQL on TCP `3306`.
4. Allow MySQL ingress only from WordPress Pods on TCP `3306`.
5. Preserve DNS access to cluster DNS.
6. If you add egress restrictions, account for DNS and any other traffic required by your environment.

Tasks:
- Label Pods consistently.
- Create and inspect the policies.
- Verify WordPress-to-MySQL traffic succeeds.
- Verify an unrelated Pod cannot connect to MySQL.
- Verify DNS still works.
- Explain which Pods each policy selects.

**Pass criteria:** Required traffic works, unapproved database access is blocked, and DNS continues to work.

**Troubleshoot:** Introduce an incorrect Pod selector, diagnose the blocked traffic, and correct it.

## Exercise 12 — Prove persistence

1. Complete WordPress setup and create a test post or upload a test image.
2. Record the WordPress and MySQL Pod names.
3. Delete only the WordPress Pod and wait for its Deployment to recreate it.
4. Verify the site and uploaded file remain.
5. Delete only the MySQL Pod and wait for it to be recreated.
6. Verify database content remains.
7. Inspect PVCs and PVs.
8. Explain the difference between deleting a Pod, PVC, and PV, and how the reclaim policy affects data.

**Pass criteria:** Application data survives Pod replacement and both PVCs remain Bound.

> Do not delete the PVCs in this exercise. Depending on the reclaim policy and storage backend, deleting a claim can lead to data loss.

## Exercise 13 — Update configuration and credentials

1. Change a non-sensitive ConfigMap value.
2. Observe whether a running container sees the change.
3. Determine whether the application needs a restart to consume it.
4. In a controlled test, rotate a database credential and explain the coordination required between MySQL and WordPress.
5. Explain why changing a Secret does not guarantee an application has reloaded the value.
6. Trigger a controlled Deployment rollout restart and verify health.

**Pass criteria:** You can explain environment-variable refresh behavior versus mounted ConfigMap/Secret files and perform a safe rollout.

## Exercise 14 — Deployment lifecycle and scaling

1. Inspect WordPress rollout history.
2. Update the WordPress image to another valid tag.
3. Watch the rolling update and verify readiness.
4. Roll back to the previous revision.
5. Change resource requests and limits.
6. Scale to zero and back to one.
7. Explain why two replicas may not work correctly with the `ReadWriteOnce` uploads PVC.
8. Describe what would be needed for a highly available WordPress frontend.

**Pass criteria:** You can inspect history, update, roll back, scale, and explain storage implications.

## Exercise 15 — Troubleshooting scenarios

Perform these in a disposable lab and restore the application after each scenario.

### A. WordPress is CrashLoopBackOff
- Inspect Pod events and previous logs.
- Check environment variable references.
- Check MySQL readiness and connectivity.
- Identify and fix the cause.

### B. WordPress Service has no endpoints
- Compare Service selectors with Pod labels.
- Check Pod readiness.
- Correct the selector or readiness issue.

### C. MySQL Pod is Pending
- Inspect Pod and PVC events.
- Check StorageClass and volume binding.
- Check node capacity and scheduling constraints.

### D. WordPress reports a database connection error
- Verify MySQL Service DNS and port.
- Verify Secret key references.
- Check MySQL readiness and NetworkPolicy.
- Verify database/user initialization.

### E. Ingress returns 404 or 503
- Inspect IngressClass and controller health.
- Check host/path rules and backend Service port.
- Verify Service endpoints and controller logs.

### F. NetworkPolicy blocks all traffic
- Identify selected Pods.
- Check ingress and egress independently.
- Check DNS egress.
- Correct the policy and retest both allowed and denied traffic.

For each scenario, record the symptom, investigation commands, root cause, fix, and proof of recovery.

## Exercise 16 — Final end-to-end validation

- [ ] Namespace `wordpress` exists.
- [ ] `mysql-pvc` and `wordpress-pvc` are Bound.
- [ ] `wordpress-db-secret` contains all required keys.
- [ ] `wordpress-config` contains non-sensitive settings.
- [ ] MySQL Deployment is available.
- [ ] MySQL Service has ready endpoints.
- [ ] `wordpress-sa`, Role, and RoleBinding exist.
- [ ] WordPress Deployment is available.
- [ ] WordPress Service has ready endpoints.
- [ ] Ingress routes traffic, if a controller is installed.
- [ ] NetworkPolicies enforce the intended rules, if supported.
- [ ] WordPress connects to MySQL.
- [ ] Content survives Pod replacement.
- [ ] No container is repeatedly restarting.
- [ ] Resource requests and limits are configured.

Capture these outputs for your lab notes:

```bash
kubectl get all -n wordpress
kubectl get pvc -n wordpress
kubectl get pv
kubectl get configmap,secret,serviceaccount -n wordpress
kubectl get role,rolebinding,networkpolicy -n wordpress
kubectl get ingress -n wordpress
kubectl get events -n wordpress --sort-by=.metadata.creationTimestamp
```

Note: PVs are cluster-scoped, so list them without `-n wordpress`.

## Optional CKA speed challenge

Set a 30-minute timer. Starting with a clean namespace, rebuild the core application:
1. Namespace
2. Secret and ConfigMap
3. PVCs
4. MySQL Deployment and Service
5. WordPress ServiceAccount, Role, and RoleBinding
6. WordPress Deployment and Service
7. Verify workload readiness and Service endpoints

Be prepared to explain each resource, whether it is namespaced or cluster-scoped, and how you would troubleshoot a failed Pod using `kubectl describe`, logs, events, and `kubectl get`.

## Concepts to explain after completing the lab

- Deployment, ReplicaSet, and Pod
- Service selectors and endpoints
- ClusterIP, NodePort, and LoadBalancer
- Ingress and Ingress controller
- ConfigMap versus Secret
- PV, PVC, and StorageClass
- `ReadWriteOnce` versus `ReadWriteMany`
- ServiceAccount, Role, and RoleBinding
- Role versus ClusterRole
- NetworkPolicy ingress and egress
- Readiness versus liveness probes
- Resource requests versus limits
- Rolling updates and rollbacks
- Troubleshooting with events, logs, and resource descriptions
