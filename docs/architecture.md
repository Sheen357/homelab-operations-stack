# Homelab Operations Stack Architecture

## Purpose

This project provides monitoring and service-availability visibility for a Rocky Linux homelab server and its Docker containers.

## Platform

- Windows 11 Pro host
- Hyper-V
- Rocky Linux virtual machine
- Docker Engine with Docker Compose
- Tailscale for secure remote access
- GitHub for version control and documentation

## Monitoring Services

| Service | Purpose | Port |
|---|---|---:|
| Grafana | Dashboards and visualization | 3000 |
| Prometheus | Metrics collection and storage | 9090 |
| Node Exporter | Rocky Linux host metrics | 9100 |
| cAdvisor | Docker container metrics | 8080 |
| Uptime Kuma | Service availability monitoring | 3001 |

## Data Flow

1. Node Exporter collects Linux CPU, memory, disk, filesystem, and network metrics.
2. cAdvisor collects Docker container resource metrics.
3. Prometheus retrieves metrics from Node Exporter and cAdvisor.
4. Grafana queries Prometheus and displays dashboards.
5. Uptime Kuma checks whether selected services are reachable.
6. Tailscale provides remote access without public router port-forwarding.

## Security Boundaries

- No passwords, tokens, private IP addresses, or Tailscale keys are stored in GitHub.
- Configuration examples use environment variables or placeholder values.
- Monitoring services are not intentionally exposed to the public internet.
- Administrative dashboards are accessed through the home network or Tailscale.
- Persistent monitoring data is stored in Docker volumes on the Rocky Linux VM.

## Dashboard and delivery

The Flask dashboard shares the monitoring bridge network. Each page request queries Prometheus for host metrics and checks four HTTP endpoints. The browser opens service links on the same hostname using the published ports. The dashboard has no authentication of its own. Limit access to trusted clients.

Compose builds the dashboard from local source. The GitLab pipeline separately publishes an image tagged with the commit SHA. The Nginx Kubernetes lab runs independently of Compose and uses a NodePort Service.
