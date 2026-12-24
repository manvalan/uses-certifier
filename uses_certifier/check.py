# uses-cert: stamp-file GOLD 84EF-F303-124E-7755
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


# uses-cert: stamp GOLD 0A64-1C53-104E-67B1
class _Checker:
    """Compares current sources with one certificate."""

    # uses-cert: stamp GOLD F6F2-8B7A-5052-A979
    def __init__(self, data, signer, policy):
        self.data = data
        self.policy = policy
        self.files = _FileCheck(data, _effective_signer(data, signer),
                                VerifyResult())

    # uses-cert: stamp GOLD D676-09C1-0026-805A
    @property
    def result(self):
        """The outcome of the check, shared with the file comparisons."""
        return self.files.result

    # uses-cert: stamp GOLD 359D-1577-D388-7647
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

    # uses-cert: stamp GOLD 6900-F40A-7C0D-795A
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

    # uses-cert: stamp GOLD 3074-3379-7A2E-FEE9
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

    # uses-cert: stamp GOLD 295E-E569-4D10-626F
    def _migrated(self, entry):
        """True when a certificate entry reached the wanted level."""
        levels = self.data["levels"]
        return migration.at_level(entry["level"],
                                  self.policy.wanted(levels), levels)

    # uses-cert: stamp GOLD 2D62-AD51-E1E5-B2BC
    def _check_coverage(self, total):
        """Report the progress of the migration against its minimum."""
        done = self.result.files_checked
        wanted = self.policy.wanted(self.data["levels"])
        self.result.notes.append(
            migration.coverage_note(done, total, self.policy, wanted))
        self.result.coverage_ok = (migration.coverage(done, total) >=
                                   self.policy.min_coverage)


# uses-cert: stamp GOLD 776A-D212-AC7E-9DAD
class _FileCheck:
    """Compares the elements of one source with its certificate entry."""

    # uses-cert: stamp GOLD DAF6-8DA3-7B0A-40A8
    def __init__(self, data, signer, result):
        self.data = data
        self.signer = signer
        self.result = result

    # uses-cert: stamp GOLD 3602-A612-5ADC-6EF5
    def compare(self, source, entry):
        """Compare the elements of one source with its certificate entry."""
        remaining = {(i["kind"], i["name"]): i for i in walk(entry)}
        for key, entity in source.elements.items():
            self._check_element(source, entity, remaining.pop(key, None))
        source.report_stray_stamps(self.result)
        self._report_missing(source.relpath, remaining)

    # uses-cert: stamp GOLD BE40-149C-9FFA-28E1
    def _report_missing(self, relpath, remaining):
        """Certified elements of a source that no longer exist."""
        self.result.problems["missing"] += [
            f"{relpath}:{name}" for _, name in remaining]

    # uses-cert: stamp GOLD 3611-0D8B-69E9-789D
    def _check_element(self, source, entity, item):
        """Compare one current element with its certificate entry."""
        if item is None:
            self.result.add("uncertified",
                            f"{source.relpath}:{entity.qualname}")
            return
        self.result.check(f"{item['path']}:{item['name']}",
                          *self._codes(entity, item))
        source.stamps.check(self.result, entity, item)

    # uses-cert: stamp GOLD 0D26-8DC5-C296-60E2
    def _codes(self, entity, item):
        """(certified, current) codes; fingerprints when there is no key."""
        if self.signer is None:
            return item["sha256"], entity.source_hash
        digest = self.data["rules"]["digest"]
        return item["stamp"], self.signer.stamp(entity, digest, item["level"])

    # uses-cert: stamp GOLD EAC9-3BAC-9E77-41DD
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

    # uses-cert: stamp GOLD 3F8C-2CA0-AF6D-0D8E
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


# uses-cert: stamp GOLD A54E-75ED-57EB-BF64
class _Source:
    """A source file: its current elements and its written stamps."""

    # uses-cert: stamp GOLD C0C5-701F-A3BF-65FC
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

    # uses-cert: stamp GOLD EA80-EE3C-C7C0-F876
    def report_stray_stamps(self, result):
        """Stamps of the source that belong to no current element."""
        self.stamps.report_stray(result, self.relpath)


# uses-cert: stamp GOLD DCC0-CFB4-409B-09C2
class _WrittenStamps:
    """Stamps written in a source, consumed as its elements are checked.

    A source without a file stamp is not stamped (the project may not
    keep stamps); a stamped source must carry the certificate's code for
    every element, and no stamp may be left over.
    """

    # uses-cert: stamp GOLD BB1C-35C9-9728-62B8
    def __init__(self, text):
        self.codes = written_stamps(text)
        self.in_use = 0 in self.codes

    # uses-cert: stamp GOLD AF00-150D-6647-2CD4
    def check(self, result, entity, item):
        """Compare the stamp written above an element with the JSON."""
        if not self.in_use or entity.synthetic:
            return
        expected = f"{item['level']} {item['stamp']}"
        result.check(f"{item['path']}:{item['name']} (inline stamp)",
                     take_stamp(self.codes, entity.stamp_line, expected),
                     expected)

    # uses-cert: stamp GOLD 3142-BD38-FFEF-989C
    def report_stray(self, result, relpath):
        """Stamps that belong to no current element."""
        if not self.in_use:
            return
        for line in sorted(self.codes):
            result.add("invalid", f"{relpath}:{line} (stray inline stamp)")


# uses-cert: stamp GOLD 60A4-40BF-A5D1-AD87
def _identities(entries):
    """What identifies external-signature declarations, line excluded."""
    return sorted((e["function"], e["imposed_by"], e["framework"])
                  for e in entries)


# uses-cert: stamp GOLD AB1D-4998-D4E7-77B2
def _effective_signer(data, signer):
    """Signer matching how the certificate was issued, or None when the
    certificate is signed and no key is available."""
    if data["signed"]:
        return signer if signer.keyed else None
    return Signer()


# uses-cert: stamp GOLD AFB0-55FF-3825-5CDB
def empty_certificate():
    """Certificate of a project that has not been certified yet."""
    data = {"format": CERTIFICATE_FORMAT, "signed": False,
            "rules": {"digest": ""}, "levels": [],
            "level": NOT_CERTIFIED, "files": [], "failures": {}}
    data["certificate_id"] = certificate_id(data, Signer())
    return data


# uses-cert: stamp GOLD 18AD-0122-7407-3DAA
def check(data, sources, signer, policy=None):
    """Check the sources against a certificate."""
    return _Checker(data, signer, policy or migration.Policy()).run(sources)
