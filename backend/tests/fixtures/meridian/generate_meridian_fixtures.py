"""Generates additional Meridian Robotics test documents in formats not
already covered by the hand-written markdown files in this folder — PDF,
PPTX, XLSX, CSV, TXT — reusing the same people/teams/products so
cross-document entity resolution has something to prove across every
supported ingestion format.

Run: ./.venv/bin/python tests/fixtures/meridian/generate_meridian_fixtures.py
"""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
import openpyxl
from pptx import Presentation
from pptx.util import Inches, Pt

FIXTURES_DIR = Path(__file__).resolve().parent


def make_headcount_csv() -> None:
    content = """team,headcount,budget_owner,location
Hardware Engineering,42,Elena Cho,Austin
Firmware Team,15,Elena Cho,Austin
Platform Team,28,Priya Nair,Austin
Data Team,11,Diego Ramirez,Remote
QA Team,9,Tom Baxter,Austin
Sales,20,Sarah Kim,Austin
Customer Success,14,Nadia Fischer,Remote
"""
    (FIXTURES_DIR / "05-headcount.csv").write_text(content, encoding="utf-8")


def make_board_deck_pptx() -> None:
    prs = Presentation()

    def add_bullets(title: str, bullets: list[str]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title
        body = slide.placeholders[1].text_frame
        body.text = bullets[0]
        for b in bullets[1:]:
            p = body.add_paragraph()
            p.text = b

    title_slide = prs.slides.add_slide(prs.slide_layouts[0])
    title_slide.shapes.title.text = "Q3 Board Review — Meridian Robotics"
    title_slide.placeholders[1].text = "Prepared by Aisha Patel and James O'Connell"

    add_bullets(
        "RoboArm X2 Program Status",
        [
            "Hardware Engineering (Raj Subramaniam) completed the actuator redesign ahead of schedule",
            "Firmware Team behind schedule — engineers diverted to the RoboArm X1 recall fix in June",
            "QA Team (Tom Baxter) blocked on certification until firmware is feature-complete",
            "Target GA: Q4 — top program risk per Marcus Webb",
        ],
    )
    add_bullets(
        "Globex Manufacturing — Key Account",
        [
            "ACV expanding from $2.4M to approximately $3.1M",
            "Indiana expansion: 15 additional RoboArm X1 units, pending James O'Connell sign-off",
            "Confirmed as first customer to receive RoboArm X2 units",
            "Relationship stabilized by Sarah Kim and Nadia Fischer after the May incident",
        ],
    )
    add_bullets(
        "Financial Summary",
        [
            "RoboArm X1 revenue: $3.9M in Q3, down from $4.2M in Q2 as X2 anticipation grows",
            "FleetSync revenue: $1.45M in Q3, up from $1.1M in Q2",
            "Warehouse Nav Suite revenue: $480K in Q3, up from $300K in Q2",
        ],
    )

    prs.save(FIXTURES_DIR / "06-q3-board-deck.pptx")


def make_quarterly_metrics_xlsx() -> None:
    wb = openpyxl.Workbook()

    ws1 = wb.active
    ws1.title = "Revenue by Product"
    ws1.append(["product", "q2_revenue_usd", "q3_revenue_usd", "owner"])
    ws1.append(["RoboArm X1", 4200000, 3900000, "Elena Cho"])
    ws1.append(["FleetSync", 1100000, 1450000, "Priya Nair"])
    ws1.append(["Warehouse Nav Suite", 300000, 480000, "Priya Nair"])

    ws2 = wb.create_sheet("Team Budget")
    ws2.append(["team", "budget_usd", "owner"])
    ws2.append(["Hardware Engineering", 6200000, "Elena Cho"])
    ws2.append(["Firmware Team", 2400000, "Elena Cho"])
    ws2.append(["Platform Team", 4100000, "Priya Nair"])
    ws2.append(["Data Team", 1600000, "Diego Ramirez"])
    ws2.append(["QA Team", 1300000, "Tom Baxter"])

    wb.save(FIXTURES_DIR / "07-quarterly-metrics.xlsx")


def make_contract_amendment_pdf() -> None:
    text = """Contract Amendment No. 3
Meridian Robotics Inc. <-> Globex Manufacturing

Effective Date: August 15, 2026

This amendment expands the Master Service Agreement between Meridian
Robotics Inc. and Globex Manufacturing to add fifteen (15) additional
RoboArm X1 units for deployment at Globex Manufacturing's Indiana
warehouse, increasing the Annual Contract Value from $2.4M to
approximately $3.1M.

Globex Manufacturing is confirmed as the first customer to receive
RoboArm X2 units upon General Availability.

Signed:

James O'Connell
Chief Financial Officer, Meridian Robotics Inc.

Robert Hayes
VP of Operations, Globex Manufacturing
"""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    doc.save(FIXTURES_DIR / "08-globex-contract-amendment.pdf")
    doc.close()


def make_standup_notes_txt() -> None:
    content = """Firmware Team Standup Notes — Week 34

Attendees: Elena Cho, Kevin Osei

Kevin Osei (Firmware Engineer, reports to Elena Cho) gave an update on
RoboArm X2 motion-control firmware build 5.1.0: core idle-state handling
rewrite is complete and passing the new concurrent idle-state transition
tests added after the RoboArm X1 recall.

Build 5.1.0 is currently blocked on the QA sign-off gate that Tom Baxter's
QA Team is finalizing (corrective action #2 from the RoboArm X1 incident
postmortem) before it can be handed to QA for RoboArm X2 certification.

Elena Cho noted this is now the long pole for RoboArm X2's Q4 GA date and
asked Kevin Osei to sync directly with Tom Baxter this week.
"""
    (FIXTURES_DIR / "09-standup-notes-week34.txt").write_text(content, encoding="utf-8")


def main() -> None:
    make_headcount_csv()
    make_board_deck_pptx()
    make_quarterly_metrics_xlsx()
    make_contract_amendment_pdf()
    make_standup_notes_txt()
    print(f"Wrote fixtures to {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
