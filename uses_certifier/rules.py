# uses-cert: stamp-file GOLD FEF7-E70F-0051-7551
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
REQUIRED = ("id", "name", "title", "scope", "metric", "operator",
            "threshold", "severity")


# uses-cert: stamp GOLD 322F-6BA3-C222-C7F7
class RulesError(Exception):
    """Missing or invalid rulesets."""


# uses-cert: stamp GOLD F409-BB74-B540-D09D
class RuleBook:
    """Active rules and level settings."""

    # uses-cert: stamp GOLD E53E-9AC3-0161-AF99
    def __init__(self, rules, certification, principles=()):
        self.rules = rules
        self.certification = certification
        self.principles = list(principles)

    # uses-cert: stamp GOLD A412-B75A-C167-B0FD
    @property
    def digest(self):
        """Fingerprint of rules and levels: changes with the yardstick."""
        data = [asdict(r) for r in self.rules]
        return json_digest({"rules": data, "cert": self.certification})

    # uses-cert: stamp GOLD 2A71-EAB5-6DD4-F3CD
    def rulesets(self):
        """Names of the rulesets the active rules come from."""
        return sorted({rule.ruleset for rule in self.rules})


# uses-cert: stamp GOLD 9471-62B0-B6AC-EB7E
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


# uses-cert: stamp GOLD 23B9-B9FB-780B-521D
def load(root, config):
    """Load the rules from root, applying the project configuration."""
    rules = []
    for file in sorted((Path(root) / "rules").glob("*.y*ml")):
        rules += _load_ruleset(file, config.rulesets)
    rules = config.apply_overrides(rules)
    certification = _read_yaml(Path(root) / "certification.yaml")
    return RuleBook([r for r in rules if r.enabled], certification,
                    load_principles(root))


# uses-cert: stamp GOLD 692A-8F9C-9BFB-A149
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


# uses-cert: stamp GOLD 4B8A-D00D-0FF6-27FB
def _load_ruleset(file, wanted):
    """Rules of a file, when its ruleset is among the requested ones."""
    data = _read_yaml(file)
    name = data.get("ruleset", file.stem)
    if wanted and name not in wanted:
        return []
    return [_make_rule(raw, name, file) for raw in data.get("rules", [])]


# uses-cert: stamp GOLD 3E51-8252-5B0C-7D54
def _make_rule(raw, ruleset, file):
    """Build a rule, checking the mandatory fields."""
    missing = [key for key in REQUIRED if key not in raw]
    if missing:
        raise RulesError(f"{file.name}: rule {raw.get('id', '?')} "
                         f"lacks {', '.join(missing)}")
    known = {k: v for k, v in raw.items() if k in RULE_FIELDS}
    return Rule(ruleset=ruleset, **known)


# uses-cert: stamp GOLD F62A-5BD6-CA01-02BF
def _read_yaml(path):
    """Read a YAML file, reporting clearly when it is missing."""
    if not path.is_file():
        raise RulesError(f"Missing file: {path}")
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
