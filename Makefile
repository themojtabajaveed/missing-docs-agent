# M0 test interface. Every target runs real checks and exits non-zero on failure.
# Evidence is written to artifacts/milestones/M0/. No network access or secrets are required.
PYTHON ?= python3.12
VENV   ?= .venv
PY     := $(VENV)/bin/python

.PHONY: setup test-baseline audit-m0 verify-m0

# Create the virtualenv and install the hashed lockfile (refuses unhashed or mismatched packages).
setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --quiet --require-hashes -r requirements-dev.lock

# Run the existing offline suite and offline evals in a throwaway copy, keys scrubbed, network namespace isolated when possible.
test-baseline:
	$(PY) scripts/m0_audit.py baseline

# Read-only audit: eval manifest (hash/MIME/loader modality), recomputed denominators, rule vocabulary, report provenance.
audit-m0:
	$(PY) scripts/m0_audit.py audit

# Fresh baseline + fresh audit, then check the M0 deliverables and that STATUS.md cites real paths and test IDs.
verify-m0: test-baseline audit-m0
	$(PY) scripts/m0_audit.py verify
