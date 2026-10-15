# Accessibility check: axe and keyboard walk

axe-core 4.10.3, rules tagged wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, best-practice. Keyboard walk: Tab from the top of the page until focus comes back round.

| State | Width | axe violations (serious or critical) | Tab stops | No visible focus | Hidden when focused (2.4.11) |
|---|---|---|---|---|---|
| landing | 1440 | 0 (0) | 15 | 0 | 0 |
| demo-queue | 1440 | 0 (0) | 59 | 0 | 0 |
| demo-clients | 1440 | 0 (0) | 29 | 0 | 0 |
| demo-review | 1440 | 0 (0) | 8 | 0 | 0 |
| demo-draft | 1440 | 0 (0) | 7 | 0 | 0 |
| pilot | 1440 | 0 (0) | 18 | 0 | 0 |
| privacy | 1440 | 0 (0) | 10 | 0 | 0 |
| error-404 | 1440 | 0 (0) | 11 | 0 | 0 |
| landing | 1024 | 0 (0) | 15 | 0 | 0 |
| demo-queue | 1024 | 0 (0) | 59 | 0 | 0 |
| demo-clients | 1024 | 0 (0) | 29 | 0 | 0 |
| demo-review | 1024 | 0 (0) | 8 | 0 | 0 |
| demo-draft | 1024 | 0 (0) | 7 | 0 | 0 |
| pilot | 1024 | 0 (0) | 18 | 0 | 0 |
| privacy | 1024 | 0 (0) | 10 | 0 | 0 |
| error-404 | 1024 | 0 (0) | 11 | 0 | 0 |
| landing | 390 | 0 (0) | 15 | 0 | 0 |
| demo-queue | 390 | 0 (0) | 59 | 0 | 0 |
| demo-clients | 390 | 0 (0) | 29 | 0 | 0 |
| demo-review | 390 | 0 (0) | 8 | 0 | 0 |
| demo-draft | 390 | 0 (0) | 7 | 0 | 0 |
| pilot | 390 | 0 (0) | 18 | 0 | 0 |
| privacy | 390 | 0 (0) | 10 | 0 | 0 |
| error-404 | 390 | 0 (0) | 11 | 0 | 0 |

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
11. button[button] "Harrowgate Joinery Not delivered VAT Jun–Aug 2026 · Overdue "
12. input[checkbox] "Select Pellow & Daughters Florists"
13. button[button] "Pellow & Daughters Florists Not delivered VAT Jul–Sep 2026 ·"
14. input[checkbox] "Select Linden Lane Nursery"
15. button[button] "Linden Lane Nursery Unreadable document VAT Jul–Sep 2026 · d"
16. input[checkbox] "Select Brackwater Cycles"
17. button[button] "Brackwater Cycles Needs review VAT Jul–Sep 2026 · due 7 Nov "
18. input[checkbox] "Select Corbel Architects"
19. button[button] "Corbel Architects Wrong client VAT Jul–Sep 2026 · due 7 Nov "
20. input[checkbox] "Select Saltmarsh Veterinary Practice"
21. button[button] "Saltmarsh Veterinary Practice Wrong period VAT Jul–Sep 2026 "
22. input[checkbox] "Select Fenwick Bakery Ltd"
23. button[button] "Fenwick Bakery Ltd Wrong period VAT Jul–Sep 2026 · due 7 Nov"
24. input[checkbox] "Select Marlow Plumbing Services"
25. button[button] "Marlow Plumbing Services Wrong client VAT Jul–Sep 2026 · due"
