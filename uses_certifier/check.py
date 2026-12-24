# uses-cert: stamp-file GOLD 12D0-145D-1BCC-759A
"""Build-time check: do the sources match their certificate?

The certificate is the JSON file and, when the project keeps them, the
stamps written in the sources: both must match the current code. The
check also needs the current rules, whose digest must equal the one the
certificate was issued with (see rules_check.py), and no network: the
certificate, the sources, the rules and, for signed certificates, the key.
Without the key the fingerprints are still compared, but the signatures
cannot be checked.

In migration mode only the files already certified at the required level
are compared with the certificate; the others are reported as legacy.
Every problem fails the build unless a person authorized it (see
authorization.py).
"""
from . import certifier, migration, signatures
from .certificate import certificate_id, walk
from .constants import CERTIFICATE_FORMAT
from .model import NOT_CERTIFIED
from .signing import Signer
from .verify import VerifyResult, take_stamp, written_stamps


# uses-cert: stamp GOLD C85D-5656-A1C1-2C23
class _Checker:
    """Compares current sources with one certificate."""

    # uses-cert: stamp GOLD D6FB-7BC8-3CF4-81DE
    def __init__(self, data, signer, policy):
        self.data = data
        self.signer = _effective_signer(data, signer)
        self.policy = policy
        self.result = VerifyResult()

    # uses-cert: stamp GOLD A06B-43A4-77F9-CF90
    def run(self, sources):
        """Check every current source and every certified file."""
        self._check_id()
        sources = list(sources)
        certified = {f["path"]: f for f in self.data["files"]}
        for path, relpath in sources:
            self._check_source(path, relpath, certified.pop(relpath, None))
        for relpath in certified:
            self.result.add("missing", relpath)
        if self.policy.migration:
            self._check_coverage(len(sources))
        return self.result

    # uses-cert: stamp GOLD E79C-1450-4E14-DEBD
    def _check_id(self):
        """Check that the certificate was not edited by hand."""
        if self.signer is None:
            self.result.notes.append(
                "signed certificate and no key: signatures not checked, "
                "fingerprints compared instead")
            return
        expected = certificate_id(self.data, self.signer)
        self.result.certificate_ok = expected == self.data["certificate_id"]

    # uses-cert: stamp GOLD 4966-1EAF-BFDD-8AB0
    def _check_source(self, path, relpath, entry):
        """Check one source; legacy code being migrated is only
        reported, not compared."""
        if entry is None:
            self.result.add("uncertified", relpath)
            return
        if self.policy.migration and not self._migrated(entry):
            self.result.add("legacy", relpath)
            return
        self.result.files_checked += 1
        source = _Source(path, relpath)
        self._compare(source, entry)
        self._check_signatures(source)
        self._check_levels(entry)

    # uses-cert: stamp GOLD ED9E-1EA5-91F3-C44E
    def _migrated(self, entry):
        """True when a certificate entry reached the wanted level."""
        levels = self.data["levels"]
        return migration.at_level(entry["level"],
                                  self.policy.wanted(levels), levels)

    # uses-cert: stamp GOLD EB01-72C7-17DC-708B
    def _compare(self, source, entry):
        """Compare the elements of one source with its certificate entry."""
        remaining = {(i["kind"], i["name"]): i for i in walk(entry)}
        for key, entity in source.elements.items():
            self._check_element(source, entity, remaining.pop(key, None))
        source.stamps.report_stray(self.result, source.relpath)
        self.result.problems["missing"] += [
            f"{source.relpath}:{name}" for _, name in remaining]

    # uses-cert: stamp GOLD B061-41E7-3D49-E133
    def _check_element(self, source, entity, item):
        """Compare one current element with its certificate entry."""
        if item is None:
            self.result.add("uncertified",
                            f"{source.relpath}:{entity.qualname}")
            return
        self.result.check(f"{item['path']}:{item['name']}",
                          *self._codes(entity, item))
        source.stamps.check(self.result, entity, item)

    # uses-cert: stamp GOLD 15D0-E60A-85E5-3D98
    def _codes(self, entity, item):
        """(certified, current) codes; fingerprints when there is no key."""
        if self.signer is None:
            return item["sha256"], entity.source_hash
        digest = self.data["rules"]["digest"]
        return item["stamp"], self.signer.stamp(entity, digest, item["level"])

    # uses-cert: stamp GOLD 0437-DA97-FADA-BC30
    def _check_signatures(self, source):
        """Flag a source whose external-signature declarations differ
        from the certified ones: they change which rules apply."""
        certified = [item for item in self.data.get("external_signatures",
                                                    [])
                     if item["path"] == source.relpath]
        current = signatures.declared(source.elements.values())
        if _identities(certified) != _identities(current):
            self.result.add("invalid", f"{source.relpath} (external "
                            "signatures changed since certification)")

    # uses-cert: stamp GOLD FC57-554B-61AB-B39E
    def _check_levels(self, entry):
        """Flag the elements of a checked file below the required level."""
        if not self.policy.min_level:
            return
        levels = self.data["levels"]
        for item in walk(entry):
            if not migration.at_level(item["level"], self.policy.min_level,
                                      levels):
                self.result.add("below_level",
                                f"{item['path']}:{item['name']} "
                                f"({item['level']})")

    # uses-cert: stamp GOLD 1A96-2265-11C1-3303
    def _check_coverage(self, total):
        """Report the progress of the migration against its minimum."""
        done = self.result.files_checked
        wanted = self.policy.wanted(self.data["levels"])
        self.result.notes.append(
            migration.coverage_note(done, total, self.policy, wanted))
        self.result.coverage_ok = (migration.coverage(done, total) >=
                                   self.policy.min_coverage)


# uses-cert: stamp GOLD 6C7D-7C9D-0224-2D44
class _Source:
    """A source file: its current elements and its written stamps."""

    # uses-cert: stamp GOLD 4AFD-4183-8E93-88F1
    def __init__(self, path, relpath):
        self.relpath = relpath
        try:
            text = path.read_text(encoding="utf-8")
            module = certifier.analyze_file(path, relpath)
        except (SyntaxError, UnicodeDecodeError, ValueError):
            text, module = "", None
        self.elements = {(e.kind, e.qualname): e
                         for e in (module.walk() if module else [])}
        self.stamps = _WrittenStamps(text)


# uses-cert: stamp GOLD 522E-6213-2AB6-2EC1
class _WrittenStamps:
    """Stamps written in a source, consumed as its elements are checked.

    A source without a file stamp is not stamped (the project may not
    keep stamps); a stamped source must carry the certificate's code for
    every element, and no stamp may be left over.
    """

    # uses-cert: stamp GOLD 2819-F84C-3C77-C271
    def __init__(self, text):
        self.codes = written_stamps(text)
        self.in_use = 0 in self.codes

    # uses-cert: stamp GOLD 8580-6624-AF67-D6D1
    def check(self, result, entity, item):
        """Compare the stamp written above an element with the JSON."""
        if not self.in_use or entity.synthetic:
            return
        line = 0 if entity.kind == "module" else entity.first_line
        expected = f"{item['level']} {item['stamp']}"
        result.check(f"{item['path']}:{item['name']} (inline stamp)",
                     take_stamp(self.codes, line, expected), expected)

    # uses-cert: stamp GOLD C02E-CD16-29C9-0B42
    def report_stray(self, result, relpath):
        """Stamps that belong to no current element."""
        if not self.in_use:
            return
        for line in sorted(self.codes):
            result.add("invalid", f"{relpath}:{line} (stray inline stamp)")


# uses-cert: stamp GOLD B631-2045-6899-FB07
def _identities(entries):
    """What identifies external-signature declarations, line excluded."""
    return sorted((e["function"], e["imposed_by"], e["framework"])
                  for e in entries)


# uses-cert: stamp GOLD 96FE-000B-7DFF-20F8
def _effective_signer(data, signer):
    """Signer matching how the certificate was issued, or None when the
    certificate is signed and no key is available."""
    if data["signed"]:
        return signer if signer.keyed else None
    return Signer()


# uses-cert: stamp GOLD AC99-E753-FE30-713B
def empty_certificate():
    """Certificate of a project that has not been certified yet."""
    data = {"format": CERTIFICATE_FORMAT, "signed": False,
            "rules": {"digest": ""}, "levels": [],
            "level": NOT_CERTIFIED, "files": [], "failures": {}}
    data["certificate_id"] = certificate_id(data, Signer())
    return data


# uses-cert: stamp GOLD 5E54-5422-B534-092E
def check(data, sources, signer, policy=None):
    """Check the sources against a certificate."""
    return _Checker(data, signer, policy or migration.Policy()).run(sources)
