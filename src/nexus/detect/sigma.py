"""Sigma rule loading and ATT&CK-technique indexing.

Loads the multi-document YAML rule packs in ``fixtures/sigma_rules`` (or a
configured ``sigma_rules_dir``) and indexes them by rule id and by the
ATT&CK technique each rule's ``tags`` reference (``attack.t1558.003`` ->
``T1558.003``). ``pySigma`` is used, when installed, to validate/convert
rules to a real backend query language (Elasticsearch/OpenSearch Lucene,
Splunk SPL, etc.) via ``convert_rule_to_query``; the loader itself only
needs PyYAML so the rest of the pipeline works without the optional
``[sigma]`` extra installed.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

from nexus.config import FIXTURES_DIR

SIGMA_RULES_DIR = FIXTURES_DIR / "sigma_rules"
_ATTACK_TAG_RE = re.compile(r"attack\.t(\d{4})(?:\.(\d{3}))?", re.IGNORECASE)


def _tag_to_technique_id(tag: str) -> str | None:
    match = _ATTACK_TAG_RE.match(tag)
    if not match:
        return None
    base, sub = match.groups()
    return f"T{base}.{sub}" if sub else f"T{base}"


@lru_cache
def load_rules(rules_dir: Path | None = None) -> dict[str, dict]:
    """Load every Sigma rule document across all YAML files, keyed by rule id."""
    directory = rules_dir or SIGMA_RULES_DIR
    rules: dict[str, dict] = {}
    if not directory.exists():
        return rules
    for path in sorted(directory.glob("*.yml")):
        for doc in yaml.safe_load_all(path.read_text()):
            if not doc or "id" not in doc:
                continue
            doc["_source_file"] = path.name
            rules[doc["id"]] = doc
    return rules


@lru_cache
def technique_to_rule_ids() -> dict[str, list[str]]:
    """Reverse index: technique_id -> rule ids tagged with it."""
    index: dict[str, list[str]] = {}
    for rule_id, rule in load_rules().items():
        for tag in rule.get("tags", []):
            technique_id = _tag_to_technique_id(tag)
            if technique_id:
                index.setdefault(technique_id, []).append(rule_id)
    return index


def get_rule(rule_id: str) -> dict | None:
    return load_rules().get(rule_id)


def convert_rule_to_query(rule_id: str, backend: str = "elasticsearch") -> str | None:
    """Convert a Sigma rule to a real backend query via pySigma, if installed.

    Optional — requires the ``[sigma]`` extra. Returns None if pySigma is not
    available or the rule can't be parsed (e.g. it uses a synthetic
    correlation/aggregation condition not expressible as a single Sigma rule,
    as a couple of the bundled detection rules deliberately do, to illustrate
    cases that need a SIEM-native correlation search rather than raw Sigma).
    """
    rule = get_rule(rule_id)
    if rule is None:
        return None
    try:
        from sigma.collection import SigmaCollection
    except ImportError:
        return None

    try:
        collection = SigmaCollection.from_dicts([{k: v for k, v in rule.items() if not k.startswith("_")}])
        if backend == "elasticsearch":
            from sigma.backends.elasticsearch import LuceneBackend

            return LuceneBackend().convert(collection)[0]
        if backend == "opensearch":
            from sigma.backends.opensearch import OpensearchLuceneBackend

            return OpensearchLuceneBackend().convert(collection)[0]
    except Exception:
        return None
    return None
