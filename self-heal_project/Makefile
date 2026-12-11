# Use `make TF=tofu ...` if you prefer OpenTofu (fully open-source Terraform fork).
TF ?= terraform
TF_DIR := terraform

.PHONY: help install lint test check tf-fmt tf-init tf-plan up down demo logs incidents ollama-pull clean

help:            ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n",$$1,$$2}'

install:         ## Install Python dev dependencies
	pip install -r requirements-dev.txt

lint:            ## Lint Python (ruff) + check Terraform formatting
	ruff check .
	$(TF) -chdir=$(TF_DIR) fmt -check -recursive

test:            ## Run unit tests
	pytest -q

check: lint test ## Everything CI runs locally

tf-fmt:          ## Auto-format Terraform
	$(TF) -chdir=$(TF_DIR) fmt -recursive

tf-init:         ## terraform init
	$(TF) -chdir=$(TF_DIR) init

tf-plan:         ## terraform plan
	$(TF) -chdir=$(TF_DIR) plan

up:              ## Build images and start the whole platform
	$(TF) -chdir=$(TF_DIR) apply -auto-approve

down:            ## Destroy everything
	$(TF) -chdir=$(TF_DIR) destroy -auto-approve

demo:            ## Break the app on purpose and watch it self-heal
	./scripts/demo.sh

logs:            ## Follow the AI responder logs
	docker logs -f aiops-ai-responder

incidents:       ## List incidents recorded by the responder
	curl -s localhost:5001/incidents | python3 -m json.tool

ollama-pull:     ## Download the free local LLM used by default
	ollama pull llama3.2:3b

clean:           ## Remove generated reports
	rm -f reports/*.md reports/*.json
