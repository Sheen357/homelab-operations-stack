from flask import Flask, render_template
import os
import math
import requests

app = Flask(__name__)

PROMETHEUS_URL = "http://prometheus:9090"


def query_prometheus(query):
    try:
        response = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query},
            timeout=3
        )
        response.raise_for_status()

        data = response.json()

        if data["status"] != "success":
            return None

        results = data["data"]["result"]

        if not results:
            return None

        value = float(results[0]["value"][1])
        return value if math.isfinite(value) else None

    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


def check_service(url):
    try:
        response = requests.get(url, timeout=2)
        return "Up" if response.status_code < 400 else "Down"
    except requests.RequestException:
        return "Down"

@app.route("/")
def dashboard():

    cpu_query = """
    100 - (
        avg by(instance) (
            rate(node_cpu_seconds_total{mode="idle"}[5m])
        ) * 100
    )
    """

    memory_query = """
    (
        1 -
        (
            node_memory_MemAvailable_bytes
            /
            node_memory_MemTotal_bytes
        )
    ) * 100
    """

    disk_query = """
    (
        1 -
        (
            node_filesystem_avail_bytes{mountpoint="/",fstype!~"tmpfs|overlay"}
            /
            node_filesystem_size_bytes{mountpoint="/",fstype!~"tmpfs|overlay"}
        )
    ) * 100
    """

    cpu = query_prometheus(cpu_query)
    memory = query_prometheus(memory_query)
    disk = query_prometheus(disk_query)

    target = query_prometheus('up{job="rocky-linux"}')
    server = {
        "name": os.getenv("SERVER_NAME", "Rocky Linux"),
        "status": "Unknown" if target is None else ("Up" if target else "Down"),
        "cpu": cpu,
        "memory": memory,
        "disk": disk,
    }

    services = []
    for name, host, port in [
        ("Grafana", "grafana", 3000),
        ("Uptime Kuma", "uptime-kuma", 3001),
        ("Prometheus", "prometheus", 9090),
        ("cAdvisor", "cadvisor", 8080),
    ]:
        services.append({
            "name": name,
            "status": check_service(f"http://{host}:{port}"),
            "port": port,
        })

    return render_template("dashboard.html", server=server, services=services)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
