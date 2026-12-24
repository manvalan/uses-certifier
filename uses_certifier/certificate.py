# uses-cert: stamp-file GOLD EE71-9F71-F0B3-5F79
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


# uses-cert: stamp GOLD EA63-2CCC-F4E5-1573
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
        "files": [entity_dict(m) for m in cert.modules],
    }
    _add_external_signatures(data, cert)
    data["certificate_id"] = certificate_id(data, cert.scorer.signer)
    return data


# uses-cert: stamp GOLD E201-A74D-7FD6-098E
def _add_external_signatures(data, cert):
    """List the functions with an imposed signature, when there are any:
    certificates of projects without them stay as they were."""
    found = signatures.declared(cert.entities())
    if found:
        data["external_signatures"] = found


# uses-cert: stamp GOLD 32BD-938E-94E1-2267
def certificate_id(data, signer):
    """Code of the whole certificate, valid only for this content."""
    if data.get("format", 0) < FULL_CONTENT_FORMAT:
        return _stamps_id(data, signer)
    content = {k: v for k, v in data.items() if k != "certificate_id"}
    return signer.code("certificate", json_digest(content))


# uses-cert: stamp GOLD 80F5-0A31-0D21-862E
def _stamps_id(data, signer):
    """Code of a certificate issued before FULL_CONTENT_FORMAT: binds
    only the stamps, the rules and the level."""
    stamps = [e["stamp"] for f in data["files"] for e in walk(f)]
    return signer.code("certificate", data["rules"]["digest"],
                       data["level"], *stamps)


# uses-cert: stamp GOLD 4039-7378-C1A4-E155
def walk(item):
    """An element of the certificate and all its descendants."""
    yield item
    for child in item["children"]:
        yield from walk(child)


# uses-cert: stamp GOLD 9D0A-3720-4528-EBAB
def summary(cert):
    """Element count by kind and level."""
    counts = {}
    for entity in cert.entities():
        per_kind = counts.setdefault(entity.kind, {})
        per_kind[entity.level] = per_kind.get(entity.level, 0) + 1
    return counts


# uses-cert: stamp GOLD A3F9-4CFD-143D-2D9E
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


# uses-cert: stamp GOLD E7DF-45C1-7F4D-0EAA
def write(cert, path):
    """Write the certificate to a file; return its data."""
    return save(build_for(cert, path), path)


# uses-cert: stamp GOLD 7B12-614C-4F23-382B
def build_for(cert, path):
    """Certificate structure for a file at path (root relative to it)."""
    folder = Path(path).resolve().parent
    root = Path(os.path.relpath(Path(cert.root).resolve(), folder))
    return build(cert, root.as_posix())


# uses-cert: stamp GOLD C0BA-651A-1CB6-3A27
def save(data, path):
    """Write certificate data to a file; return it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return data


# uses-cert: stamp GOLD F05F-906A-913F-CB7B
def read(path):
    """Read a certificate from a file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


# uses-cert: stamp GOLD CA77-6CED-A524-5F97
def sources_root(path, data):
    """Folder of the certified sources, from the certificate's location."""
    return Path(path).resolve().parent / data["root"]
