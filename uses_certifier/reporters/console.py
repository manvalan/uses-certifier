# uses-cert: stamp-file GOLD 57E0-1155-CF31-6E0C
"""Readable terminal report."""
from ..certificate import external_signatures
from .common import KIND_LABELS, badge, describe, summary_rows, \
    with_violations


# uses-cert: stamp GOLD 5CC8-96CA-F59C-E0FD
def render(cert, select=with_violations):
    """Report text for the terminal."""
    out = [f"Certification of {cert.root}",
           f"Rules: {', '.join(cert.rulebook.rulesets())}", ""]
    for module in cert.modules:
        out += _module_lines(module, select)
    for relpath, reason in cert.failures.items():
        out.append(f"{badge('none')} {relpath}: cannot be analysed "
                   f"({reason})")
    out += external_signature_lines(cert)
    out += [""] + summary(cert)
    return "\n".join(out) + "\n"


# uses-cert: stamp GOLD 4F14-C983-1E15-853F
def external_signature_lines(cert):
    """Functions whose signature an external framework imposes."""
    found = external_signatures(cert)
    if not found:
        return []
    return ["", f"External signatures ({len(found)}):"] + [
        f"    {item['path']}:{item['name']} l.{item['line']} "
        f"{item['external_type']} ({item['framework']}), waives "
        f"{', '.join(item['waived_rules']) or 'no active rule'}"
        for item in found]


# uses-cert: stamp GOLD C10F-30CE-8C16-BE46
def _module_lines(module, select):
    """Lines of a source file and of its elements worth showing."""
    out = [f"{badge(module.level)} {module.qualname} "
           f"(score {module.score}, stamp {module.stamp})"]
    out += [f"        - {describe(v)}" for v in module.violations]
    for entity in module.walk():
        if entity.kind != "module" and select(entity):
            out += _entity_lines(entity)
    return out


# uses-cert: stamp GOLD CA12-4E4E-7709-5AC5
def _entity_lines(entity):
    """Lines of an element with its violations."""
    head = (f"    {badge(entity.level)} {entity.kind} {entity.qualname} "
            f"l.{entity.start_line} score {entity.score} {entity.stamp}")
    return [head] + [f"        - {describe(v)}" for v in entity.violations]


# uses-cert: stamp GOLD F1C8-B7D7-1431-C3C6
def summary(cert):
    """Summary by kind and level, with the project level."""
    out = ["Summary:"]
    for kind, level, count in summary_rows(cert):
        out.append(f"  {KIND_LABELS[kind]:<22} "
                   f"{cert.scorer.label(level):<14} {count}")
    out.append(f"Project level: {cert.scorer.label(cert.level)}")
    return out
