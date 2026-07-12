"""Generate a synthetic ERP release note PDF for local demo and E2E testing.

Usage: .venv/bin/python scripts/make_sample_pdf.py [output.pdf]
"""
import sys

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

SECTIONS = [
    ("1. Overview", [
        "Oracle Fusion Cloud Applications Quarterly Release Q3 2026. Published July 1, 2026. "
        "This document summarizes new features, enhancements, and required actions for the "
        "Q3 2026 update across Finance, Payroll, Procurement, and Inventory modules.",
    ]),
    ("2. Payroll", [
        "2.1 New Payroll Costing Dashboard",
        "A new dashboard is now available for payroll costing analysis. This new feature is "
        "generally available in this release and provides real-time visibility into labor cost "
        "distribution. Administrators must configure the PAY_COSTING_SETUP profile option before "
        "the dashboard displays data. See https://docs.oracle.com/payroll/costing for details.",
        "2.2 Retirement of Legacy Payroll Batch API",
        "The legacy Payroll Batch Loader SOAP API is deprecated and will be removed in a future "
        "release. This is a breaking change for integrations that consume the endpoint. Action "
        "required: customers must migrate to the REST API HCM Data Loader before end of support "
        "in Q1 2027. Mandatory migration steps are documented in note FIN-204512.",
    ]),
    ("3. Finance", [
        "3.1 General Ledger Journal Approval Workflow Enhancement",
        "The journal approval workflow now supports multi-level approval routing based on ledger, "
        "amount, and user role. This enhancement improves compliance with SOX audit requirements. "
        "Configuration is required: administrators must enable the new approval rules in the "
        "workflow setup task and review existing permission sets for the GL_JOURNAL_POST privilege.",
        "3.2 Accounts Payable Invoice Scanning Performance",
        "Invoice scanning throughput has been optimized, reducing average processing latency by "
        "40 percent. This performance improvement applies automatically; no configuration is needed.",
    ]),
    ("4. Security", [
        "4.1 TLS 1.3 Enforcement",
        "This security update enforces TLS 1.3 for all inbound web service connections. "
        "Integrations using TLS 1.2 will no longer connect after the update. Action required: "
        "verify that all third-party middleware supports TLS 1.3. Multi-factor authentication "
        "(MFA) is now mandatory for the administrator security role.",
    ]),
    ("5. Inventory", [
        "5.1 Warehouse Management Localization for Brazil",
        "New country-specific statutory reports are available for Brazil, including the "
        "Inventory Movement Report required by local regulatory authorities. This localization "
        "feature is optional and can be enabled per business unit. Preview functionality for "
        "Mexico localization is available under early access.",
    ]),
]


def build(path: str) -> None:
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("H", parent=styles["Heading1"], fontSize=14, spaceAfter=8)
    sub = ParagraphStyle("S", parent=styles["Heading2"], fontSize=11, spaceAfter=6)
    body = ParagraphStyle("B", parent=styles["BodyText"], fontSize=9.5, leading=13)

    doc = SimpleDocTemplate(path, pagesize=LETTER, topMargin=0.9 * inch, bottomMargin=0.9 * inch)
    flow = [Paragraph("Oracle Fusion Cloud Applications", heading),
            Paragraph("Release Notes — Q3 2026", heading), Spacer(1, 12)]
    for title, paragraphs in SECTIONS:
        flow.append(Paragraph(title, heading))
        for text in paragraphs:
            style = sub if text[0].isdigit() and text[1] == "." and len(text) < 80 else body
            flow.append(Paragraph(text, style))
            flow.append(Spacer(1, 6))
        flow.append(PageBreak())
    doc.build(flow)
    print(f"wrote {path}")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "Oracle_Q3_2026.pdf")
