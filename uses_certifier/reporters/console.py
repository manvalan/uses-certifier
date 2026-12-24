# uses-cert: stamp-file GOLD C7E6-5248-DFCB-B73B
"""Readable terminal report."""
from .. import signatures
from .common import KIND_LABELS, badge, describe, summary_rows, \
    with_violations


# uses-cert: stamp GOLD 795C-87F6-7605-2795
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


# uses-cert: stamp GOLD D98E-CA97-8263-FC41
def _module_lines(module, select):
    """Lines of a source file and of its elements worth showing."""
    out = [f"{badge(module.level)} {module.qualname} "
           f"(score {module.score}, stamp {module.stamp})"]
    out += [f"        - {describe(v)}" for v in module.violations]
    for entity in module.walk():
        if entity.kind != "module" and select(entity):
            out += _entity_lines(entity)
    return out


# uses-cert: stamp GOLD 9268-733A-D9C7-1DE5
def _entity_lines(entity):
    """Lines of an element with its violations."""
    head = (f"    {badge(entity.level)} {entity.kind} {entity.qualname} "
            f"l.{entity.start_line} score {entity.score} {entity.stamp}")
    return [head] + [f"        - {describe(v)}" for v in entity.violations]


# uses-cert: stamp GOLD 7E45-D468-3F6C-74AE
def external_signatures(cert):
    """Functions with an imposed signature, exempt from signature rules."""
    found = signatures.declared(cert.entities())
    if not found:
        return []
    return ["", "External signatures (signature rules not applied):"] + [
        f"  {e['path']}:{e['line']} {e['function']} - {e['imposed_by']}, "
        f"{e['framework']}" for e in found]


# uses-cert: stamp GOLD 977D-7EC5-0415-CD4F
def summary(cert):
    """Summary by kind and level, with the project level."""
    out = ["Summary:"]
    for kind, level, count in summary_rows(cert):
        out.append(f"  {KIND_LABELS[kind]:<22} "
                   f"{cert.ladder.label(level):<14} {count}")
    out.append(f"Project level: {cert.ladder.label(cert.level)}")
    return out
