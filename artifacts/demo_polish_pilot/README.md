# Demo polish for the pilot: screenshots

Branch `demo-polish-pilot`. Not deployed. Every screen shows sample data only.

These are real renders of the public app, served on loopback over the committed sample snapshot (`src/public/demo_snapshot`) and driven in Chromium. Each screen was captured at 1280 px (desktop) and 390 px (phone). Every request to another host was refused. No screen scrolled sideways, and the browser console logged no error.

| File | Screen |
|---|---|
| `shots/pilot-how-*.png` | The new page, `/how-the-pilot-works`: the pilot's steps, its price and the three-step walkthrough |
| `shots/demo-queue-*.png` | The review queue, with the "Sample data" label |
| `shots/demo-clients-*.png` | Clients |
| `shots/demo-review-*.png` | Evidence review (DD-06, wrong quarter) |
| `shots/demo-draft-none-*.png` | Chase draft before a draft is made (DD-01) |
| `shots/demo-draft-*.png` | Chase draft after "Make a draft from the checklist" |
| `shots/demo-checklist-*.png` | The checklist source card alone, with its own "Sample data" label |
| `shots/demo-chain-*.png`, `shots/demo-chain-card-*.png` | After approval: the proof chain, which keeps its "(SYNTHETIC)" names |
| `shots/demo-drafts-*.png` | Chase drafts list |
| `shots/demo-history-*.png` | History |

The phone screens are full-page captures. On them the demo's fixed bottom tab bar is drawn once, part-way down the page. A visitor's phone shows it pinned to the bottom of the screen instead.

The landing page's pictures (`src/public/static/shots/`) were not regenerated. They still show the screens without the new label.
