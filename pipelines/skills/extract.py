"""Skill extraction.

Method 1, `dictionary` (baseline): spaCy PhraseMatcher over every alias of every taxonomy
skill. Aliases match case-insensitively; names that are ordinary English words in lower
case ("Go", "Rust", "Spark", "R") match only with their exact casing, and are rejected at
the start of a line/sentence where capitalisation is uninformative.

Method 2, `linked` (improved): dictionary results PLUS a linker for mentions the dictionary
misses (typos, variants such as "Postgress", "TensorFlow2", "k8s cluster"). Candidate
phrases come from skill-dense contexts (comma/slash separated lists, tag lists,
requirement lines). Each candidate is linked to the nearest taxonomy surface form by
sentence-embedding cosine similarity when sentence-transformers is installed, otherwise by
character-level fuzzy similarity. Both thresholds are configurable and documented.

Required vs preferred: a skill is "preferred" if every mention sits under a
nice-to-have / bonus / preferred heading or on a line containing such a phrase.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

import spacy
from rapidfuzz import fuzz, process
from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans

from core.logging import get_logger
from pipelines.skills.taxonomy import Taxonomy, get_taxonomy

log = get_logger(__name__)

AMBIGUOUS_EXACT = {
    "Go",
    "Rust",
    "Swift",
    "Ruby",
    "Spark",
    "Express",
    "Node",
    "Oracle",
    "Phoenix",
    "Unity",
    "Excel",
    "React",
    "Dart",
    "Julia",
    "Perl",
    "Lua",
    "Zig",
    "Deno",
    "R",
    "Java",
    "SAP",
}

PREFERRED_HEADER = re.compile(
    r"^(nice[- ]to[- ]haves?|bonus( points)?|preferred( qualifications| skills)?|"
    r"good[- ]to[- ]have|desirable|pluses|extra credit|it would be great if)\b",
    re.IGNORECASE,
)
REQUIRED_HEADER = re.compile(
    r"^(requirements|required|must[- ]haves?|qualifications|what (you'll|you will) (need|bring)|"
    r"who you are|about you|responsibilities|what you('ll)? do|skills|tech stack|our stack)\b",
    re.IGNORECASE,
)
PREFERRED_INLINE = re.compile(
    r"nice[- ]to[- ]have|is a (big )?plus|are a plus|bonus|preferred|ideally|good to have",
    re.IGNORECASE,
)


@dataclass
class Extracted:
    skill: str
    required: bool
    confidence: float
    method: str


class DictionaryExtractor:
    method = "dictionary"

    def __init__(self, taxonomy: Taxonomy | None = None) -> None:
        self.tax = taxonomy or get_taxonomy()
        self.nlp = spacy.blank("en")
        self.nlp.add_pipe("sentencizer")
        self.lower = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        self.exact = PhraseMatcher(self.nlp.vocab, attr="ORTH")
        for s in self.tax.skills:
            forms = list(s.aliases) + ([] if s.exact else [s.name])
            if forms:
                self.lower.add(s.name, [self.nlp.make_doc(f) for f in dict.fromkeys(forms)])
            if s.exact:
                self.exact.add(s.name, [self.nlp.make_doc(e) for e in s.exact])

    def _mentions(self, line: str) -> list[str]:
        doc = self.nlp(line)
        spans = []
        for mid, start, end in self.lower(doc):
            spans.append(_label(doc, start, end, mid))
        for mid, start, end in self.exact(doc):
            span = _label(doc, start, end, mid)
            if span.label_ in AMBIGUOUS_EXACT and end - start == 1:
                tok = doc[start]
                prev = doc[start - 1] if start > 0 else None
                if tok.is_sent_start or prev is None or prev.text in {".", "!", "?", ":", "\n"}:
                    continue
                if span.label_ == "R" and end < len(doc) and doc[end].text in {"&", "-", "'s"}:
                    continue
            spans.append(span)
        return [sp.label_ for sp in filter_spans(spans)]

    def extract(self, text: str, tags: list[str] | None = None) -> list[Extracted]:
        found: dict[str, bool] = {}
        section_preferred = False
        for raw_line in (text or "").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            head = line.lstrip("#*• -").strip()
            if len(head) < 60 and PREFERRED_HEADER.match(head):
                section_preferred = True
            elif len(head) < 60 and REQUIRED_HEADER.match(head):
                section_preferred = False
            preferred = section_preferred or bool(PREFERRED_INLINE.search(line))
            for skill in self._mentions(line):
                found[skill] = found.get(skill, False) or not preferred
        for tag in tags or []:
            canon = self.tax.canonical(tag)
            if canon:
                found[canon] = True
        return [Extracted(s, req, 1.0, self.method) for s, req in found.items()]


def _label(doc, start: int, end: int, match_id: int):  # type: ignore[no-untyped-def]
    from spacy.tokens import Span

    return Span(doc, start, end, label=match_id)


LIST_SPLIT = re.compile(r"\s*(?:,|/|;|\||\band\b|\bor\b|•|·)\s*")
CANDIDATE_OK = re.compile(r"^[A-Za-z][\w.+#\- ]{1,30}$")
STOP = {
    "experience",
    "knowledge",
    "skills",
    "strong",
    "years",
    "ability",
    "team",
    "work",
    "working",
    "and",
    "or",
    "with",
    "the",
    "a",
    "an",
    "of",
    "in",
    "to",
    "for",
    "on",
    "etc",
    "including",
    "tools",
    "technologies",
    "frameworks",
    "languages",
    "understanding",
    "familiarity",
    "using",
    "remote",
    "senior",
    "junior",
    "full",
    "time",
    "role",
    "company",
    "you",
    "we",
    "our",
}


def candidate_phrases(text: str, tags: list[str] | None = None) -> list[str]:
    """Short phrases from list-like contexts, where skills cluster."""
    cands: list[str] = list(tags or [])
    for line in (text or "").splitlines():
        if ":" in line[:40]:
            line = line.split(":", 1)[1]  # drop "Stack:" / "Tech:" style prefixes
        if line.count(",") + line.count("/") < 2 and not PREFERRED_INLINE.search(line):
            continue
        for part in LIST_SPLIT.split(line):
            part = re.sub(
                r"^(experience|proficiency|knowledge|familiarity) (with|in|of)\s+",
                "",
                part.strip(" .:()[]"),
                flags=re.I,
            )
            words = part.split()
            if 1 <= len(words) <= 3 and CANDIDATE_OK.match(part) and part.lower() not in STOP:
                cands.append(part)
    return list(dict.fromkeys(cands))


class Linker:
    """Links candidate phrases to taxonomy skills (embedding backend if available)."""

    def __init__(
        self,
        taxonomy: Taxonomy | None = None,
        use_embeddings: bool = True,
        embed_threshold: float = 0.82,
        fuzzy_threshold: float = 88.0,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ) -> None:
        self.tax = taxonomy or get_taxonomy()
        self.forms: list[str] = []
        self.form_skill: list[str] = []
        for s in self.tax.skills:
            for f in s.surface_forms:
                self.forms.append(f)
                self.form_skill.append(s.name)
        self.embed_threshold, self.fuzzy_threshold = embed_threshold, fuzzy_threshold
        self.model = None
        if use_embeddings:
            self.model = load_sentence_model(model_name)
        self.backend = "embedding" if self.model is not None else "fuzzy"
        self._form_vecs = None
        if self.model is not None:
            self._form_vecs = self.model.encode(
                self.forms, normalize_embeddings=True, show_progress_bar=False
            )

    def link(self, phrases: list[str]) -> list[tuple[str, float]]:
        out: list[tuple[str, float]] = []
        phrases = [p for p in phrases if not self.tax.canonical(p)]  # dictionary already has them
        if not phrases:
            return out
        if self.model is not None and self._form_vecs is not None:
            vecs = self.model.encode(phrases, normalize_embeddings=True, show_progress_bar=False)
            sims = vecs @ self._form_vecs.T
            for i in range(len(phrases)):
                j = int(sims[i].argmax())
                if sims[i, j] >= self.embed_threshold:
                    out.append((self.form_skill[j], float(sims[i, j])))
        else:
            for p in phrases:
                if len(p) < 6:
                    continue  # short strings: one typo flips meaning (java/javas, rust/trust)
                best = process.extractOne(
                    p.lower(), [f.lower() for f in self.forms], scorer=fuzz.ratio
                )
                if best and best[1] >= self.fuzzy_threshold:
                    out.append((self.form_skill[best[2]], best[1] / 100))
        return out


@lru_cache
def load_sentence_model(model_name: str):  # type: ignore[no-untyped-def]
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        log.info("sentence-transformers not installed; using fuzzy fallback where needed")
        return None
    try:
        return SentenceTransformer(model_name)
    except Exception as exc:  # e.g. offline first run
        log.warning("Could not load %s (%s); falling back", model_name, exc)
        return None


class LinkedExtractor:
    """Improved method: dictionary + linker for out-of-dictionary mentions."""

    method = "linked"

    def __init__(self, dictionary: DictionaryExtractor, linker: Linker) -> None:
        self.dictionary, self.linker = dictionary, linker

    def extract(self, text: str, tags: list[str] | None = None) -> list[Extracted]:
        base = {e.skill: e for e in self.dictionary.extract(text, tags)}
        for skill, conf in self.linker.link(candidate_phrases(text, tags)):
            if skill not in base:
                base[skill] = Extracted(skill, True, conf, self.method)
        return [Extracted(e.skill, e.required, e.confidence, self.method) for e in base.values()]
