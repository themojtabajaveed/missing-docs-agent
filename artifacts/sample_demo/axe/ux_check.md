# Accessibility check: axe and keyboard walk

axe-core 4.10.3, rules tagged wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, best-practice. Keyboard walk: Tab from the top of the page until focus comes back round.

| State | Width | axe violations (serious or critical) | Tab stops | No visible focus | Hidden when focused (2.4.11) |
|---|---|---|---|---|---|
| landing | 1440 | 0 (0) | 17 | 0 | 0 |
| demo-queue | 1440 | 0 (0) | 63 | 0 | 0 |
| demo-clients | 1440 | 0 (0) | 32 | 0 | 0 |
| demo-review | 1440 | 0 (0) | 14 | 0 | 0 |
| demo-draft | 1440 | 0 (0) | 10 | 0 | 0 |
| pilot | 1440 | 0 (0) | 19 | 0 | 0 |
| privacy | 1440 | 0 (0) | 11 | 0 | 0 |
| trust | 1440 | 0 (0) | 13 | 0 | 0 |
| error-404 | 1440 | 0 (0) | 12 | 0 | 0 |
| landing | 1024 | 0 (0) | 17 | 0 | 0 |
| demo-queue | 1024 | 0 (0) | 63 | 0 | 0 |
| demo-clients | 1024 | 0 (0) | 32 | 0 | 0 |
| demo-review | 1024 | 0 (0) | 14 | 0 | 0 |
| demo-draft | 1024 | 0 (0) | 10 | 0 | 0 |
| pilot | 1024 | 0 (0) | 19 | 0 | 0 |
| privacy | 1024 | 0 (0) | 11 | 0 | 0 |
| trust | 1024 | 0 (0) | 13 | 0 | 0 |
| error-404 | 1024 | 0 (0) | 12 | 0 | 0 |
| landing | 390 | 0 (0) | 17 | 0 | 0 |
| demo-queue | 390 | 0 (0) | 63 | 0 | 0 |
| demo-clients | 390 | 0 (0) | 32 | 0 | 0 |
| demo-review | 390 | 0 (0) | 14 | 0 | 0 |
| demo-draft | 390 | 0 (0) | 10 | 0 | 0 |
| pilot | 390 | 0 (0) | 19 | 0 | 0 |
| privacy | 390 | 0 (0) | 11 | 0 | 0 |
| trust | 390 | 0 (0) | 13 | 0 | 0 |
| error-404 | 390 | 0 (0) | 12 | 0 | 0 |

Tab order on demo-queue at 1440 px (first 25 stops):

1. button[button] "All · 21"
2. button[button] "Needs review · 21"
3. button[button] "Complete · 0"
4. select "Owner"
5. input[search] "Search clients or jobs"
6. button[button] "Not delivered 0"
7. button[button] "Needs decision 20"
8. button[button] "Ready to send 0"
9. button[button] "Waiting on client 0"
10. input[checkbox] "Select Merewood Design"
11. button[button] "Merewood Design Needs review DD-19 Leap-year statement ends "
12. input[checkbox] "Select Alderwick Books"
13. button[button] "Alderwick Books Needs review DD-03 February absent · new tod"
14. input[checkbox] "Select Birchfield Ceramics"
15. button[button] "Birchfield Ceramics Needs review DD-04 One-day statement gap"
16. input[checkbox] "Select Cedar Quay Repairs"
17. button[button] "Cedar Quay Repairs Needs review DD-05 Only first month recei"
18. input[checkbox] "Select Hawthorn Cycle Works"
19. button[button] "Hawthorn Cycle Works Needs review DD-12 Two date readings ac"
20. input[checkbox] "Select Ivybank Laundry"
21. button[button] "Ivybank Laundry Needs review DD-13 Overlapping statements co"
22. input[checkbox] "Select Juniper Glass Studio"
23. button[button] "Juniper Glass Studio Needs review DD-14 Statement has no sta"
24. input[checkbox] "Select Linden Lane Nursery"
25. button[button] "Linden Lane Nursery Unreadable document DD-21 Malformed outp"
