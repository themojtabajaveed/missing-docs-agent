# P2.5: draft from facts, each line beside its checklist item (R7, M3)

Commit under test: `3aabd4a`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS**. 50/50 planted defects caught (three new: no labels; a changed line credited to an item; the labels written into the text). |
| `make verify-m9` | **PASS**. 28/28 planted defects caught. |
| Browser test (`names_the_checklist_item`, at 390 and 1280 px) | **Text unchanged.** The message's text on screen equals the draft's `body` to the character, and the labels are not part of `innerText`. **Labels.** Each requested line names its item by the checklist's own label, in the draft's item order: in the margin at 1280 px, under the line on a phone. **Changed lines.** With a line changed (by route interception), that line says it matches no checklist item. axe is clean; no sideways scroll. |
| Before/after text length | 552 characters before and after at all three widths (`*/message/`): the labels add height, not text. |
| axe and keyboard walk (`after/ux_check.md`) | Draft at 1440, 1024 and 390 px: 0 violations, 0 focus problems. |
| Pictures | `before/` and `after/`: the chase draft at 1440, 1024 and 390 px, plus the message card alone (`message/`). |

**How it works, and its limit.**
- **The match.** `src/drafts/compose.py` writes each requested line as "- " plus the item's request, with its first letter in capitals. The screen matches each "- " line against the draft's own items by exactly that text and shows the item's checklist label. No new data and no API change.
- **The limit.** Lines that are not requests (the greeting, the period sentence, the fixed closing) are not labelled, and a person's own added sentences are not flagged unless they start with "- ". A true sentence-by-sentence map would need the composer to return spans (UX_10_OF_10 M3, "big").

**Could not be verified here:**
- how screen readers read the labels (generated content is usually read after the line);
- Safari's and Firefox's handling of `content: attr()` in copy and paste.
