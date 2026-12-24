# uses-cert: stamp-file GOLD DBF1-3B04-6C16-49A8
"""JSON certificate: every element's stamp with its fingerprint.

The certificate is reproducible: the same sources, rules and key always
give byte-identical content, so it can be committed next to the code.
"""
import json
import os
from dataclasses import asdict
from pathlib import Path

from . import __version__, evaluator
from .constants import CERTIFICATE_FORMAT, FULL_CONTENT_FORMAT
from .hashing import json_digest
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 594E-55C8-E5A1-55AC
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
        "levels": [level["id"] for level in cert.scorer.levels],
        "level": cert.level,
        "summary": summary(cert),
        "failures": cert.failures,
        "external_signatures": external_signatures(cert),
        "files": [entity_dict(m) for m in cert.modules],
    }
    data["certificate_id"] = certificate_id(data, cert.scorer.signer)
    return data


# uses-cert: stamp GOLD CD46-BA94-C38E-9FCA
def certificate_id(data, signer):
    """Code of the whole certificate, valid only for this content."""
    if data.get("format", 0) < FULL_CONTENT_FORMAT:
        return _stamps_id(data, signer)
    content = {k: v for k, v in data.items() if k != "certificate_id"}
    return signer.code("certificate", json_digest(content))


# uses-cert: stamp GOLD F0F9-5B1C-4FB8-BA47
def _stamps_id(data, signer):
    """Code of a certificate issued before FULL_CONTENT_FORMAT: binds
    only the stamps, the rules and the level."""
    stamps = [e["stamp"] for f in data["files"] for e in walk(f)]
    return signer.code("certificate", data["rules"]["digest"],
                       data["level"], *stamps)


# uses-cert: stamp GOLD 522D-3ACA-CF0A-0F63
def walk(item):
    """An element of the certificate and all its descendants."""
    yield item
    for child in item["children"]:
        yield from walk(child)


# uses-cert: stamp GOLD 5DAB-DE9E-54A6-B62A
def summary(cert):
    """Element count by kind and level."""
    counts = {}
    for entity in cert.entities():
        per_kind = counts.setdefault(entity.kind, {})
        per_kind[entity.level] = per_kind.get(entity.level, 0) + 1
    return counts


# uses-cert: stamp GOLD 1A30-7B05-C26A-AE31
def external_signatures(cert):
    """Every function whose signature an external framework imposes,
    with the rules waived for it: they stay counted at every release."""
    return [_signature_dict(entity, cert.rulebook.rules)
            for entity in cert.entities() if entity.external_signature]


# uses-cert: stamp GOLD 85EC-4922-6B41-E2B2
def _signature_dict(entity, rules):
    """Certificate entry of one function with an external signature."""
    declared = entity.external_signature
    return {
        "path": entity.path, "name": entity.qualname,
        "line": entity.start_line,
        "external_type": declared.external_type,
        "framework": declared.framework,
        "waived_rules": evaluator.waived_rules(rules, entity),
    }


# uses-cert: stamp GOLD C9AC-065A-B954-22BB
def entity_dict(entity):
    """An element with children, metrics, violations and stamp."""
    return {
        "kind": entity.kind, "name": entity.qualname, "path": entity.path,
        "language": entity.language,
        "lines": [entity.first_line, entity.end_line],
        "sha256": entity.source_hash, "metrics": entity.metrics,
        "violations": [asdict(v) for v in entity.violations],
        "score": entity.score, "level": entity.level,
        "certified": entity.level != NOT_CERTIFIED, "stamp": entity.stamp,
        "children": [entity_dict(c) for c in entity.children],
    }


# uses-cert: stamp GOLD 43B8-264B-AC44-C318
def write(cert, path):
    """Write the certificate to a file; return its data."""
    return save(build_for(cert, path), path)


# uses-cert: stamp GOLD 2140-91D8-5DDD-013B
def build_for(cert, path):
    """Certificate structure for a file at path (root relative to it)."""
    folder = Path(path).resolve().parent
    root = Path(os.path.relpath(Path(cert.root).resolve(), folder))
    return build(cert, root.as_posix())


# uses-cert: stamp GOLD F982-09A3-F6EB-760A
def save(data, path):
    """Write certificate data to a file; return it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return data


# uses-cert: stamp GOLD B53F-3EF7-D31B-7BA1
def read(path):
    """Read a certificate from a file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


# uses-cert: stamp GOLD 4CB9-6409-79BC-AF46
def sources_root(path, data):
    """Folder of the certified sources, from the certificate's location."""
    return Path(path).resolve().parent / data["root"]
