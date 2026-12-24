# uses-cert: stamp-file GOLD E73B-A44A-EBB3-64AF
"""Loading of YAML rulesets and of the certification settings."""
import os
from dataclasses import asdict, fields
from pathlib import Path

import yaml

from . import rules_cache, transition
from .hashing import json_digest
from .model import Rule

ENV_VAR = "USES_RULES_PATH"
RULE_FIELDS = {f.name for f in fields(Rule)}
REQUIRED = ("id", "name", "title", "scope", "metric", "operator",
            "threshold", "severity")


# uses-cert: stamp GOLD A68D-9E3C-99AF-C9C4
class RulesError(Exception):
    """Missing or invalid rulesets."""


# uses-cert: stamp GOLD E922-6768-A9ED-E34B
class RuleBook:
    """Active rules and level settings."""

    # uses-cert: stamp GOLD 23B2-E4B3-090F-2ECA
    def __init__(self, rules, certification, principles=()):
        self.rules = rules
        self.certification = certification
        self.principles = list(principles)
        self.grace = transition.NO_GRACE

    # uses-cert: stamp GOLD 4302-C51A-34DF-5C4C
    @property
    def digest(self):
        """Fingerprint of rules and levels: changes with the yardstick."""
        data = [_digest_fields(r) for r in self.rules]
        return json_digest({"rules": data, "cert": self.certification})

    # uses-cert: stamp GOLD B8AB-E245-DFE8-6732
    def rulesets(self):
        """Names of the rulesets the active rules come from."""
        return sorted({rule.ruleset for rule in self.rules})


# uses-cert: stamp GOLD E0A1-4D84-7989-8295
def _digest_fields(rule):
    """Fields of a rule that take part in the fingerprint. An unset
    signature_rule or transition is left out, so rulesets that do not use
    them keep the fingerprint they had before they existed."""
    data = asdict(rule)
    if not rule.signature_rule:
        del data["signature_rule"]
    if rule.transition is None:
        del data["transition"]
    else:
        data["transition"] = rule.transition.as_yaml()
    return data


# uses-cert: stamp GOLD A1F5-8636-3013-A3FE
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


# uses-cert: stamp GOLD 9EF6-CC1B-B5AA-38D8
def load(root, config):
    """Load the rules from root, applying the project configuration."""
    rules = []
    for file in sorted((Path(root) / "rules").glob("*.y*ml")):
        rules += _load_ruleset(file, config.rulesets)
    rules = config.apply_overrides(rules)
    certification = _read_yaml(Path(root) / "certification.yaml")
    return RuleBook([r for r in rules if r.enabled], certification,
                    load_principles(root))


# uses-cert: stamp GOLD 4636-5F15-9341-B500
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


# uses-cert: stamp GOLD BBBB-5FEF-F89A-60B3
def _load_ruleset(file, wanted):
    """Rules of a file, when its ruleset is among the requested ones."""
    data = _read_yaml(file)
    name = data.get("ruleset", file.stem)
    if wanted and name not in wanted:
        return []
    return [_make_rule(raw, name, file) for raw in data.get("rules", [])]


# uses-cert: stamp GOLD 109C-6068-FD09-6F7B
def _make_rule(raw, ruleset, file):
    """Build a rule, checking the mandatory fields."""
    missing = [key for key in REQUIRED if key not in raw]
    if missing:
        raise RulesError(f"{file.name}: rule {raw.get('id', '?')} "
                         f"lacks {', '.join(missing)}")
    known = {k: v for k, v in raw.items() if k in RULE_FIELDS}
    if "transition" in known:
        known["transition"] = _transition(known, file)
    return Rule(ruleset=ruleset, **known)


# uses-cert: stamp GOLD 8572-6540-A171-C78C
def _transition(known, file):
    """Grace period of a rule, or a RulesError naming the file."""
    try:
        return transition.Transition.parse(known["transition"], known["id"])
    except transition.TransitionError as exc:
        raise RulesError(f"{file.name}: {exc}") from exc


# uses-cert: stamp GOLD D408-986C-736B-08AB
def _read_yaml(path):
    """Read a YAML file, reporting clearly when it is missing."""
    if not path.is_file():
        raise RulesError(f"Missing file: {path}")
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
