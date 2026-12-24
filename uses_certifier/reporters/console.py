# uses-cert: stamp-file GOLD E027-B626-2810-E523
"""Readable terminal report."""
from .. import signatures
from .common import KIND_LABELS, badge, describe, summary_rows, \
    with_violations


# uses-cert: stamp GOLD 553B-B26D-5276-90E5
def render(cert, select=with_violations):
    """Report text for the terminal."""
    out = [f"Certification of {cert.root}",
           f"Rules: {', '.join(cert.rulebook.rulesets())}", ""]
    for module in cert.modules:
        out += _module_lines(module, select)
    for relpath, reason in cert.failures.items():
        out.append(f"{badge('none')} {relpath}: cannot be analysed "
                   f"({reason})")
    out += external_signatures(cert)
    out += [""] + summary(cert)
    return "\n".join(out) + "\n"


# uses-cert: stamp GOLD 0C59-7312-66CF-25D6
def _module_lines(module, select):
    """Lines of a source file and of its elements worth showing."""
    out = [f"{badge(module.level)} {module.qualname} "
           f"(score {module.score}, stamp {module.stamp})"]
    out += [f"        - {describe(v)}" for v in module.violations]
    for entity in module.walk():
        if entity.kind != "module" and select(entity):
            out += _entity_lines(entity)
    return out


# uses-cert: stamp GOLD E87A-EE3E-2621-3FD2
def _entity_lines(entity):
    """Lines of an element with its violations."""
    head = (f"    {badge(entity.level)} {entity.kind} {entity.qualname} "
            f"l.{entity.start_line} score {entity.score} {entity.stamp}")
    return [head] + [f"        - {describe(v)}" for v in entity.violations]


# uses-cert: stamp GOLD 67E7-5E8C-5B2B-664D
def external_signatures(cert):
    """Functions with an imposed signature, exempt from signature rules."""
    found = signatures.declared(cert.entities())
    if not found:
        return []
    return ["", "External signatures (signature rules not applied):"] + [
        f"  {e['path']}:{e['line']} {e['function']} - {e['imposed_by']}, "
        f"{e['framework']}" for e in found]


# uses-cert: stamp GOLD E48C-4596-DC30-2B8A
def summary(cert):
    """Summary by kind and level, with the project level."""
    out = ["Summary:"]
    for kind, level, count in summary_rows(cert):
        out.append(f"  {KIND_LABELS[kind]:<22} "
                   f"{cert.ladder.label(level):<14} {count}")
    out.append(f"Project level: {cert.ladder.label(cert.level)}")
    return out
