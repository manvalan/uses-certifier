# uses-cert: stamp-file GOLD 6F24-85EE-9F5D-5510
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


# uses-cert: stamp GOLD 1BB3-3DFB-ACE8-71B2
class _Checker:
    """Compares current sources with one certificate."""

    # uses-cert: stamp GOLD F9FF-4E2E-ACFC-E601
    def __init__(self, data, signer, policy):
        self.data = data
        self.policy = policy
        self.files = _FileCheck(data, _effective_signer(data, signer),
                                VerifyResult())

    # uses-cert: stamp GOLD 7220-A64B-4AAE-FC55
    @property
    def result(self):
        """The outcome of the check, shared with the file comparisons."""
        return self.files.result

    # uses-cert: stamp GOLD 2B8B-C839-E372-C348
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

    # uses-cert: stamp GOLD D8B1-65A6-49AE-5122
    def _check_id(self):
        """Check that the certificate was not edited by hand."""
        signer = self.files.signer
        if signer is None:
            self.result.notes.append(
                "signed certificate and no key: signatures not checked, "
                "fingerprints compared instead")
            return
        expected = certificate_id(self.data, signer)
        self.result.certificate_ok = expected == self.data["certificate_id"]

    # uses-cert: stamp GOLD 2EE4-2F5F-B461-2CEA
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
        self.files.compare(source, entry)
        self.files.check_signatures(source)
        self.files.check_levels(entry, self.policy.min_level)

    # uses-cert: stamp GOLD 6DF7-D9CA-8B56-DF0F
    def _migrated(self, entry):
        """True when a certificate entry reached the wanted level."""
        levels = self.data["levels"]
        return migration.at_level(entry["level"],
                                  self.policy.wanted(levels), levels)

    # uses-cert: stamp GOLD 90B7-0319-D61E-7C0C
    def _check_coverage(self, total):
        """Report the progress of the migration against its minimum."""
        done = self.result.files_checked
        wanted = self.policy.wanted(self.data["levels"])
        self.result.notes.append(
            migration.coverage_note(done, total, self.policy, wanted))
        self.result.coverage_ok = (migration.coverage(done, total) >=
                                   self.policy.min_coverage)


# uses-cert: stamp GOLD E551-055B-B54F-83FF
class _FileCheck:
    """Compares the elements of one source with its certificate entry."""

    # uses-cert: stamp GOLD 3F06-3782-E3F2-B44D
    def __init__(self, data, signer, result):
        self.data = data
        self.signer = signer
        self.result = result

    # uses-cert: stamp GOLD 680E-E6D9-B75D-155D
    def compare(self, source, entry):
        """Compare the elements of one source with its certificate entry."""
        remaining = {(i["kind"], i["name"]): i for i in walk(entry)}
        for key, entity in source.elements.items():
            self._check_element(source, entity, remaining.pop(key, None))
        source.stamps.report_stray(self.result, source.relpath)
        self.result.problems["missing"] += [
            f"{source.relpath}:{name}" for _, name in remaining]

    # uses-cert: stamp GOLD 77A9-9224-6A34-4D25
    def _check_element(self, source, entity, item):
        """Compare one current element with its certificate entry."""
        if item is None:
            self.result.add("uncertified",
                            f"{source.relpath}:{entity.qualname}")
            return
        self.result.check(f"{item['path']}:{item['name']}",
                          *self._codes(entity, item))
        source.stamps.check(self.result, entity, item)

    # uses-cert: stamp GOLD 095C-F4FE-4211-04D2
    def _codes(self, entity, item):
        """(certified, current) codes; fingerprints when there is no key."""
        if self.signer is None:
            return item["sha256"], entity.source_hash
        digest = self.data["rules"]["digest"]
        return item["stamp"], self.signer.stamp(entity, digest, item["level"])

    # uses-cert: stamp GOLD 85E4-B6D5-09B1-A51E
    def check_signatures(self, source):
        """Flag a source whose external-signature declarations differ
        from the certified ones: they change which rules apply."""
        certified = [item for item in self.data.get("external_signatures",
                                                    [])
                     if item["path"] == source.relpath]
        current = signatures.declared(source.elements.values())
        if _identities(certified) != _identities(current):
            self.result.add("invalid", f"{source.relpath} (external "
                            "signatures changed since certification)")

    # uses-cert: stamp GOLD 8959-C2A6-6E4C-BB22
    def check_levels(self, entry, min_level):
        """Flag the elements of a checked file below min_level."""
        if not min_level:
            return
        levels = self.data["levels"]
        for item in walk(entry):
            if not migration.at_level(item["level"], min_level, levels):
                self.result.add("below_level",
                                f"{item['path']}:{item['name']} "
                                f"({item['level']})")


# uses-cert: stamp GOLD EB8C-936F-D6F2-5B8D
class _Source:
    """A source file: its current elements and its written stamps."""

    # uses-cert: stamp GOLD 5BAA-533F-72D3-B639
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


# uses-cert: stamp GOLD 6920-E478-259E-D60B
class _WrittenStamps:
    """Stamps written in a source, consumed as its elements are checked.

    A source without a file stamp is not stamped (the project may not
    keep stamps); a stamped source must carry the certificate's code for
    every element, and no stamp may be left over.
    """

    # uses-cert: stamp GOLD 00BD-0D0C-B3B2-76FE
    def __init__(self, text):
        self.codes = written_stamps(text)
        self.in_use = 0 in self.codes

    # uses-cert: stamp GOLD EDD5-7CB7-1F70-5937
    def check(self, result, entity, item):
        """Compare the stamp written above an element with the JSON."""
        if not self.in_use or entity.synthetic:
            return
        line = 0 if entity.kind == "module" else entity.first_line
        expected = f"{item['level']} {item['stamp']}"
        result.check(f"{item['path']}:{item['name']} (inline stamp)",
                     take_stamp(self.codes, line, expected), expected)

    # uses-cert: stamp GOLD 07E1-2D1B-7E74-D022
    def report_stray(self, result, relpath):
        """Stamps that belong to no current element."""
        if not self.in_use:
            return
        for line in sorted(self.codes):
            result.add("invalid", f"{relpath}:{line} (stray inline stamp)")


# uses-cert: stamp GOLD B448-E67D-AFDE-76D5
def _identities(entries):
    """What identifies external-signature declarations, line excluded."""
    return sorted((e["function"], e["imposed_by"], e["framework"])
                  for e in entries)


# uses-cert: stamp GOLD 7F1D-8FDE-48A2-63FF
def _effective_signer(data, signer):
    """Signer matching how the certificate was issued, or None when the
    certificate is signed and no key is available."""
    if data["signed"]:
        return signer if signer.keyed else None
    return Signer()


# uses-cert: stamp GOLD 8E98-1C5F-0335-2E57
def empty_certificate():
    """Certificate of a project that has not been certified yet."""
    data = {"format": CERTIFICATE_FORMAT, "signed": False,
            "rules": {"digest": ""}, "levels": [],
            "level": NOT_CERTIFIED, "files": [], "failures": {}}
    data["certificate_id"] = certificate_id(data, Signer())
    return data


# uses-cert: stamp GOLD 2BC8-6663-29EA-3C3C
def check(data, sources, signer, policy=None):
    """Check the sources against a certificate."""
    return _Checker(data, signer, policy or migration.Policy()).run(sources)
