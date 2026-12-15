# M8 acceptance test: founder's own send through Gmail

Recorded 2026-10-13 (UTC), as reported by the reviewer from the founder, on his real Mac running the local demo (`scripts/demo.py` with `MDA_DEMO_NO_NETNS=1`).

1. He followed every acceptance step on his Mac: made the draft from the Fenwick checklist, approved the exact message, opened it in Gmail, and pressed Send himself.
2. The email ARRIVED in his inbox (he confirmed: yes).
3. Gmail pre-filled correctly - To, subject, body and line breaks (he confirmed: yes).
4. Fingerprint check:
   - **His own check: unconfirmed.** Asked whether the fingerprint on screen started with 03d6f22c2d38, he answered "not sure".
   - **Independent evidence: the printed page.** Before approving, the founder printed his own Fenwick page to PDF, at about 3:03 PM his time, on his real Mac run.
     - Under the heading "Draft version 1: Waiting for approval", that PDF reads, verbatim except for the recipient's own address, which is omitted here: "To [the operator's own email address] · message fingerprint 03d6f22c2d38 · built from checklist version f664236010fd". In the PDF the sentence wraps after "built from checklist".
     - The subject line below it reads: "Subject: Documents still needed for 1 January 2026 to 31 March 2026".
     - Who observed it: the reviewer, who read the PDF himself, and the founder's assistant. The founder did not.
     - That prefix matches the approved acceptance fingerprint (03d6f22c2d3898a001288f7e64bd4ee44a57ef2e898bae652d0fbcb5055ba98f).
