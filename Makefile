# DevOps Mini Project - Makefile
# Quick commands for local development and testing

.PHONY: help install test run docker-build docker-run trivy-scan clean kind-up kind-down deploy

IMAGE_NAME := quote-app
IMAGE_TAG  := dev
APP_PORT   := 5000

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Create venv and install Python deps
	python3 -m venv venv
	. venv/bin/activate && pip install -r app/requirements.txt pytest

test: ## Run pytest
	. venv/bin/activate && pytest tests/ -v

run: ## Run app locally (dev server)
	. venv/bin/activate && python app/main.py

docker-build: ## Build Docker image
	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) .

docker-run: docker-build ## Run app in Docker
	docker run --rm -p $(APP_PORT):$(APP_PORT) $(IMAGE_NAME):$(IMAGE_TAG)

trivy-scan: docker-build ## Scan image for HIGH/CRITICAL CVEs
	trivy image --severity HIGH,CRITICAL --ignore-unfixed $(IMAGE_NAME):$(IMAGE_TAG)

kind-up: ## Create local kind cluster
	kind create cluster --name devops-mini --config kind-config.yaml

kind-down: ## Delete local kind cluster
	kind delete cluster --name devops-mini

kind-load: docker-build ## Load image into kind cluster
	kind load docker-image $(IMAGE_NAME):$(IMAGE_TAG) --name devops-mini

helm-lint: ## Lint the helm chart
	helm lint helm/quote-app

helm-template: ## Render helm templates to stdout
	helm template helm/quote-app

deploy: helm-lint kind-load ## Deploy to local kind cluster
	helm upgrade --install quote-app ./helm/quote-app \
		--namespace quote-app --create-namespace \
		--set image.repository=$(IMAGE_NAME) \
		--set image.tag=$(IMAGE_TAG) \
		--set imagePullSecrets=null \
		--wait

undeploy: ## Remove from cluster
	helm uninstall quote-app -n quote-app || true
	kubectl delete namespace quote-app || true

monitoring-up: ## Install Prometheus + Grafana stack
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
	helm repo update
	helm install monitoring prometheus-community/kube-prometheus-stack \
		--namespace monitoring --create-namespace \
		--set prometheus.service.type=NodePort \
		--set prometheus.service.nodePort=30090 \
		--set grafana.service.type=NodePort \
		--set grafana.service.nodePort=30091 \
		--set grafana.adminPassword=admin

monitoring-down: ## Remove monitoring stack
	helm uninstall monitoring -n monitoring || true

clean: ## Clean local artifacts
	rm -rf venv/ __pycache__/ .pytest_cache/ test-results.xml trivy-report.txt
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
