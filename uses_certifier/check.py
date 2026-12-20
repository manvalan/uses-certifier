# uses-cert: stamp-file GOLD 71B2-2871-C5E5-E17E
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
from . import certifier, migration
from .certificate import certificate_id, walk
from .model import NOT_CERTIFIED
from .signing import Signer
from .verify import VerifyResult, take_stamp, written_stamps


# uses-cert: stamp GOLD CDA8-C949-1CAA-1D2E
class _Checker:
    """Compares current sources with one certificate."""

    # uses-cert: stamp GOLD B1EA-F6FC-C846-A55F
    def __init__(self, data, signer, policy):
        self.data = data
        self.signer = _effective_signer(data, signer)
        self.policy = policy
        self.result = VerifyResult()

    # uses-cert: stamp GOLD D5C3-3E42-5683-5BD6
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

    # uses-cert: stamp GOLD 79EC-CF6E-E759-7FF6
    def _check_id(self):
        """Check that the certificate was not edited by hand."""
        if self.signer is None:
            self.result.notes.append(
                "signed certificate and no key: signatures not checked, "
                "fingerprints compared instead")
            return
        expected = certificate_id(self.data, self.signer)
        self.result.certificate_ok = expected == self.data["certificate_id"]

    # uses-cert: stamp GOLD C6DB-EAA7-BA7B-F5AF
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
        self._compare(_Source(path, relpath), entry)
        self._check_levels(entry)

    # uses-cert: stamp GOLD BF80-C7D9-30EA-B81B
    def _migrated(self, entry):
        """True when a certificate entry reached the wanted level."""
        levels = self.data["levels"]
        return migration.at_level(entry["level"],
                                  self.policy.wanted(levels), levels)

    # uses-cert: stamp GOLD BE60-472B-9B4A-93CB
    def _compare(self, source, entry):
        """Compare the elements of one source with its certificate entry."""
        remaining = {(i["kind"], i["name"]): i for i in walk(entry)}
        for key, entity in source.elements.items():
            self._check_element(source, entity, remaining.pop(key, None))
        source.stamps.report_stray(self.result, source.relpath)
        self.result.problems["missing"] += [
            f"{source.relpath}:{name}" for _, name in remaining]

    # uses-cert: stamp GOLD 8301-9C16-59A0-02D2
    def _check_element(self, source, entity, item):
        """Compare one current element with its certificate entry."""
        if item is None:
            self.result.add("uncertified",
                            f"{source.relpath}:{entity.qualname}")
            return
        self.result.check(f"{item['path']}:{item['name']}",
                          *self._codes(entity, item))
        source.stamps.check(self.result, entity, item)

    # uses-cert: stamp GOLD B916-B2E7-1700-9848
    def _codes(self, entity, item):
        """(certified, current) codes; fingerprints when there is no key."""
        if self.signer is None:
            return item["sha256"], entity.source_hash
        digest = self.data["rules"]["digest"]
        return item["stamp"], self.signer.stamp(entity, digest, item["level"])

    # uses-cert: stamp GOLD DF15-1581-58A4-DDA4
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

    # uses-cert: stamp GOLD D87A-DCED-5314-ADD4
    def _check_coverage(self, total):
        """Report the progress of the migration against its minimum."""
        done = self.result.files_checked
        wanted = self.policy.wanted(self.data["levels"])
        self.result.notes.append(
            migration.coverage_note(done, total, self.policy, wanted))
        self.result.coverage_ok = (migration.coverage(done, total) >=
                                   self.policy.min_coverage)


# uses-cert: stamp GOLD E497-DA49-F341-A515
class _Source:
    """A source file: its current elements and its written stamps."""

    # uses-cert: stamp GOLD AF43-68E5-A7EA-A63F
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


# uses-cert: stamp GOLD 3EB1-A07F-9B3F-C569
class _WrittenStamps:
    """Stamps written in a source, consumed as its elements are checked.

    A source without a file stamp is not stamped (the project may not
    keep stamps); a stamped source must carry the certificate's code for
    every element, and no stamp may be left over.
    """

    # uses-cert: stamp GOLD 2318-2A85-4B02-B547
    def __init__(self, text):
        self.codes = written_stamps(text)
        self.in_use = 0 in self.codes

    # uses-cert: stamp GOLD 9DC2-C410-3273-8370
    def check(self, result, entity, item):
        """Compare the stamp written above an element with the JSON."""
        if not self.in_use or entity.synthetic:
            return
        line = 0 if entity.kind == "module" else entity.first_line
        expected = f"{item['level']} {item['stamp']}"
        result.check(f"{item['path']}:{item['name']} (inline stamp)",
                     take_stamp(self.codes, line, expected), expected)

    # uses-cert: stamp GOLD E922-7238-659F-7DCD
    def report_stray(self, result, relpath):
        """Stamps that belong to no current element."""
        if not self.in_use:
            return
        for line in sorted(self.codes):
            result.add("invalid", f"{relpath}:{line} (stray inline stamp)")


# uses-cert: stamp GOLD 6545-4CE9-B141-5764
def _effective_signer(data, signer):
    """Signer matching how the certificate was issued, or None when the
    certificate is signed and no key is available."""
    if data["signed"]:
        return signer if signer.keyed else None
    return Signer()


# uses-cert: stamp GOLD 0C0D-4FE9-3D42-6E29
def empty_certificate():
    """Certificate of a project that has not been certified yet."""
    data = {"signed": False, "rules": {"digest": ""}, "levels": [],
            "level": NOT_CERTIFIED, "files": [], "failures": {}}
    data["certificate_id"] = certificate_id(data, Signer())
    return data


# uses-cert: stamp GOLD 6033-AAEC-6E9B-E82C
def check(data, sources, signer, policy=None):
    """Check the sources against a certificate."""
    return _Checker(data, signer, policy or migration.Policy()).run(sources)
