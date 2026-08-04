"""Generates the three synthetic test documents used to validate the
pipeline end-to-end. They deliberately reuse the same people/teams/
products across DOCX, Markdown, and CSV so cross-document entity
resolution has something real to prove.

Run: python tests/fixtures/generate_fixtures.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document

FIXTURES_DIR = Path(__file__).resolve().parent


def make_org_chart_docx() -> None:
    doc = Document()
    doc.add_heading("Acme Corp Org Overview", level=0)

    doc.add_heading("Leadership", level=1)
    doc.add_paragraph(
        "Jane Doe is VP of Engineering at Acme Corp. Jane Doe reports to John Smith, "
        "the CEO. John Smith founded Acme Corp in 2015."
    )

    doc.add_heading("Teams", level=1)
    doc.add_heading("Platform Team", level=2)
    doc.add_paragraph(
        "The Platform Team is owned by Jane Doe. The Platform Team builds and "
        "produces the Core API, which is used by every other team at Acme Corp."
    )
    doc.add_paragraph(
        "Bob Lee is a Senior Engineer on the Platform Team. Bob Lee reports to Jane Doe."
    )

    doc.add_heading("Data Team", level=2)
    doc.add_paragraph(
        "The Data Team is led by Alice Wu. The Data Team depends_on the Core API "
        "for all of its ingestion pipelines."
    )

    doc.save(FIXTURES_DIR / "org_chart.docx")


def make_roadmap_md() -> None:
    content = """# Product X Roadmap Q3 2026

## Overview

Product X is owned by Jane Doe's Platform Team. Product X uses the Core API
for authentication and billing.

## Risks

The Churn Rate metric increased 12% in the last quarter. This increase
appears correlated with the March outage, which was caused by the Core
API's database migration decision.

## Customers

Globex Inc has requested a new export feature for Product X. Globex Inc's
account is owned by Jane Doe.
"""
    (FIXTURES_DIR / "roadmap.md").write_text(content, encoding="utf-8")


def make_customers_csv() -> None:
    content = """customer_name,account_owner,product,status
Globex Inc,Jane Doe,Product X,active
Initech,Alice Wu,Product X,active
Umbrella Corp,Bob Lee,Core API,trial
"""
    (FIXTURES_DIR / "customers.csv").write_text(content, encoding="utf-8")


def main() -> None:
    make_org_chart_docx()
    make_roadmap_md()
    make_customers_csv()
    print(f"Wrote fixtures to {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
