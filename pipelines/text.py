"""Text cleaning and normalisation helpers (pure functions, unit-tested)."""

from __future__ import annotations

import html as htmllib
import re
import unicodedata

from bs4 import BeautifulSoup

# Lines removed from descriptions before skill extraction. Each pattern is documented in
# docs/DATA_QUALITY.md with the reason it exists.
BOILERPLATE_PATTERNS = [
    r"please mention the word .* when applying",  # Remote OK anti-spam instruction
    r"^#li-[a-z0-9]+$",  # LinkedIn tracking hashtags copied into ATS text
    r"equal (employment )?opportunity employer",
    r"we (do not|don't) discriminate",
    r"regardless of (race|color|religion)",
    r"^apply (now|here|today)[.!]?$",
    r"^share this job",
]
_BOILER = [re.compile(p, re.IGNORECASE) for p in BOILERPLATE_PATTERNS]
_WS = re.compile(r"[ \t\u00a0]+")


def html_to_text(raw: str | None) -> str:
    """HTML (or already-plain text) to clean plain text with paragraph breaks kept."""
    if not raw:
        return ""
    raw = htmllib.unescape(raw) if "&lt;" in raw[:200] else raw
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "img", "iframe"]):
        tag.decompose()
    for br in soup.find_all(["br", "p", "li", "div", "h1", "h2", "h3", "h4", "tr"]):
        br.insert_before("\n")
    text = soup.get_text()
    text = unicodedata.normalize("NFKC", text)
    lines = []
    for line in text.splitlines():
        line = _WS.sub(" ", line).strip(" -•*\u2022")
        if not line:
            continue
        if any(p.search(line) for p in _BOILER):
            continue
        lines.append(line)
    return "\n".join(lines)


SENIORITY_RULES = [
    ("intern", r"\bintern(ship)?\b"),
    ("junior", r"\b(junior|jr\.?|entry[- ]level|graduate|associate)\b"),
    ("lead", r"\b(lead|principal|staff|head of|director|vp|architect)\b"),
    ("senior", r"\b(senior|sr\.?|iii|iv)\b"),
]

TITLE_NOISE = re.compile(
    r"\((?:remote|hybrid|onsite|on-site|contract|full[- ]time|part[- ]time"
    r"|m/w/d|f/m/d|w/m/d)[^)]*\)"
    r"|\s[-–|/]\s*(remote|hybrid|anywhere|worldwide).*$"
    r"|\bremote\b|\bm/w/d\b|\bf/m/d\b",
    re.IGNORECASE,
)


def normalize_title(title: str) -> str:
    t = TITLE_NOISE.sub(" ", title or "")
    t = re.sub(r"[^\w+#./ -]", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def detect_seniority(title: str) -> str:
    t = (title or "").lower()
    for level, pattern in SENIORITY_RULES:
        if re.search(pattern, t):
            return level
    return "mid"


# Ordered: the first matching family wins, so specific families come before generic ones.
ROLE_FAMILIES: list[tuple[str, str]] = [
    (
        "ml_ai",
        r"machine learning|\bml\b|\bai\b|artificial intelligence|deep learning|\bnlp\b|"
        r"computer vision|\bllm|mlops|genai|generative",
    ),
    ("data_science", r"data scien|applied scien|research scien|statistic|quantitative"),
    (
        "data_engineering",
        r"data engineer|analytics engineer|\betl\b|big data|data platform|"
        r"data architect|data warehouse",
    ),
    (
        "data_analytics",
        r"data analyst|business intelligence|\bbi\b|analytics|insights analyst|"
        r"reporting analyst",
    ),
    (
        "devops_cloud",
        r"devops|\bsre\b|site reliability|platform engineer|cloud|infrastructure|"
        r"kubernetes|systems engineer|sysadmin|system administrator|network engineer",
    ),
    ("security", r"secur|cyber|appsec|penetration|\bsoc\b|infosec"),
    ("mobile", r"\bios\b|android|mobile|flutter|react native|swift|kotlin"),
    ("fullstack", r"full[- ]?stack"),
    ("frontend", r"front[- ]?end|\bui engineer|react|angular|vue|web developer"),
    (
        "backend",
        r"back[- ]?end|\bapi\b|java\b|python developer|golang|\bgo engineer|node|"
        r"\.net|ruby|php|scala|rust|elixir|c\+\+|c#",
    ),
    ("qa_testing", r"\bqa\b|quality assurance|\btest|sdet|automation engineer"),
    ("embedded", r"embedded|firmware|fpga|hardware engineer"),
    (
        "software_engineering",
        r"software|developer|engineer|programmer|\bcto\b|tech lead|"
        r"engineering manager",
    ),
]
_ROLE_RE = [(fam, re.compile(p, re.IGNORECASE)) for fam, p in ROLE_FAMILIES]
TECH_FAMILIES = [f for f, _ in ROLE_FAMILIES]

ROLE_FAMILY_LABELS = {
    "ml_ai": "ML / AI Engineering",
    "data_science": "Data Science",
    "data_engineering": "Data Engineering",
    "data_analytics": "Data & BI Analytics",
    "devops_cloud": "DevOps / Cloud / SRE",
    "security": "Security",
    "mobile": "Mobile",
    "fullstack": "Full-stack",
    "frontend": "Frontend",
    "backend": "Backend",
    "qa_testing": "QA / Testing",
    "embedded": "Embedded",
    "software_engineering": "Software Engineering (general)",
    "other": "Non-tech / other",
}

NON_TECH_GUARD = re.compile(
    r"sales|account executive|marketing|recruit|customer success|customer support|"
    r"\bhr\b|human resources|accountant|bookkeep|copywriter|content writer|nurse|teacher|"
    r"virtual assistant|paralegal|legal counsel|social media",
    re.IGNORECASE,
)
TECH_OVERRIDE = re.compile(r"engineer|developer|scientist|devops|data|software", re.IGNORECASE)


def classify_role_family(title: str) -> str:
    t = title or ""
    if NON_TECH_GUARD.search(t) and not TECH_OVERRIDE.search(t):
        return "other"
    for fam, rx in _ROLE_RE:
        if rx.search(t):
            return fam
    return "other"


REMOTE_RX = re.compile(r"remote|anywhere|worldwide|work from home|wfh|distributed", re.I)


def normalize_location(loc: str | None) -> tuple[str | None, bool | None]:
    if not loc:
        return None, None
    is_remote = bool(REMOTE_RX.search(loc))
    cleaned: str | None = re.sub(r"\s+", " ", loc).strip(" ,;|-")
    stripped = re.sub(
        r"\b(remote|onsite|on-site|hybrid)\b\s*[-:(]?\s*", "", cleaned or "", flags=re.I
    )
    cleaned = stripped.strip(" ,;|-()") or ("Remote" if is_remote else None)
    if cleaned and cleaned.lower() in {"anywhere", "worldwide", "global"}:
        cleaned = "Worldwide"
    return (cleaned[:256] if cleaned else None), is_remote


def normalize_company(name: str | None) -> str | None:
    if not name:
        return None
    n = name.lower()
    n = re.sub(
        r"\b(inc|llc|ltd|gmbh|corp|corporation|co|limited|plc|pvt|private|s\.?a)\b\.?", "", n
    )
    n = re.sub(r"[^\w ]", " ", n)
    return re.sub(r"\s+", " ", n).strip() or None
