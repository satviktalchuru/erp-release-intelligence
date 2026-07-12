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


SAP_SECTIONS = [
    ("1. Overview", [
        "SAP S/4HANA Cloud 2026 FP01 Feature Pack. Published August 15, 2026. This document "
        "summarizes changes across Finance, Procurement, Sales, and Manufacturing modules.",
    ]),
    ("2. Finance", [
        "2.1 Universal Journal Performance Optimization",
        "Posting throughput to the universal journal has been improved, reducing period-close "
        "latency by 30 percent. This performance enhancement applies automatically.",
        "2.2 New Statutory Reporting for Germany",
        "Country-specific statutory reports for Germany are now generally available to satisfy "
        "local regulatory requirements. Compliance teams should review the new report layouts. "
        "Configuration is required to activate the reporting variant per company code.",
    ]),
    ("3. Procurement", [
        "3.1 Deprecation of Classic Purchase Requisition BAPI",
        "The classic purchase requisition BAPI is deprecated. This is a breaking change: "
        "integrations must migrate to the OData Purchase Requisition API before end of support. "
        "Action required: mandatory migration for all custom workflows consuming the BAPI.",
    ]),
    ("4. Sales", [
        "4.1 New Sales Order Fulfillment Dashboard",
        "A new dashboard introduces real-time order fulfillment monitoring. This new feature is "
        "available in preview for early adopter customers and includes configurable KPI tiles.",
    ]),
]

DYNAMICS_SECTIONS = [
    ("1. Overview", [
        "Microsoft Dynamics 365 Release Wave 2 2026. Published October 1, 2026. This document "
        "summarizes new capabilities across Finance, Supply Chain, Sales, and Customer Service.",
    ]),
    ("2. Finance", [
        "2.1 Automated Bank Reconciliation Matching",
        "A new machine-learning-assisted matching engine is now generally available for bank "
        "reconciliation. This new feature reduces manual matching effort for high-volume accounts.",
        "2.2 Deprecation of Legacy Budget Control API",
        "The legacy Budget Control SOAP endpoint is deprecated and will be removed in a future "
        "wave. This is a breaking change: integrations must migrate to the modern OData budget "
        "API. Action required: mandatory migration before end of support.",
    ]),
    ("3. Supply Chain", [
        "3.1 Warehouse Mobile App Performance Improvements",
        "Scan-to-pick workflows in the warehouse mobile app are faster, reducing average pick "
        "time by 20 percent. This performance enhancement applies automatically.",
    ]),
    ("4. Security", [
        "4.1 Conditional Access Policy Enforcement",
        "Conditional access policies are now enforced for all administrator security roles. "
        "Action required: verify existing service accounts comply with the new policy before "
        "rollout. Multi-factor authentication (MFA) is mandatory for privileged roles.",
    ]),
    ("5. Customer Service", [
        "5.1 New Omnichannel Routing Dashboard",
        "A new dashboard for omnichannel case routing is available in preview. Configuration is "
        "required to enable routing rules per queue before the dashboard reflects live data.",
    ]),
]

SECTION_SETS = {"oracle": SECTIONS, "sap": SAP_SECTIONS, "dynamics": DYNAMICS_SECTIONS}
TITLES = {
    "oracle": ("Oracle Fusion Cloud Applications", "Release Notes — Q3 2026"),
    "sap": ("SAP S/4HANA Cloud", "Release Notes — 2026 FP01"),
    "dynamics": ("Microsoft Dynamics 365", "Release Notes — Release Wave 2 2026"),
}


def build(path: str, vendor: str = "oracle") -> None:
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("H", parent=styles["Heading1"], fontSize=14, spaceAfter=8)
    sub = ParagraphStyle("S", parent=styles["Heading2"], fontSize=11, spaceAfter=6)
    body = ParagraphStyle("B", parent=styles["BodyText"], fontSize=9.5, leading=13)

    doc = SimpleDocTemplate(path, pagesize=LETTER, topMargin=0.9 * inch, bottomMargin=0.9 * inch)
    title_lines = TITLES[vendor]
    flow = [Paragraph(title_lines[0], heading),
            Paragraph(title_lines[1], heading), Spacer(1, 12)]
    for title, paragraphs in SECTION_SETS[vendor]:
        flow.append(Paragraph(title, heading))
        for text in paragraphs:
            style = sub if text[0].isdigit() and text[1] == "." and len(text) < 80 else body
            flow.append(Paragraph(text, style))
            flow.append(Spacer(1, 6))
        flow.append(PageBreak())
    doc.build(flow)
    print(f"wrote {path}")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "Oracle_Q3_2026.pdf"
    vendor_arg = sys.argv[2] if len(sys.argv) > 2 else "oracle"
    build(out, vendor_arg)
