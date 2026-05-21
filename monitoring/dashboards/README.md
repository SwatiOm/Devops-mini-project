# Grafana Dashboards

Export your Grafana dashboards as JSON and commit them here for version control.

**To export:**
1. Grafana → Dashboard → Settings (gear icon) → JSON Model
2. Copy JSON → save as `<dashboard-name>.json` in this folder
3. Commit to git

**To import on another cluster:**
1. Grafana → Dashboards → New → Import
2. Upload the JSON file (or paste contents)

## Suggested dashboards to build

1. **quote-app-overview.json** — Request rate, latency p95, error rate, pod count
2. **kubernetes-cluster.json** — Comes built-in with kube-prometheus-stack
3. **node-resources.json** — CPU/memory per node (from node-exporter)
