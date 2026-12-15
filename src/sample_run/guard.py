"""The sample-run guard: real client records must never be put in the folder. A file whose NAME or TEXT looks like a real UK bank identifier
is refused, and so is the whole run: no report is written. The guard says which file, where and which pattern, never the number itself.

What it can detect (it cannot prove a file is fictional; a person checks that before running):
  sort_code       six digits as 12-34-56 or 12 34 56, or six digits within a few words after "sort code"
  account_number  a run of exactly eight digits (the length of a UK account number)
  iban            a UK IBAN, GB plus two check digits, a four-letter bank code and fourteen digits (spaces allowed)
A date written 01-04-26 has the shape of a sort code and an eight-digit reference has the shape of an account number: write dates in full
(1 April 2026) and shorten references in the examples. A refusal is never silenced; it is fixed in the file."""

import dataclasses
import re

PATTERNS = (
    ("sort_code", re.compile(r"(?<![\d-])\d{2}([- ])\d{2}\1\d{2}(?![\d-])")),
    ("sort_code", re.compile(r"sort[\s-]*code\W{0,12}(?:\d\D{0,2}){5}\d(?!\d)", re.I)),
    ("account_number", re.compile(r"(?<!\d)\d{8}(?!\d)")),
    ("iban", re.compile(r"\bGB\s?\d{2}\s?[A-Z]{4}(?:\s?\d){14}\b", re.I)),
)
WHAT = {"sort_code": "looks like a bank sort code", "account_number": "looks like an eight-digit bank account number", "iban": "looks like a UK IBAN"}


@dataclasses.dataclass(frozen=True)
class Hit:
    file: str
    where: str  # "file name" or "page N, line M"
    kind: str

    def text(self) -> str:
        return f"{self.file}: {self.where} {WHAT[self.kind]}."


def scan_name(name: str) -> list[Hit]:
    return [Hit(name, "the file name", k) for k, rx in PATTERNS if rx.search(name)][:1]


def scan_text(name: str, pages: list[str]) -> list[Hit]:
    """One hit per line at most (the first pattern that matches), in page and line order."""
    out = []
    for p, page in enumerate(pages, start=1):
        for n, line in enumerate(page.splitlines(), start=1):
            for k, rx in PATTERNS:
                if rx.search(line):
                    out.append(Hit(name, f"page {p}, line {n}", k))
                    break
    return out
