# The logo ("Completion D"): before and after

Captured from the public site served in-process at `render.yaml`'s settings, in Chromium. **before** is `main` at `26221af`; **after** is branch `docsdue/logo-completion-d`.

| File | What |
|---|---|
| `header-1280.png`, `header-390.png`, `header-320.png` | the site header on `/privacy` |
| `demo-rail-1280.png` | the demo screen's rail: the "DD" text mark before, the symbol after |
| `favicon-16.png`, `favicon-32.png`, `favicon-64.png` | the favicon at its real size. Before: `/favicon.svg` (the "DD" tile) at all three. After: `/static/brand/favicon-16.png`, `favicon-32.png` and `/favicon.svg` (64). |
| `favicons-zoomed.png` | the three favicons enlarged with nearest-neighbour (8×, 4×, 2×) to show their pixels |
| `fidelity/svg-1024.png`, `reference-1024.png`, `diff-1024.png` | the SVG rendered on the 1024 × 1024 master canvas, an independent raster of the measured numbers, and their difference (white: more than 40/255). See `docs/brand/LOGO.md`. |

## The landing page's hero picture (follow-up to #50)
The landing page's product pictures are real screenshots of the demo, taken before #50, so the hero picture still showed the "DD" text mark in the demo's rail. They were recaptured with `make product-shots` (`scripts/capture_product_shots.py`, unchanged). **before** is `main` at `050e097`; **after** is branch `docsdue/landing-shots-symbol`. Captured from the public site served in-process, in Chromium.

| File | What |
|---|---|
| `landing/hero-1280.png` | the landing page's hero picture at 1280 px: "DD" in the rail before, the symbol after |
| `landing/hero-rail-zoomed.png` | its top-left corner (the rail's mark), enlarged 2× |
| `landing/hero-390.png` | the hero picture on a phone (390 px), where the phone picture is shown. Phones hide the rail's mark, so neither has one; the recapture also brings in the 24 px tick boxes from #47. |

Only `queue.webp` and `queue-phone.webp` changed; the evidence, checklist and chain pictures came out byte-identical, as they show no rail.
