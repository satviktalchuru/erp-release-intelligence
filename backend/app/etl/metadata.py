"""Metadata and entity extraction for ERP release notes."""
import re
from datetime import date

VENDOR_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Oracle", re.compile(r"\boracle\b|\bnetsuite\b|\bfusion\s+cloud\b", re.I)),
    ("SAP", re.compile(r"\bsap\b|\bs/4hana\b|\bsuccessfactors\b", re.I)),
    ("Microsoft Dynamics 365", re.compile(r"\bdynamics\s*365\b|\bdynamics365\b|\bd365\b|\brelease\s+wave\b", re.I)),
    ("Workday", re.compile(r"\bworkday\b", re.I)),
    ("Infor", re.compile(r"\binfor\b", re.I)),
]

VERSION_PATTERNS = [
    re.compile(r"\b(2\dR\d|2\d[ABCD])\b"),
    re.compile(r"\bQ[1-4][\s_-]?20\d\d\b", re.I),
    re.compile(r"\b20\d\d[\s_-]?FP\s?\d+\b", re.I),
    re.compile(r"\brelease\s+wave\s*\d\b", re.I),
    re.compile(r"\bversion\s+(\d+(\.\d+)+)\b", re.I),
    re.compile(r"\b(\d\d\.\d(\.\d+)?)\b"),
]

DATE_PATTERN = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|october|november|december)"
    r"\s+(\d{1,2}),?\s+(20\d\d)\b",
    re.I,
)
MONTHS = "january february march april may june july august september october november december".split()

URL_PATTERN = re.compile(r"https?://[^\s)>\]]+")
FEATURE_ID_PATTERN = re.compile(r"\b([A-Z]{2,6}-\d{3,7})\b")

FLAG_PATTERNS = {
    "is_mandatory": re.compile(r"\bmandatory\b|\brequired\s+action\b|\bmust\s+(be\s+)?(enable|migrate|update|action)\b|\baction\s+required\b", re.I),
    "is_optional": re.compile(r"\boptional\b|\bopt[\s-]?in\b", re.I),
    "is_deprecated": re.compile(r"\bdeprecat\w+\b|\bend\s+of\s+(life|support)\b|\bremoved?\s+in\s+a?\s?future\b|\bsunset\b", re.I),
    "is_preview": re.compile(r"\bpreview\b|\bbeta\b|\bearly\s+access\b", re.I),
    "is_ga": re.compile(r"\bgenerally\s+available\b|\bgeneral\s+availability\b|\bGA\b"),
}

ERP_MODULES = [
    "General Ledger", "Accounts Payable", "Accounts Receivable", "Fixed Assets",
    "Cash Management", "Finance", "Payroll", "Human Resources", "Talent Management",
    "Benefits", "Time and Labor", "Procurement", "Purchasing", "Sourcing",
    "Inventory", "Warehouse Management", "Order Management", "Manufacturing",
    "Supply Chain", "Planning", "Projects", "Project Management", "Expenses",
    "Tax", "Revenue Management", "Receivables", "Payables", "Sales", "Field Service",
    "Customer Service", "Marketing", "Commerce", "Asset Management",
]

ENTITY_PATTERNS: dict[str, re.Pattern] = {
    "api": re.compile(r"\b(REST(?:ful)?\s+API|SOAP\s+API|OData|GraphQL|web\s+service|API\s+endpoint|\w+\s+API)\b", re.I),
    "report": re.compile(r"\b([A-Z][\w\s]{2,40}?\s+Report)\b"),
    "role": re.compile(r"\b(administrator|admin\s+role|security\s+role|user\s+role|[A-Z][a-z]+\s+Manager\s+role)\b", re.I),
    "permission": re.compile(r"\b(permission\s+set|privilege|access\s+control|duty\s+role)\b", re.I),
    "table": re.compile(r"\b([A-Z][A-Z0-9_]{3,40}(?:_[A-Z0-9]+)+)\b"),
    "workflow": re.compile(r"\b(approval\s+workflow|workflow\s+rule|business\s+process\s+flow|workflow)\b", re.I),
    "configuration": re.compile(r"\b(configuration\s+(?:option|setting|parameter)|feature\s+flag|profile\s+option|setup\s+task)\b", re.I),
    "security": re.compile(r"\b(encryption|TLS\s*\d?\.?\d?|OAuth\s*2?\.?0?|single\s+sign[\s-]?on|SSO|multi[\s-]?factor|MFA|certificate)\b", re.I),
    "localization": re.compile(r"\b(localization|local\s+regulatory|country[\s-]specific|statutory)\b", re.I),
    "business_process": re.compile(r"\b(procure[\s-]to[\s-]pay|order[\s-]to[\s-]cash|record[\s-]to[\s-]report|hire[\s-]to[\s-]retire|plan[\s-]to[\s-]produce)\b", re.I),
}

COUNTRIES = [
    "United States", "Canada", "Mexico", "Brazil", "United Kingdom", "Germany",
    "France", "Spain", "Italy", "Netherlands", "India", "China", "Japan",
    "Australia", "Singapore", "Saudi Arabia", "United Arab Emirates", "Poland",
]


def detect_vendor(filename: str, text: str) -> str:
    for scope in (filename, text[:4000]):
        for vendor, pattern in VENDOR_PATTERNS:
            if pattern.search(scope):
                return vendor
    return "Unknown Vendor"


def detect_version(filename: str, text: str) -> str:
    stem = filename.rsplit(".", 1)[0].replace("_", " ")
    for scope in (stem, text[:4000]):
        for pattern in VERSION_PATTERNS:
            match = pattern.search(scope)
            if match:
                return match.group(0).replace("_", " ").strip()
    return stem[:100] or "Unversioned"


def detect_release_date(text: str) -> date | None:
    match = DATE_PATTERN.search(text[:8000])
    if not match:
        return None
    month = MONTHS.index(match.group(1).lower()) + 1
    try:
        return date(int(match.group(3)), month, int(match.group(2)))
    except ValueError:
        return None


def detect_module(text: str, heading: str = "") -> str | None:
    scope = f"{heading}\n{text[:1500]}"
    lowered = scope.lower()
    for module in ERP_MODULES:
        if module.lower() in lowered:
            return module
    return None


def detect_flags(text: str) -> dict[str, bool]:
    return {flag: bool(pattern.search(text)) for flag, pattern in FLAG_PATTERNS.items()}


def detect_feature_id(text: str) -> str | None:
    match = FEATURE_ID_PATTERN.search(text)
    return match.group(1) if match else None


def detect_links(text: str) -> list[str]:
    return list(dict.fromkeys(URL_PATTERN.findall(text)))[:10]


def extract_entities(text: str) -> list[tuple[str, str]]:
    entities: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    lowered = text.lower()
    for module in ERP_MODULES:
        if module.lower() in lowered:
            key = ("module", module)
            if key not in seen:
                seen.add(key)
                entities.append(key)

    for country in COUNTRIES:
        if country.lower() in lowered:
            key = ("country", country)
            if key not in seen:
                seen.add(key)
                entities.append(key)

    for entity_type, pattern in ENTITY_PATTERNS.items():
        for match in pattern.finditer(text):
            value = match.group(0).strip()[:300]
            key = (entity_type, value.lower())
            if key not in seen:
                seen.add(key)
                entities.append((entity_type, value))
            if len(entities) > 60:
                return entities
    return entities
