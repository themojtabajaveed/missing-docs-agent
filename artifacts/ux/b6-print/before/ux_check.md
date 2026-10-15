# Accessibility check: axe and keyboard walk

axe-core 4.10.3, rules tagged wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, best-practice. Keyboard walk: Tab from the top of the page until focus comes back round.

| State | Width | axe violations (serious or critical) | Tab stops | No visible focus | Hidden when focused (2.4.11) |
|---|---|---|---|---|---|
| landing | 1440 | 1 (0) | 10 | 0 | 0 |
| demo-queue | 1440 | 1 (0) | 22 | 0 | 0 |
| demo-clients | 1440 | 1 (0) | 30 | 0 | 0 |
| demo-review | 1440 | 1 (0) | 9 | 0 | 0 |
| demo-draft | 1440 | 1 (0) | 8 | 0 | 0 |
| pilot | 1440 | 1 (0) | 14 | 0 | 0 |
| privacy | 1440 | 1 (0) | 7 | 0 | 0 |
| error-404 | 1440 | 1 (0) | 8 | 0 | 0 |
| landing | 1024 | 1 (0) | 10 | 0 | 0 |
| demo-queue | 1024 | 1 (0) | 22 | 0 | 0 |
| demo-clients | 1024 | 1 (0) | 30 | 0 | 0 |
| demo-review | 1024 | 1 (0) | 9 | 0 | 0 |
| demo-draft | 1024 | 1 (0) | 8 | 0 | 0 |
| pilot | 1024 | 1 (0) | 14 | 0 | 0 |
| privacy | 1024 | 1 (0) | 7 | 0 | 0 |
| error-404 | 1024 | 1 (0) | 8 | 0 | 0 |
| landing | 390 | 1 (0) | 10 | 0 | 0 |
| demo-queue | 390 | 1 (0) | 22 | 0 | 0 |
| demo-clients | 390 | 1 (0) | 30 | 0 | 0 |
| demo-review | 390 | 1 (0) | 9 | 0 | 0 |
| demo-draft | 390 | 1 (0) | 8 | 0 | 0 |
| pilot | 390 | 1 (0) | 14 | 0 | 0 |
| privacy | 390 | 1 (0) | 7 | 0 | 0 |
| error-404 | 390 | 1 (0) | 8 | 0 | 0 |
- landing at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-queue at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-clients at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-review at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-draft at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- pilot at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- privacy at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- error-404 at 1440: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- landing at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-queue at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-clients at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-review at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-draft at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- pilot at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- privacy at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- error-404 at 1024: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- landing at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-queue at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-clients at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-review at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- demo-draft at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- pilot at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- privacy at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)
- error-404 at 390: axe `region` (moderate): All page content should be contained by landmarks (1 nodes)

Tab order on demo-queue at 1440 px (first 25 stops):

1. button[button] "All · 20"
2. button[button] "Needs review · 19"
3. button[button] "Complete · 1"
4. select "Owner"
5. input[search] "Search clients or jobs"
6. button[button] "Not delivered 2"
7. button[button] "Needs decision 10"
8. button[button] "Ready to send 3"
9. button[button] "Waiting on client 2"
10. input[checkbox] "Select Harrowgate Joinery"
11. button[button] "Harrowgate Joinery Not delivered VAT Q2 2026 · due 7 Aug 202"
12. button[button] "Review evidence"
13. a "Open client file"
14. button[button] "Chase draft"
15. button[button] "All shortcuts"
16. a "Skip to content"
17. a "About DocsDue"
18. a "▤ Queue"
19. a "♣ Clients"
20. a "✉ Drafts"
21. a "◷ History"
22. button[button] "Keyboard shortcuts"
