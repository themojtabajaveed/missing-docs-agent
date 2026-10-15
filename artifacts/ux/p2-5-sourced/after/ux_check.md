# Accessibility check: axe and keyboard walk

axe-core 4.10.3, rules tagged wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, best-practice. Keyboard walk: Tab from the top of the page until focus comes back round.

| State | Width | axe violations (serious or critical) | Tab stops | No visible focus | Hidden when focused (2.4.11) |
|---|---|---|---|---|---|
| demo-draft | 1440 | 0 (0) | 7 | 0 | 0 |
| demo-draft | 1024 | 0 (0) | 7 | 0 | 0 |
| demo-draft | 390 | 0 (0) | 7 | 0 | 0 |

Tab order on demo-draft at 1440 px (first 25 stops):

1. a "← Queue / Chase draft"
2. a "Skip to content"
3. a "About DocsDue"
4. a "▤ Queue"
5. a "♣ Clients"
6. a "✉ Drafts"
7. a "◷ History"
