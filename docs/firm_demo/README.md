# The firm demonstration

A local demonstration to run in front of a UK firm: one command reads a folder of **made-up** client documents and shows what is present,
what is missing and what needs a human look. Before any result, it prints what has been measured about the reader, with every denominator,
and what the demonstration does not show. Nothing is hosted and nothing is sent. It reads only the made-up pack.

## Running it

From the repository root, after `make setup`:

```
make firm-demo
```

That **replays the one recorded reading** of the pack (see below). It needs no network, no key and no money, and it writes the same screen
every time. The screen is also saved as `outputs/firm_demo/screen.txt`, and the same content as `outputs/firm_demo/report.html`. Open the
report in a browser: it loads nothing from the internet and runs no script.

```
make firm-demo LIVE=1
```

That reads the pack again with Gemini, now. It needs `GEMINI_API_KEY` in the shell, sends only the made-up pack (it refuses any other file,
byte for byte), writes to `outputs/firm_demo_live/` and never touches the recording. A live reading can differ from the recorded one, and a
provider can fail or rate-limit in the middle of a meeting: the replay is the demonstration, live is for anyone who asks to see it happen.
Live exits with code 1 if any document's issuer was given as its counterparty, so the operator sees it at once.

## What appears on screen, in order

1. A banner, then the mode: **REPLAY** of the one recorded reading (with its date and commit) or **LIVE**, and the reader: prompt v4.3 on
   gemini-3.5-flash-lite, marked as a draft prompt that has not passed the product's own approval gate.
2. **What has been measured**, read at run time from the committed evaluation reports and one committed record (nothing is typed in):
   the four-field figure with its denominator and range, and directly under it **the like-for-like baseline** on these same 126 files: on
   label set `7ab7831761d04d98`, prompt v3 scores 68/116 and v4.3 scores 106/116. In that label set the owner approved the 42 rewritten
   sales invoices and their new labels. 40 of v3's 48 counterparty misses are the rewritten
   sales invoices, where v3 named the client as the counterparty: v3 has no issuer field, so it cannot follow the new convention. The
   target moved; v3 did not regress. That v3 run had six transient HTTP 503s, each answered by the harness's one built-in retry, and zero
   failed documents; the owner approved it as a measurement on 10 Dec 2026. Its run files are on another branch,
   `claude/compassionate-bohr-l8ziz5` at commit `13c7ca23`: the demo reads it from
   `evals/m4/recorded/v3_on_rewritten_dev_v1.json`, its own row, and refuses to show it if that record does not name the v4.3 run's files and
   labels. It is not the rate-limited attempt `…20261210T034929Z`, which stays VOID. Then the silent errors with their denominator, the
   provider errors, the share sent to a person, the weakest category, the issuer figure, that pictures and scans are never checkable, and
   the two October figures of v3 with the label set each was scored on, marked as not compared with the like-for-like pair.
3. **What this demo does not show**: real documents or firms, automatic acceptance, sending, other layouts, accuracy on the pack itself.
4. The client and period, then **Present** (documents that match a checklist item and wait for a person), **Missing** (checklist items
   nothing could fill) and **Needs a human look** (every other document, with the reason, and every checklist item that is unclear).
5. **Who issued it, who it is billed to**: each reading, whether each name was checked against the document's own text, and the direction
   the product's own rule gives.
6. **On this pack**: what was read against what each made-up document actually says (`artifacts/firm_demo/pack/answer_key.json`), with
   the evaluation's own comparison code. It says on which documents, if any, the issuer was given as the counterparty, and lists every
   field read wrong. The same errors are printed on each document's card in the report.

## The pack

Twelve made-up documents for Harbour Lane Bakery Ltd (made up), VAT quarter 1 January to 31 March 2026, built by
`scripts/build_firm_demo_pack.py` (`make firm-demo-pack`, the same bytes every time). None is a test-set file. Invoices and receipts follow
the measured test documents' layout, so the measured figures describe documents like these and nothing else.

| File | Why it is in the pack |
|---|---|
| `sales-invoice-HLB-0107.pdf` | A sales invoice as a text PDF |
| `sales-invoice-HLB-0119-photo.jpg` | A sales invoice as a **photo**: the case prompt v4.2 got wrong (issuer given as the counterparty) |
| `purchase-invoice-millstone-flour.pdf` | A purchase invoice as a text PDF |
| `purchase-invoice-corbett-packaging-scan.pdf` | A purchase invoice scanned to PDF, no text layer |
| `receipt-kestrel-fuel-photo.png` | A receipt as a photo |
| `purchase-invoice-fenlow-dairy-ocr.pdf` | An OCR-damaged text layer: the weakest measured category |
| `bank-statement-jan-feb-2026.pdf` | January and February only, so March is missing. Bank statements are not in the measured test set |
| `purchase-invoice-ovenwise-nov-2025.pdf` | Dated before the quarter |
| `purchase-invoice-roadline-vans.pdf` | Billed to a different business |
| `purchase-invoice-hollins-eggs.pdf` | A date, 04/02/26, that reads two ways |
| `supplier-order-form.docx` | A Word file: refused by the intake checks, never read |
| `cinema-tickets-photo.png` | Not a business document |

## The recording: one, and no re-records

`scripts/record_firm_demo.py` read the pack once, after the pack and this code were committed, with the measured runs' request, retry policy
and 7-second spacing. It writes an attempt line before its first call and refuses to start if one exists, so there is no second attempt to
pick from. Whatever that one reading says, errors included, is what the demonstration shows. There is deliberately no check, in the
demonstration or in the product, that catches an issuer given as the counterparty: a demo-only check would make the demo better than the
product, and a product check is a behaviour change that needs its own measurement.

The recording is `artifacts/firm_demo/recording/recording.json`: every raw reply as received, every call's outcome, timing and token counts,
the commit, the prompt's sha256 and the pack's sha256 values. The key is never recorded. The demonstration refuses to run if this code's
prompt is not the measured prompt, or if the pack is not the recorded pack.

**The recording, as made** (10 December 2026, 08:05 to 08:06 UTC, at commit `8ff26e8`, official endpoint, model seen
`gemini-3.5-flash-lite`): 11 provider calls, one per readable file (the Word file was refused by intake and never sent), **0 provider errors**,
every call answered at its first attempt (HTTP 200), no retry. It was made five minutes after the free tier's daily reset (midnight Pacific),
because a spent daily quota was the likely, unverified cause of the void baseline attempt's rate limits earlier that day.

**What it read, against what each document says** (the pack tally, as the demonstration prints it): all four fields right on **8 of 10**
documents of the measured kinds; issuer right on **8 of 9**. The issuer was given as the counterparty on **none** of the 2 sales invoices, the
photo included. The errors: the OCR-damaged invoice's supplier copied as printed (“Fen1ow Dairy (samp1e)”, as other party and as
issuer), and the cinema tickets' business not read. The bank statement is not scored: no statement is in the measured test set. Twelve
documents prove nothing about accuracy; the measured figures are the evidence.

**Time.** The recorded live reading took 84 s for 11 calls (7 s spacing; each call took 1.0 to 2.3 s). A replay took 11 s on the session's
machine.

**Cost.** Replay: nothing, it sends nothing. The recording used 12,045 input and 3,990 output tokens over 11 calls. The Gemini account tier is
undetermined from this session (the key is injected by the session's proxy), so no price is stated: on the free tier nothing is billed, and no
paid-tier rate has been checked for this document. A live run reads the same 11 files, so expect about the same tokens and time.

## Tests

`make test-firm-demo` (`tests/test_firm_demo.py`): the pack rebuilds byte for byte; every measured number on screen equals the committed
reports; no line claims v4.3 is better; the refusals (another prompt, another pack, a stray file, a second recording attempt, a rehearsal
aimed at the recording folder); the recording is one attempt on the official endpoint; the replay is the same every time and prints the
limits before any result; an issuer given as the counterparty, and a provider error, are named on screen.
