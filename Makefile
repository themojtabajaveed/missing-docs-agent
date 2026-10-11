# M0 + M1 test interface. Every target runs real checks and exits non-zero on failure.
# Evidence is written to artifacts/milestones/M0/. No network access or secrets are required to RUN the checks
# (`make setup` needs PyPI to download the locked packages).
SHELL       := /bin/bash
.SHELLFLAGS := -eo pipefail -c
PYTHON ?= python3.12
VENV   ?= .venv
PY     := $(VENV)/bin/python
EVIDENCE := artifacts/milestones/M0
SETUP_LOG := $(EVIDENCE)/setup_transcript.txt

.PHONY: setup test-baseline audit-m0 negative-check-m0 verify-m0 eval-regression-offline eval-metrics-test eval-live evidence-m1 floor-check-m1 guards-m1 negative-check-m1 verify-m1

# Create the virtualenv and install the hashed lockfile (refuses unhashed or mismatched packages).
# The full transcript, including `pip check` and the resulting package list, is saved as evidence. Re-running rewrites it.
setup:
	mkdir -p $(EVIDENCE)
	( set -x; $(PYTHON) --version; $(PYTHON) -m venv $(VENV); $(VENV)/bin/pip install --require-hashes -r requirements-dev.lock; \
	  $(PY) --version; $(VENV)/bin/pip check; $(VENV)/bin/pip list --format=freeze ) 2>&1 | tee $(SETUP_LOG)

# Run the existing offline suite and offline evals in a throwaway copy, keys scrubbed, network namespace isolated when possible.
# Fails if ANY step (report generation, pytest, either eval, engine CLI) exits non-zero.
test-baseline:
	$(PY) scripts/m0_audit.py baseline

# Read-only audit: eval manifest (hash/MIME/loader modality), recomputed denominators, rule vocabulary, report provenance.
audit-m0:
	$(PY) scripts/m0_audit.py audit

# Corrupt a throwaway copy and require the verifier to catch each planted error.
negative-check-m0:
	$(PY) scripts/m0_audit.py negative-check

# Fresh baseline + audit + negative check, then check the M0 deliverables and that docs/STATUS.md cites real paths and test IDs.
verify-m0: test-baseline audit-m0 negative-check-m0
	$(PY) scripts/m0_audit.py verify

# ------------------------------------------------------------------------------------------------ M1: honest evaluation and failure accounting
# Everything below except eval-live is offline: no network, no keys. Evidence goes to artifacts/milestones/M1/ and evals/m1/.
M1_EVIDENCE := artifacts/milestones/M1
EVALKIT := PYTHONPATH=src $(PY) -m evalkit

# Manifests valid and frozen; the regex baseline on the frozen 53 documents equals its committed snapshot; oracle self-test reaches 100%.
eval-regression-offline:
	$(PY) scripts/m1_audit.py regression-offline

# Hand-calculated confusion matrices, injected faults (timeout, malformed JSON, unsupported formats), reconciliation, bytes-to-adapter, guards.
eval-metrics-test:
	mkdir -p $(M1_EVIDENCE)
	$(PY) -m pytest tests/test_evalkit_metrics.py tests/test_evalkit_manifest.py tests/test_provider_capabilities.py -q -p no:cacheprovider --junitxml=$(M1_EVIDENCE)/eval_metrics_junit.xml 2>&1 | tee $(M1_EVIDENCE)/eval_metrics_test.log

# LIVE provider run. Refuses unless: PROVIDER is name:model with a pinned model from evals/m1/approved_providers.json, DATASET is a manifest,
# and CONFIRM_SYNTHETIC=1 states that every document is synthetic. Held-out manifests also need FINAL=1 (scored once; recorded in the ledger).
eval-live:
	@test "$(CONFIRM_SYNTHETIC)" = "1" || { echo "REFUSED: set CONFIRM_SYNTHETIC=1 to confirm every document in DATASET is synthetic" >&2; exit 2; }
	@test -n "$(PROVIDER)" || { echo "REFUSED: PROVIDER=<name:model> is required; there is no default provider" >&2; exit 2; }
	@test -n "$(DATASET)" || { echo "REFUSED: DATASET=<path to a frozen manifest> is required" >&2; exit 2; }
	$(EVALKIT) run --dataset "$(DATASET)" --provider "$(PROVIDER)" --confirm-synthetic $(if $(FINAL),--final) $(if $(REPEAT_REASON),--repeat-reason "$(REPEAT_REASON)") $(if $(PRICES),--prices "$(PRICES)")

# Deliberate regeneration of the committed evidence runs (regex baseline + oracle on all three sets), the regression snapshot and the legacy-eval hash list.
evidence-m1:
	$(PY) scripts/m1_audit.py produce

floor-check-m1:
	$(PY) scripts/m1_audit.py floor-check

guards-m1:
	$(PY) scripts/m1_audit.py guards

negative-check-m1:
	$(PY) scripts/m1_audit.py negative-check

verify-m1: eval-metrics-test eval-regression-offline floor-check-m1 guards-m1 negative-check-m1
	$(PY) scripts/m1_audit.py verify
