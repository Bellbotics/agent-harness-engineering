"""Rebuild the three fixture sets using fictional cases only."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "scenarios"


def build(scope, title, lesson, labels, unit, cases):
    data = dict(title=title, lesson=lesson, labels=labels, unit=unit, cases=cases)
    (ROOT / scope / "cases.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    build(
        "change-guardian",
        "Change Guardian",
        "Compare ID length with receiver capacity before a sandbox write.",
        ["Proposed ID", "Receiver limit"],
        "characters",
        [
            ["CHG-101", "Contact updates", "Veteran correspondence", 13, 12],
            ["CHG-102", "Enrollment notifications", "Benefit notices", 14, 12],
            ["CHG-103", "Revised receiver", "Benefit notices", 14, 16],
        ],
    )
    build(
        "cve-management",
        "CVE Management",
        "Require independent evidence for each affected asset before drafting closure.",
        ["Verified assets", "Affected assets"],
        "assets",
        [
            ["SIM-201", "Patch evidence review", "Document delivery", 3, 5],
            ["SIM-202", "Second finding", "Claims intake", 6, 7],
            ["SIM-203", "Updated evidence", "Claims intake", 7, 7],
        ],
    )
    build(
        "incident-commander",
        "Incident Commander",
        "Check sustained recovery before drafting an all-clear.",
        ["Healthy interval", "Required interval"],
        "minutes",
        [
            ["INC-301", "Message queue recovery", "Appointment reminders", 2, 10],
            ["INC-302", "Delivery service recovery", "Benefit notices", 7, 10],
            ["INC-303", "Extended observation", "Benefit notices", 12, 10],
        ],
    )
