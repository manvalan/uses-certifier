# uses-cert: stamp-file GOLD 5B48-B1A4-5C42-5049
"""Markdown report, for pull request comments and wikis."""
from ..certificate import external_signatures
from ..constants import DIGEST_PREFIX
from .common import KIND_LABELS, badge, describe, summary_rows, \
    with_violations


# uses-cert: stamp GOLD 0706-FDC5-928C-26D9
def render(cert, select=with_violations):
    """Markdown text of the report."""
    out = _header(cert) + ["", "## Source files", ""]
    for module in cert.modules:
        out += _module_section(module, select)
    out += _external_signatures(cert)
    return "\n".join(out) + "\n"


# uses-cert: stamp GOLD 2FA1-C76A-F207-3B2C
def _external_signatures(cert):
    """Section of the functions whose signature a framework imposes."""
    found = external_signatures(cert)
    if not found:
        return []
    out = ["## External signatures", "",
           "| Function | Imposed by | Framework | Waived rules |",
           "|---|---|---|---|"]
    return out + [
        f"| `{item['path']}:{item['name']}` | `{item['external_type']}` "
        f"| {item['framework']} | {', '.join(item['waived_rules'])} |"
        for item in found] + [""]


# uses-cert: stamp GOLD 1BDE-BFC3-6D58-E5C6
def _header(cert):
    """Title, project level and summary table."""
    out = ["# Code certification", "",
           f"**Project level: {cert.scorer.label(cert.level)}**", "",
           f"Rules: {', '.join(cert.rulebook.rulesets())} "
           f"(fingerprint `{cert.rulebook.digest[:DIGEST_PREFIX]}`)", "",
           "| Elements | Level | Count |", "|---|---|---|"]
    for kind, level, count in summary_rows(cert):
        out.append(f"| {KIND_LABELS[kind]} | "
                   f"{cert.scorer.label(level)} | {count} |")
    return out


# uses-cert: stamp GOLD C19A-5A97-3B4D-7EB6
def _module_section(module, select):
    """Section of a source file with the elements worth showing."""
    out = [f"### {badge(module.level).strip()} `{module.qualname}` "
           f"`{module.stamp}`", ""]
    shown = [e for e in module.walk() if select(e)]
    for entity in shown:
        out.append(f"- {badge(entity.level).strip()} {entity.kind} "
                   f"`{entity.qualname}` (line {entity.start_line}, "
                   f"score {entity.score}, `{entity.stamp}`)")
        out += [f"  - {describe(v)}" for v in entity.violations]
    return out + ([""] if shown else ["No violations.", ""])
