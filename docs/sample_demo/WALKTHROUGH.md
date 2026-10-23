# Sample demonstration: a walkthrough

This page is for someone who wants to see what the document checker does, without setting anything up. Everything in it is sample data: a made-up bakery, made-up suppliers and a made-up bank, for one VAT quarter (1 January to 31 March 2026). Nothing is sent to anyone.

## How it is made

One command makes the whole demonstration, from a clean copy of the repository, after `make setup`:

```
make sample-demonstration
```

It takes the sample pack (six made-up documents and the list of what the quarter needs), checks each document, and writes the results to one folder, `outputs/sample_demonstration/`. It needs no internet connection, no account and no key. The documents are read by a **fake provider**, a stand-in that the project's tests already use in place of a real reader, running on the same computer.

The command writes the same files, byte for byte, every time it runs. A copy of the expected result is kept in `artifacts/sample_demonstration/expected/`, and a test runs the command twice and compares both runs with that copy.

## Step 1: the checklist for the quarter

![The top of the report: the banner, the period, and the checklist for the quarter, each item marked Missing, Needs a person or Not applicable](walkthrough/1-checklist.png)

The report opens with a banner on every page: "Sample run on fictional or anonymised examples. Not a client record. Nothing is sent." Below it is the checklist for the quarter. Each item has a plain label:

- **Missing**: nothing that could count for it has arrived. Here, the sales invoices, and bank statements for March.
- **Needs a person**: something arrived, but a person must look before it counts. Here, the purchase invoices.
- **Not applicable**: the item does not apply to this business, from the answers given (for example, no credit notes this quarter).

Under each item, a sentence says why.

## Step 2: what happened to each document

![The documents section: six cards, each with the file name, its outcome and the reason, and the values that were read from it](walkthrough/2-documents.png)

Each document gets a card with its outcome and the reason:

- **Wrong period**: the oven service invoice is from November 2025, and one statement is from the same quarter a year earlier. Neither counts.
- **Needs a person**: the other invoices and the January to February statement. The reader found no "addressed to" name on them, so a person confirms they are this client's.
- **Unsupported, not read**: a Word file. The checks refuse Word files without opening them and say what to send instead.

Nothing is accepted automatically. Even a document that passes every check waits for a person.

## Step 3: the review queue

![The review queue for the one job: the lane it sits in, what it is shown as, what is missing and what needs a person](walkthrough/3-review-queue.png)

The review queue is where a practice would see this job among its others. The same rules as the product's review screen place it in the **needs decision** lane, shown as **Wrong period**: a document from the wrong period is the most specific problem to look at first. It also lists what is missing, what needs a person, and that a chase draft has been made but not approved or sent.

## Step 4: the chase email draft, and what a person must check

![The chase email marked DRAFT and NOT SENT, and the numbered list of what a person must check](walkthrough/4-draft-and-checks.png)

For the items that are missing, the tool writes a chase email to the client, asking only for those (the sales invoices, and the March statement). It is clearly marked **DRAFT · NOT SENT**. It is made only from the checklist, never from the documents' own text, and this demonstration cannot send email at all.

Last comes a numbered list of what a person must check before anything is used: each document that needs a look, each wrong-period document, the Word file, whether the set of invoices is complete, and the draft itself.

## What this demo does not show

- **Sample documents only.** Six made-up documents for one made-up business and one quarter. It says nothing about how the tool handles the variety of real documents.
- **The fake provider is not a real reader.** It is a simple stand-in used in testing, and it reads very little. It takes a document's heading ("Invoice", "Bank statement") as who it is from. It does not recognise "Bill to:", so it finds no addressee on any invoice. That is why the van hire invoice, which is billed to a different business, is flagged only as "no addressee could be read", not as the wrong client. The product's checks after the reader are real; the reading is not.
- **Unreadable files stay unclear.** If a file cannot be read, the items it might fill stay "needs a person" until someone looks. This pack has no unreadable file, so the pictures do not show that case; a test checks it.
- **No real client data.** Every name, document and figure is made up, and the email address is on a reserved test domain that cannot receive mail.
- **It has not been tested on real firms.** No practice has used it on its own work.
- **No claim about accuracy.** This demonstration shows what the checks do with these six documents. It is not evidence of how often they would be right on real documents.
- **Nothing is sent, and nothing is saved anywhere else.** The only connection it opens is to the fake provider on the same computer.
- **One job, one checklist.** The queue holds a single job. The VAT quarter checklist has not yet been reviewed by a practitioner, and the report says so.
