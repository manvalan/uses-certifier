# uses-cert: stamp-file GOLD F3BD-0E5B-8934-38CF
"""Loading of YAML rulesets and of the certification settings."""
import os
from dataclasses import asdict, fields
from pathlib import Path

import yaml

from . import rules_cache
from .hashing import json_digest
from .model import Rule

ENV_VAR = "USES_RULES_PATH"
RULE_FIELDS = {f.name for f in fields(Rule)}
# Optional rule fields that are left out of the digest while unset.
UNSET_IS_OMITTED = ("signature_rule",)
REQUIRED = ("id", "name", "title", "scope", "metric", "operator",
            "threshold", "severity")


# uses-cert: stamp GOLD 516E-55B0-FCFD-8BD9
class RulesError(Exception):
    """Missing or invalid rulesets."""


# uses-cert: stamp GOLD 77B8-68DC-6A03-AD2E
class RuleBook:
    """Active rules and level settings."""

    # uses-cert: stamp GOLD 0071-F12B-14C6-CE3B
    def __init__(self, rules, certification, principles=()):
        self.rules = rules
        self.certification = certification
        self.principles = list(principles)

    # uses-cert: stamp GOLD 0949-2288-F041-6AAF
    @property
    def digest(self):
        """Fingerprint of rules and levels: changes with the yardstick."""
        data = [_fingerprint(r) for r in self.rules]
        return json_digest({"rules": data, "cert": self.certification})

    # uses-cert: stamp GOLD E6A1-5796-AB82-BA10
    def rulesets(self):
        """Names of the rulesets the active rules come from."""
        return sorted({rule.ruleset for rule in self.rules})


# uses-cert: stamp GOLD FAEA-056A-5A47-845D
def _fingerprint(rule):
    """A rule as its digest sees it.

    Fields added to the rule format after the digest existed are left
    out while they are unset, so that a new certifier does not change the
    digest of rules that do not use them.
    """
    data = asdict(rule)
    for name in UNSET_IS_OMITTED:
        if not data[name]:
            del data[name]
    return data


# uses-cert: stamp GOLD DE49-9D93-AD79-5D0C
def resolve_path(explicit=None):
    """Rules folder: option, environment variable, fetched cache, or an
    error."""
    chosen = explicit or os.environ.get(ENV_VAR) or rules_cache.cached()
    if not chosen:
        raise RulesError(
            "Rules not found: run `uses-certifier fetch-rules`, or use "
            f"--rules or the {ENV_VAR} variable (a clone of "
            "manvalan/uses-rules).")
    path = Path(chosen)
    if not (path / "rules").is_dir():
        raise RulesError(f"{path} has no rules/ folder")
    return path


# uses-cert: stamp GOLD 5388-674F-8824-DB37
def load(root, config):
    """Load the rules from root, applying the project configuration."""
    rules = []
    for file in sorted((Path(root) / "rules").glob("*.y*ml")):
        rules += _load_ruleset(file, config.rulesets)
    rules = config.apply_overrides(rules)
    certification = _read_yaml(Path(root) / "certification.yaml")
    return RuleBook([r for r in rules if r.enabled], certification,
                    load_principles(root))


# uses-cert: stamp GOLD 2939-2B88-28BC-65FE
def load_principles(root):
    """Design principles of every file in principles/ (may be none).

    They are guidance for people and agents: they are not measured and
    do not take part in the rules fingerprint.
    """
    found = []
    for file in sorted((Path(root) / "principles").glob("*.y*ml")):
        data = _read_yaml(file)
        labels = data.get("categories", {})
        for item in data.get("principles", []):
            item["category_title"] = labels.get(item.get("category"), "")
            found.append(item)
    return found


# uses-cert: stamp GOLD 40B1-FA62-2CF0-DEA6
def _load_ruleset(file, wanted):
    """Rules of a file, when its ruleset is among the requested ones."""
    data = _read_yaml(file)
    name = data.get("ruleset", file.stem)
    if wanted and name not in wanted:
        return []
    return [_make_rule(raw, name, file) for raw in data.get("rules", [])]


# uses-cert: stamp GOLD B3E1-5E47-DFE7-490F
def _make_rule(raw, ruleset, file):
    """Build a rule, checking the mandatory fields."""
    missing = [key for key in REQUIRED if key not in raw]
    if missing:
        raise RulesError(f"{file.name}: rule {raw.get('id', '?')} "
                         f"lacks {', '.join(missing)}")
    known = {k: v for k, v in raw.items() if k in RULE_FIELDS}
    return Rule(ruleset=ruleset, **known)


# uses-cert: stamp GOLD 0CD9-706F-1596-543A
def _read_yaml(path):
    """Read a YAML file, reporting clearly when it is missing."""
    if not path.is_file():
        raise RulesError(f"Missing file: {path}")
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
