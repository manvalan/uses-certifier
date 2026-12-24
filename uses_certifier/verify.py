# uses-cert: stamp-file GOLD 92C5-6DEB-003B-AF0A
"""Checks that stamps written in the sources still match their code.

A stamp code depends on file path, element, code fingerprint, rules and
level: it is valid only for that exact element. Any change to the code,
a copy to another element or a hand-edited level makes it invalid.
"""
from dataclasses import dataclass, field
from pathlib import Path

from . import markers, stamper

PROBLEMS = {
    "invalid": "code changed since it was certified, or stamp tampered",
    "missing": "certified element no longer present, or stamp missing",
    "uncertified": "element not covered by the certificate",
    "below_level": "certified below the required level",
    "legacy": "file of a program being migrated, not yet at the "
              "required level",
}


# uses-cert: stamp GOLD 1F77-E47F-773D-F879
def _empty_problems():
    """One empty list per kind of problem."""
    return {kind: [] for kind in PROBLEMS}


# uses-cert: stamp GOLD 801C-E9A6-CDF8-9407
@dataclass
class VerifyResult:
    """Valid stamps and the problems found, by kind."""

    valid: int = 0
    problems: dict = field(default_factory=_empty_problems)
    certificate_ok: bool = True
    coverage_ok: bool = True
    files_checked: int = 0
    notes: list = field(default_factory=list)
    authorized: list = field(default_factory=list)

    # uses-cert: stamp GOLD D095-82D7-D28D-B64E
    @property
    def ok(self):
        """True when every stamp is valid and nothing is uncovered,
        apart from the explicitly authorized problems."""
        return (self.certificate_ok and self.coverage_ok
                and not any(self.problems.values()))

    # uses-cert: stamp GOLD DAD1-F107-6367-7856
    @property
    def invalid(self):
        """Elements whose stamp does not match their code."""
        return self.problems["invalid"]

    # uses-cert: stamp GOLD A0F5-E4FD-C836-5399
    @property
    def missing(self):
        """Elements without stamp, or stamps without element."""
        return self.problems["missing"]

    # uses-cert: stamp GOLD D53C-14DF-D3C2-72DC
    def add(self, kind, name):
        """Record a problem."""
        self.problems[kind].append(name)

    # uses-cert: stamp GOLD 3A7F-9980-C3B7-E0D2
    def check(self, name, written, expected):
        """Record the comparison of a written and an expected code."""
        if written is None:
            self.add("missing", name)
        elif written != expected:
            self.add("invalid", name)
        else:
            self.valid += 1


# uses-cert: stamp GOLD 46AA-D930-8316-771A
def verify_inline(cert, root):
    """Compare the stamps written in the sources with fresh ones."""
    result = VerifyResult()
    for module in filter(stamper.keeps_stamps, cert.modules):
        text = (Path(root) / module.path).read_text(encoding="utf-8")
        _check_module(result, module, written_stamps(text))
    return result


# uses-cert: stamp GOLD DA15-EF35-2395-5A64
def _check_module(result, module, written):
    """Compare the stamps written in one source with fresh ones."""
    for entity in module.walk():
        if entity.synthetic:
            continue
        key = 0 if entity.kind == "module" else entity.first_line
        expected = f"{entity.level} {entity.stamp}"
        result.check(f"{module.path}:{entity.qualname}",
                     take_stamp(written, key, expected), expected)


# uses-cert: stamp GOLD F7DC-308E-6574-A03B
def written_stamps(text):
    """Codes written in a source, keyed by the 1-based number of the line
    they stamp (0 for the file stamp). Elements that start on the same
    line (a function and a callback inside it) share the key, so each
    key holds the list of its codes."""
    lines = text.splitlines()
    found = {}
    for index, line in enumerate(lines):
        parsed = markers.parse_stamp(line)
        if parsed:
            found.setdefault(_stamped_line(lines, index, parsed[0]), []) \
                .append(f"{parsed[1]} {parsed[2]}")
    return found


# uses-cert: stamp GOLD 0AF9-9F0C-39C5-A5F5
def take_stamp(written, line, expected):
    """Remove and return the code written for line: the expected one when
    present, else any other (to be reported as invalid), else None."""
    codes = written.get(line)
    if not codes:
        return None
    code = expected if expected in codes else codes[0]
    codes.remove(code)
    if not codes:
        del written[line]
    return code


# uses-cert: stamp GOLD 917C-1C3E-BB14-99AA
def _stamped_line(lines, index, kind):
    """Number of the line a stamp refers to (0 for the file stamp)."""
    if kind == "stamp-file":
        return 0
    return _next_code_line(lines, index) + 1


# uses-cert: stamp GOLD 5C02-9C8B-F0FB-27BD
def _next_code_line(lines, index):
    """Index of the first line after index that is not a marker."""
    index += 1
    while index < len(lines) and markers.kind(lines[index]):
        index += 1
    return index
