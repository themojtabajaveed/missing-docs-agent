"""A private sample run for one firm (not part of the public site): a folder of FICTIONAL or ANONYMISED example documents and a checklist
definition in, one self-contained HTML report out. Run it with `PYTHONPATH=src python -m sample_run` (see README, "Running a sample for a firm").

Every file goes through the same intake checks and sandboxed text reading as the product (intake.sandbox), and every value the label reader
proposes is checked against the document's own words by the product's verifier (extraction.schema, extraction.verify) before the unchanged
checklist engine (requirements.engine) and chase composer (drafts.compose) see it. Nothing here opens a network connection or sends email."""
