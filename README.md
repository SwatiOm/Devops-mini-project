# DevOps Mini Project — Quote of the Day API

A complete end-to-end DevOps learning project that takes a Python Flask API through a real production-style pipeline.

**Stack:** GitHub → Jenkins → Docker → Trivy → AWS ECR → Helm → Kubernetes → Prometheus → Grafana

---

## 🏗️ Architecture

```
Developer commits → GitHub → Jenkins (webhook trigger)
                              ↓
             ┌────────────────────────────────────┐
             │  Test → Build → Trivy → Push → K8s │
             └────────────────────────────────────┘
                              ↓
                         AWS ECR (registry)
                              ↓
              Kubernetes Cluster (kind / EKS)
              ┌────────────────────────────────┐
              │ quote-app pods                 │
              │ Prometheus → scrapes /metrics  │
              │ Grafana    → visualizes        │
              └────────────────────────────────┘
```

## 📂 Project Structure

```
devops-mini-project/
├── app/
│   ├── main.py              # Flask API (5 endpoints, Prometheus instrumented)
│   ├── requirements.txt     # Python dependencies
│   └── __init__.py
├── tests/
│   └── test_main.py         # pytest test suite (6 tests)
├── helm/
│   └── quote-app/           # Helm chart
│       ├── Chart.yaml
│       ├── values.yaml
│       └── templates/
│           ├── deployment.yaml
│           ├── service.yaml
│           ├── servicemonitor.yaml  # For Prometheus
│           ├── hpa.yaml             # Horizontal Pod Autoscaler
│           ├── _helpers.tpl
│           └── NOTES.txt
├── monitoring/
│   └── dashboards/          # Grafana dashboard JSON exports (add yours here)
├── Dockerfile               # Multi-stage, non-root, healthcheck
├── Jenkinsfile              # 7-stage CI/CD pipeline
├── kind-config.yaml         # Local k8s cluster config
├── Makefile                 # `make help` for available commands
├── .dockerignore
├── .gitignore
├── .trivyignore
└── README.md
```

## 🚀 Quick Start (Local)

### Prerequisites
```bash
# Mac
brew install python@3.11 git docker kind kubectl helm awscli trivy

# Linux (Ubuntu)
# Follow each tool's official install guide
```

### 1. Run app locally
```bash
make install        # Create venv + install deps
make test           # Run pytest (6 tests)
make run            # Start app on http://localhost:5000
```

Try it:
```bash
curl localhost:5000/quote
curl localhost:5000/health
curl localhost:5000/metrics    # Prometheus format
```

### 2. Build & scan Docker image
```bash
make docker-build
make trivy-scan
```

### 3. Spin up local Kubernetes
```bash
make kind-up
make deploy
curl localhost:30080/quote     # Hits app through NodePort
```

### 4. Install monitoring stack
```bash
make monitoring-up
# Prometheus: http://localhost:30090
# Grafana:    http://localhost:30091  (admin / admin)
```

### 5. Tear down
```bash
make undeploy
make monitoring-down
make kind-down
```

## 🔄 Full CI/CD Pipeline

The `Jenkinsfile` runs 7 stages on every push to `main`:

| Stage              | What it does                                   |
|--------------------|------------------------------------------------|
| Checkout           | Pull code from GitHub                          |
| Test               | Run pytest with JUnit reporting                |
| Build Image        | Multi-stage Docker build, tag with build #    |
| Trivy Scan         | Fail on HIGH/CRITICAL CVEs                     |
| Push to ECR        | Authenticate + push tagged + `latest`         |
| Deploy to K8s      | `helm upgrade --install` with new image tag   |
| Smoke Test         | Wait for rollout, hit `/health` endpoint       |

### Jenkins Setup

1. Run Jenkins:
   ```bash
   docker run -d --name jenkins -p 8080:8080 -p 50000:50000 \
     -v jenkins_home:/var/jenkins_home \
     -v /var/run/docker.sock:/var/run/docker.sock \
     jenkins/jenkins:lts-jdk17
   ```

2. Install plugins: Docker Pipeline, Amazon ECR, Kubernetes CLI, Pipeline Stage View

3. Install tools inside Jenkins container (one-time):
   ```bash
   docker exec -u root jenkins bash -c "\
     apt-get update && apt-get install -y docker.io curl unzip && \
     curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin && \
     # ... (kubectl, helm, awscli)
   "
   ```

4. Add Jenkins credentials:
   - `aws-creds` — AWS access key/secret (AmazonWebServicesCredentialsBinding)
   - `aws-account-id` — Secret text (your 12-digit AWS account ID)
   - `kubeconfig` — Secret file (output of `kind get kubeconfig --name devops-mini`)

5. Create a Pipeline job pointing to this repo. Jenkinsfile is auto-detected.

6. Configure GitHub webhook:
   - Repo → Settings → Webhooks → Add `http://<jenkins-url>/github-webhook/`
   - For local Jenkins, use `ngrok http 8080` for a public URL

## ☁️ AWS Setup

```bash
# Create ECR repo
aws ecr create-repository \
  --repository-name quote-app \
  --region us-east-1 \
  --image-scanning-configuration scanOnPush=true

# Set lifecycle policy (keep last 10 images)
aws ecr put-lifecycle-policy \
  --repository-name quote-app \
  --lifecycle-policy-text '{"rules":[{"rulePriority":1,"description":"Keep last 10","selection":{"tagStatus":"any","countType":"imageCountMoreThan","countNumber":10},"action":{"type":"expire"}}]}'
```

## 📊 Monitoring

The app exposes Prometheus metrics at `/metrics`:
- `http_requests_total{method,endpoint,status}` — counter
- `http_request_duration_seconds{endpoint}` — histogram (for p50/p95/p99)

### Useful PromQL queries

```promql
# Request rate per endpoint
sum(rate(http_requests_total[5m])) by (endpoint)

# 95th percentile latency
histogram_quantile(0.95,
  sum(rate(http_request_duration_seconds_bucket[5m])) by (le, endpoint))

# Error rate (5xx)
sum(rate(http_requests_total{status=~"5.."}[5m]))

# Request volume by status
sum(rate(http_requests_total[5m])) by (status)
```

### Generate traffic
```bash
# In one terminal:
while true; do curl -s localhost:30080/quote > /dev/null; sleep 0.5; done
```

Then open Grafana and watch the graphs come alive.

## 🧪 Testing

```bash
make test                    # Run pytest
make trivy-scan              # Security scan
make helm-lint               # Validate Helm chart
make helm-template           # Render Helm templates
```

## 🔒 Security Notes

- ✅ Non-root user in container
- ✅ Multi-stage build (no build tools in runtime image)
- ✅ Trivy scan as a quality gate
- ✅ Pod security context (drop ALL capabilities)
- ✅ Resource limits set
- ✅ `.dockerignore` keeps secrets/tests out of image
- ⚠️ **Never commit:** `kubeconfig`, `.env`, AWS credentials — all in `.gitignore`

## 🛠️ Common Issues

**Pods stuck in `ImagePullBackOff`?**
- If using kind: did you `make kind-load`?
- If using ECR: is the `ecr-secret` created in the namespace? ECR tokens expire every 12hrs.

**Trivy failing on base image CVEs?**
- Update base image: `python:3.11-slim` → newest patch
- Or add specific CVE to `.trivyignore` with justification

**Prometheus not scraping?**
- Check ServiceMonitor: `kubectl -n quote-app get servicemonitor`
- Verify label `release: monitoring` matches your kube-prometheus-stack install
- Check Prometheus targets UI for the discovery status

**Jenkins can't reach Docker?**
- Mount `/var/run/docker.sock` (done in the run command above)
- On Mac, may need `docker-from-docker` setup

## 🚧 Stretch Goals

1. **GitOps with ArgoCD** — replace Jenkins deploy stage with Git commit + ArgoCD sync
2. **Migrate to EKS** — provision via Terraform
3. **Add SonarQube** for code quality gates
4. **Multi-environment** — `values-dev.yaml`, `values-staging.yaml`, `values-prod.yaml`
5. **Canary deploys** — Argo Rollouts or Flagger
6. **Loki + Promtail** — log aggregation alongside metrics
7. **AlertManager + Slack** — alerts on error rate spikes
8. **Terraform** — provision ECR, IAM, EKS as code

## 📜 License

MIT — use freely for learning and adaptation.
