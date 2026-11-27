# The "Sample data" label on the demo screens: screenshots

Branch `demo-sample-labels`. Not deployed. Every screen shows sample data only.

These are real renders of the public app, served on loopback over the committed sample snapshot (`src/public/demo_snapshot`) and driven in Chromium. Each was captured at 1280 px (desktop) and 390 px (phone). Every request to another host was refused. On each capture the label was visible and the page did not scroll sideways, and the browser console logged no error.

| File | Screen |
|---|---|
| `shots/demo-queue-*.png` | The review queue, with the label under its heading |
| `shots/demo-review-*.png` | Evidence review (DD-06, wrong quarter), with the label above the sample-case note |
| `shots/demo-checklist-*.png` | The chase draft's checklist source card alone (DD-01, after "Make a draft from the checklist"), with its own short label |

The label also appears on the clients, chase drafts, history and chase draft screens. `tests/test_sample_labels_browser.py` checks every one of them at both widths.

On the phone, the queue and evidence review pictures are full-page captures. In them the demo's fixed bottom tab bar is drawn once, part-way down the page. A visitor's phone shows it pinned to the bottom of the screen instead.
