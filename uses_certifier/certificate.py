# uses-cert: stamp-file GOLD DCE9-BD10-5FBA-F47B
"""JSON certificate: every element's stamp with its fingerprint.

The certificate is reproducible: the same sources, rules and key always
give byte-identical content, so it can be committed next to the code.
"""
import json
import os
from dataclasses import asdict
from pathlib import Path

from . import __version__, signatures
from .constants import CERTIFICATE_FORMAT, FULL_CONTENT_FORMAT
from .hashing import json_digest
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 2072-77F8-649E-CE63
def build(cert, root="."):
    """Certificate structure, ready for JSON; root as seen from the
    certificate's folder."""
    data = {
        "format": CERTIFICATE_FORMAT,
        "certifier": {"name": "uses-certifier", "version": __version__},
        "root": root,
        "signed": cert.scorer.signer.keyed,
        "rules": {"rulesets": cert.rulebook.rulesets(),
                  "digest": cert.rulebook.digest},
        "levels": [level["id"] for level in cert.ladder.levels],
        "level": cert.level,
        "summary": summary(cert),
        "failures": cert.failures,
        "files": [entity_dict(m) for m in cert.modules],
    }
    _add_external_signatures(data, cert)
    _add_deprecated(data, cert)
    data["certificate_id"] = certificate_id(data, cert.scorer.signer)
    return data


# uses-cert: stamp GOLD 8579-8379-1B30-4B54
def _add_external_signatures(data, cert):
    """List the functions with an imposed signature, when there are any:
    certificates of projects without them stay as they were."""
    found = signatures.declared(cert.entities())
    if found:
        data["external_signatures"] = found


# uses-cert: stamp GOLD 8A46-729D-9116-CC3B
def _add_deprecated(data, cert):
    """List every violation in the grace period of its rule, when there
    are any, so that the build check fails once the period is over."""
    found = [{"path": e.path, "kind": e.kind, "name": e.qualname,
              "rule": v.rule_id, "until": v.deprecated_until}
             for e in cert.entities() for v in e.violations
             if v.deprecated_until]
    if found:
        data["deprecated"] = found


# uses-cert: stamp GOLD 6834-CAB2-942A-6407
def certificate_id(data, signer):
    """Code of the whole certificate, valid only for this content."""
    if data.get("format", 0) < FULL_CONTENT_FORMAT:
        return _stamps_id(data, signer)
    content = {k: v for k, v in data.items() if k != "certificate_id"}
    return signer.code("certificate", json_digest(content))


# uses-cert: stamp GOLD ECD3-EFB9-C84E-282A
def _stamps_id(data, signer):
    """Code of a certificate issued before FULL_CONTENT_FORMAT: binds
    only the stamps, the rules and the level."""
    stamps = [e["stamp"] for f in data["files"] for e in walk(f)]
    return signer.code("certificate", data["rules"]["digest"],
                       data["level"], *stamps)


# uses-cert: stamp GOLD ED09-4F47-83E4-E54C
def walk(item):
    """An element of the certificate and all its descendants."""
    yield item
    for child in item["children"]:
        yield from walk(child)


# uses-cert: stamp GOLD 3E53-58DA-A554-16F0
def summary(cert):
    """Element count by kind and level."""
    counts = {}
    for entity in cert.entities():
        per_kind = counts.setdefault(entity.kind, {})
        per_kind[entity.level] = per_kind.get(entity.level, 0) + 1
    return counts


# uses-cert: stamp GOLD A77F-0FEC-8CA1-7B94
def entity_dict(entity):
    """An element with children, metrics, violations and stamp."""
    return {
        "kind": entity.kind, "name": entity.qualname, "path": entity.path,
        "language": entity.language,
        "lines": [entity.first_line, entity.end_line],
        "sha256": entity.source_hash, "metrics": entity.metrics,
        "violations": [_violation_dict(v) for v in entity.violations],
        "score": entity.score, "level": entity.level,
        "certified": entity.level != NOT_CERTIFIED, "stamp": entity.stamp,
        "children": [entity_dict(c) for c in entity.children],
    }


# uses-cert: stamp GOLD 49BD-DC26-9807-536B
def _violation_dict(violation):
    """A violation; deprecated_until only when it is set, so that
    certificates without grace periods keep their content."""
    data = asdict(violation)
    if not violation.deprecated_until:
        del data["deprecated_until"]
    return data


# uses-cert: stamp GOLD 4433-7ADC-90D9-0073
def write(cert, path):
    """Write the certificate to a file; return its data."""
    return save(build_for(cert, path), path)


# uses-cert: stamp GOLD 7A30-E6D5-1013-B0DF
def build_for(cert, path):
    """Certificate structure for a file at path (root relative to it)."""
    folder = Path(path).resolve().parent
    root = Path(os.path.relpath(Path(cert.root).resolve(), folder))
    return build(cert, root.as_posix())


# uses-cert: stamp GOLD 994D-50C5-B445-3E77
def save(data, path):
    """Write certificate data to a file; return it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return data


# uses-cert: stamp GOLD A6C6-8B91-58AE-ABB2
def read(path):
    """Read a certificate from a file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


# uses-cert: stamp GOLD F5B7-8DDC-D791-F73A
def sources_root(path, data):
    """Folder of the certified sources, from the certificate's location."""
    return Path(path).resolve().parent / data["root"]
