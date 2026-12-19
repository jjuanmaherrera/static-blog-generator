agregando load balancer e ingress-controller

## Cilium LB-Ipam

`disable-kubeproxy-cp.yaml`

```bash
apiVersion: v1alpha1
kind: KubeProxyConfig
enabled: false
```

`talosctl patch mc --nodes <control-plane-ip> --patch .\disable-kubeproxy-cp.yaml`


Delete kube-proxy daemon set


`kubectl -n kube-system get ds kube-proxy`

`kubectl -n kube-system delete ds kube-proxy`

check kube-proxy pods are gone

`kubectl get pods -A`

Generate Cilium manifest

```bash
helm template cilium cilium/cilium --version 1.20.5 \
    --namespace kube-system \
    --set ipam.mode=kubernetes \
    --set kubeProxyReplacement=true \
    --set k8sServiceHost=localhost \
    --set k8sServicePort=7445 \
    --set l2announcements.enabled=true \
    --set k8sClientRateLimit.qps=10 \
    --set k8sClientRateLimit.burst=20 \
    --set securityContext.capabilities.ciliumAgent="{CHOWN,KILL,NET_ADMIN,NET_RAW,IPC_LOCK,SYS_ADMIN,SYS_RESOURCE,DAC_OVERRIDE,FOWNER,SETGID,SETUID}" \
    --set securityContext.capabilities.cleanCiliumState="{NET_ADMIN,SYS_ADMIN,SYS_RESOURCE}" \
    --set cgroup.autoMount.enabled=false \
    --set cgroup.hostRoot=/sys/fs/cgroup > cilium.yaml
```

Apply the manifest

`kubectl apply -f ./cilium.yaml`

Create a `CiliumLoadBalancerIPPool`

I split my network on a /26. One subnet is dedicated to LoadBalancer.

Verify interface name on talos linux

`talosctl get links -n <node-ip>`


```yaml
apiVersion: cilium.io/v2
kind: CiliumLoadBalancerIPPool
metadata:
  name: k8s-lb-pool
spec:
  blocks:
    - start: 192.168.1.129
      stop: 192.168.1.190
---
apiVersion: cilium.io/v2alpha1
kind: CiliumL2AnnouncementPolicy
metadata:
  name: default-l2
spec:
  loadBalancerIPs: true
  interfaces:
    - ^enp.*      # adjust to your NIC name, e.g. eth0 / enp0s31f6

```

Create the resources

`kubectl apply -f cilium-lb-pool.yaml`

Test LB

`kubectl create deployment nginx --image=nginx:1.26`

`kubectl expose deployment nginx --type=LoadBalancer --port=80`

```bash
NAME            TYPE           CLUSTER-IP       EXTERNAL-IP     PORT(S)        AGE
service/nginx   LoadBalancer   10.107.153.158   192.168.1.129   80:30677/TCP   116m
```


## Ingress-Controller

Based on https://docs.f5.com/nginx-ingress-controller/install/manifests/

Clone kubernetes-ingress

`git clone https://github.com/nginx/kubernetes-ingress.git --branch v5.8.1`

Namespace and service account

`kubectl apply -f deployments/common/ns-and-sa.yaml`

Cluster role and binding for service account

`kubectl apply -f deployments/rbac/rbac.yaml`

NGINX configuration

`kubectl apply -f deployments/common/nginx-config.yaml`

NGINX Ingress class

`kubectl apply -f deployments/common/ingress-class.yaml`

Add the custom resources

```bash
kubectl apply -f config/crd/bases/k8s.nginx.org_virtualservers.yaml
kubectl apply -f config/crd/bases/k8s.nginx.org_virtualserverroutes.yaml
kubectl apply -f config/crd/bases/k8s.nginx.org_transportservers.yaml
kubectl apply -f config/crd/bases/k8s.nginx.org_policies.yaml
kubectl apply -f config/crd/bases/k8s.nginx.org_globalconfigurations.yaml
```

Deploy NGINX controller

`kubectl apply -f deployments/deployment/nginx-ingress.yaml`

Check if it's deployed

`kubectl get pods --namespace=nginx-ingress`

Access NGINX Ingress Controller

Create a load balance resource

`kubectl apply -f deployments/service/loadbalancer.yaml`

Find the ip and test on your browser

`kubectl get svc nginx-ingress --namespace=nginx-ingress`

```bash
NAMESPACE       NAME            TYPE           CLUSTER-IP       EXTERNAL-IP     PORT(S)                      AGE
cka-lab         nginx           LoadBalancer   10.107.153.158   192.168.1.129   80:30677/TCP                 163m
default         kubernetes      ClusterIP      10.96.0.1        <none>          443/TCP                      11d
kube-system     cilium-envoy    ClusterIP      None             <none>          9964/TCP                     3h30m
kube-system     hubble-peer     ClusterIP      10.102.79.245    <none>          443/TCP                      3h30m
kube-system     kube-dns        ClusterIP      10.96.0.10       <none>          53/UDP,53/TCP,9153/TCP       11d
nginx-ingress   nginx-ingress   LoadBalancer   10.103.82.226    192.168.1.130   80:32647/TCP,443:30195/TCP   6s
```