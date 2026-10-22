# Firm sample run: the worked example

Branch `firm-sample-run`. Everything here is made up: a fictional bakery, fictional suppliers and a fictional bank. No real bank identifier appears, and nothing was sent anywhere.

| Path | What it is |
|---|---|
| `input/` | Six made-up documents, written by `scripts/build_firm_sample_demo.py` (the same bytes every time) |
| `checklist.yaml` | The checklist definition: the built-in VAT quarter template, the made-up client, 1 January to 31 March 2026, and the answers to the template's questions |
| `report.html` | The report the tool wrote from those two (`make firm-sample-demo`). Open it in a browser; it loads nothing from the internet |
| `shots/report-1280.png`, `shots/report-390.png` | The report rendered in Chromium at desktop and phone width |

What the six documents show:

| File | Outcome in the report |
|---|---|
| `statement-jan-feb-2026.pdf` | Matches the bank statements item, waiting for a person. It covers January and February only, so March is missing |
| `statement-jan-mar-2025.pdf` | Wrong period: the same quarter a year earlier |
| `invoice-flour-feb-2026.pdf` | Matches the purchase invoices item, waiting for a person |
| `invoice-oven-service-nov-2025.pdf` | Wrong period: dated before the quarter |
| `invoice-van-hire-mar-2026.pdf` | Needs a person: billed to a different business |
| `supplier-price-list.docx` | Unsupported, not read: the intake checks refuse Word files |

The chase DRAFT asks for the sales invoices and the March bank statement. It was never sent; the kit has no way to send it.

Checked when this was made:
- The rendered report did not scroll sideways at either width, made no network request and logged no console error.
- Printed to A4 from Chromium, the report's five pages each carried the banner.
