# Homelab Operations Stack

I built this Docker Compose stack to monitor my Rocky Linux homelab. When a service slows down, I want to see whether the host is running short on resources, a container is consuming more than usual, or the service has stopped responding.

See the [architecture](docs/architecture.md), [Flask dashboard](dashboard/app.py) and [Kubernetes lab](kubernetes/nginx).

## How monitoring works

Prometheus collects metrics every 15 seconds from three targets defined in [prometheus.yml](prometheus/prometheus.yml). Grafana queries Prometheus so I can compare host and container activity over the same time period. Uptime Kuma checks service availability independently.

| Service | Host port | What I use it for |
| --- | ---: | --- |
| Node Exporter | 9100 | Track host CPU, memory, disk and network activity |
| cAdvisor | 8080 | Compare resource usage across containers |
| Prometheus | 9090 | Store metrics, run PromQL queries and check scrape targets |
| Grafana | 3000 | Visualize trends and investigate spikes |
| Uptime Kuma | 3001 | Check whether configured endpoints respond |
| Flask dashboard | 5000 | View host utilization and service checks together |

## Run the stack

Use a Linux host with Git, Docker Engine and the Docker Compose plugin. Review [compose.yaml](compose.yaml) before starting. The stack publishes ports on the host and runs cAdvisor in privileged mode with access to host filesystems. Restrict access to a trusted lab network.

```bash
git clone https://github.com/Sheen357/homelab-operations-stack.git
cd homelab-operations-stack
cp -n .env.example .env
chmod 600 .env
```

Set `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` in the local `.env` file before the first start. Keep credentials out of version control.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

## Verify the deployment

1. Open [Prometheus targets](http://localhost:9090/targets) on the Docker host. For a remote lab, replace `localhost` in the browser links with the host's private address.
2. Run `up` in Prometheus. Expect a value of `1` for each job — `prometheus`, `rocky-linux` and `docker-containers`.
3. In [Grafana](http://localhost:3000), add Prometheus as a data source using `http://prometheus:9090`. Grafana reaches Prometheus by its Compose service name on the monitoring network.
4. In [Uptime Kuma](http://localhost:3001), finish account setup and add an HTTP monitor for `http://grafana:3000/api/health`.
5. Open the [operations dashboard](http://localhost:5000). Refresh to collect a new snapshot. Missing metrics show as **N/A**. The Node Exporter status reflects the last scrape. Service cards report HTTP reachability. Keep this unauthenticated dashboard on a trusted network.

## Build and validation

The [GitLab pipeline](.gitlab-ci.yml) checks Python syntax, installs dependencies and validates the Nginx manifests with kubeconform. A Docker-in-Docker runner with TLS and registry access builds the Flask image and pushes it with the commit SHA as its tag. GitHub hosts the source copy. GitHub pushes do not trigger this GitLab pipeline.

## Kubernetes lab

I use a separate Nginx deployment to practice replica management and service discovery. In a disposable Minikube cluster, confirm the current context before applying the manifests. The NodePort service exposes Nginx on a cluster-assigned port.

```bash
kubectl config current-context
kubectl apply -f kubernetes/nginx/
kubectl rollout status deployment/nginx-demo
kubectl get pods -l app=nginx-demo
minikube service nginx-demo --url
```

Remove the demo with `kubectl delete -f kubernetes/nginx/` when finished.

## Investigate a slowdown

If Grafana responds slowly, I first compare the Uptime Kuma check with Prometheus target health. A successful scrape tells me the exporter responded. The HTTP check tells me whether Grafana itself responded.

To check host CPU usage over the last five minutes, I run this query in Grafana Explore or Prometheus.

```promql
100 * (1 - avg(rate(node_cpu_seconds_total{job="rocky-linux", mode="idle"}[5m])))
```

If CPU usage rose during the incident, I compare it with the busiest containers over the same interval. The values below are CPU cores used on average.

```promql
topk(5, sum by (name) (rate(container_cpu_usage_seconds_total{job="docker-containers", name!=""}[5m])))
```

For startup failures or missing metrics, I check the service logs.

```bash
docker compose logs --tail=100 prometheus node-exporter cadvisor
docker compose logs --tail=100 grafana uptime-kuma
```

## Storage and recovery

Prometheus, Grafana and Uptime Kuma each use a named Docker volume. I set a 15-day retention window in Compose and a 1 GB retention target in the Prometheus configuration to limit metric storage on the lab host.

Use `docker compose down` to remove the containers while keeping the named volumes. Avoid `docker compose down -v` unless you intend to delete the stored data. Back up the volumes separately from the Git repository to preserve dashboards, monitor settings and metric history.
