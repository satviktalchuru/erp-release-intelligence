"""Category, impact, and risk classification driven by language signals."""
import re

# Ordered by specificity: the first matching category wins on score ties.
CATEGORY_SIGNALS: list[tuple[str, re.Pattern]] = [
    ("Deprecation", re.compile(r"\bdeprecat\w+|end\s+of\s+(life|support)|will\s+be\s+removed|sunset\b", re.I)),
    ("Security", re.compile(r"\bsecurity|vulnerabilit|encryption|authenticat|authoriz|CVE-\d|TLS|OAuth|MFA\b", re.I)),
    ("Compliance", re.compile(r"\bcompliance|regulatory|statutory|GDPR|SOX|audit\s+requirement|legal\s+requirement\b", re.I)),
    ("Migration", re.compile(r"\bmigrat\w+|upgrade\s+path|transition\s+to|move\s+to\s+the\s+new\b", re.I)),
    ("Performance", re.compile(r"\bperformance|faster|latency|throughput|optimi[sz]|response\s+time\b", re.I)),
    ("API", re.compile(r"\bAPI|REST|SOAP|OData|GraphQL|endpoint|web\s+service\b", re.I)),
    ("Integration", re.compile(r"\bintegrat\w+|connector|middleware|sync\w*\s+with|third[\s-]party\b", re.I)),
    ("Reporting", re.compile(r"\breport\w*|dashboard|analytics|KPI|BI\b", re.I)),
    ("Workflow", re.compile(r"\bworkflow|approval|business\s+process\s+flow|routing\b", re.I)),
    ("Database", re.compile(r"\bdatabase|table\s+structure|schema|index\w*|column\b", re.I)),
    ("Configuration", re.compile(r"\bconfigur\w+|setup|profile\s+option|feature\s+flag|setting\b", re.I)),
    ("UI", re.compile(r"\buser\s+interface|UI\b|redesign\w*|layout|usability|screen|page\s+design", re.I)),
    ("Bug Fix", re.compile(r"\bbug|fixed\s+an?\s+issue|resolved\s+an?\s+issue|correct\w+\s+an?\s+(error|issue)|patch\b", re.I)),
    ("New Feature", re.compile(r"\bnew\s+(feature|capability|functionality|module)|introduc\w+|now\s+available|added\s+support\b", re.I)),
    ("Enhancement", re.compile(r"\benhanc\w+|improv\w+|updated?|extended|expanded\b", re.I)),
]

RISK_SIGNALS: dict[str, re.Pattern] = {
    "mandatory": re.compile(r"\bmandatory|action\s+required|must\s+(be\s+)?(enable|migrate|update)\b", re.I),
    "breaking": re.compile(r"\bbreaking\s+change|not\s+backward\s+compatible|incompatib|will\s+no\s+longer\b", re.I),
    "deprecated_api": re.compile(r"\bdeprecat\w+\s+(API|endpoint|service|integration)|API\s+\w*\s?deprecat", re.I),
    "security_update": re.compile(r"\bsecurity\s+(update|patch|fix|enhancement)|vulnerabilit\b", re.I),
    "config_required": re.compile(r"\bconfiguration\s+(is\s+)?required|must\s+configure|requires\s+setup\b", re.I),
    "migration": re.compile(r"\bmigrat\w+|upgrade\s+required|conversion\s+required\b", re.I),
    "role_permission": re.compile(r"\brole|permission|privilege|access\s+control\b", re.I),
    "workflow_impact": re.compile(r"\bworkflow|approval\s+process|business\s+process\b", re.I),
}

IMPACT_LEVELS = ["Low", "Medium", "High", "Critical"]


def classify_category(text: str) -> str:
    best = ("Enhancement", 0)
    for category, pattern in CATEGORY_SIGNALS:
        score = len(pattern.findall(text))
        if score > best[1]:
            best = (category, score)
    return best[0]


def risk_signals(text: str) -> list[str]:
    return [name for name, pattern in RISK_SIGNALS.items() if pattern.search(text)]


def assign_impact_and_risk(text: str) -> tuple[str, str, list[str]]:
    """Score impact/risk from mandatory, breaking, deprecation, security,
    configuration, migration, and role/workflow language."""
    signals = risk_signals(text)
    heavy = {"mandatory", "breaking", "deprecated_api", "security_update"}
    medium = {"config_required", "migration"}

    score = 0
    score += 3 * len(heavy & set(signals))
    score += 2 * len(medium & set(signals))
    score += 1 * len(set(signals) - heavy - medium)

    if score >= 6:
        level = "Critical"
    elif score >= 4:
        level = "High"
    elif score >= 2:
        level = "Medium"
    else:
        level = "Low"

    # Risk tracks impact but escalates for breaking/deprecation combinations
    risk = level
    if "breaking" in signals and level in ("Medium", "High"):
        risk = IMPACT_LEVELS[min(IMPACT_LEVELS.index(level) + 1, 3)]
    return level, risk, signals
