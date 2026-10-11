# M0 test interface. Every target runs real checks and exits non-zero on failure.
# Evidence is written to artifacts/milestones/M0/. No network access or secrets are required to RUN the checks
# (`make setup` needs PyPI to download the locked packages).
SHELL       := /bin/bash
.SHELLFLAGS := -eo pipefail -c
PYTHON ?= python3.12
VENV   ?= .venv
PY     := $(VENV)/bin/python
EVIDENCE := artifacts/milestones/M0
SETUP_LOG := $(EVIDENCE)/setup_transcript.txt

.PHONY: setup test-baseline audit-m0 negative-check-m0 verify-m0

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
