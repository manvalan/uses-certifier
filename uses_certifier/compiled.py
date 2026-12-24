# uses-cert: stamp-file GOLD 2F18-2B11-9224-5E1B
"""Sources that the build compiles but the certificate does not cover.

The certifier looks at the files of the project folder that it supports
and that the configuration does not exclude. A build can compile more
than that: an excluded file, or one outside the folder. The CMake module
therefore lists what its targets compile, and the check reports every
source of that list which is not in the certificate.

The first line of a listing is the build folder; each of the others is a
target: the folder that defines it, a tab, its sources separated by ';'.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from .constants import COMPILED_SUFFIXES


# uses-cert: stamp GOLD 495C-6A4B-E583-8764
@dataclass(frozen=True)
class Listing:
    """The build folder and the code compiled by each target, as pairs
    (folder that defines the target, source)."""

    build: Path
    sources: tuple


# uses-cert: stamp GOLD 78B8-2412-7EC8-4BAF
def parse(text):
    """The listing written by the CMake module."""
    build, *targets = text.splitlines()
    return Listing(Path(build).resolve(),
                   tuple(pair for line in targets for pair in _pairs(line)))


# uses-cert: stamp GOLD F4BD-E947-1C62-3731
def _pairs(line):
    """(target folder, source) for the code compiled by one target."""
    folder, _, names = line.partition("\t")
    base = Path(folder).resolve()
    return [(base, (base / name).resolve()) for name in names.split(";")
            if Path(name).suffix.lower() in COMPILED_SUFFIXES]


# uses-cert: stamp GOLD 84C0-6159-E2EF-31FE
def uncovered(listing, root, certified):
    """Sorted paths, relative to root, of the sources compiled by the
    targets of the project and absent from the certified paths.

    Generated sources (in the build folder) and the targets defined
    outside the project are left out.
    """
    root = Path(root).resolve()
    known = {(root / name).resolve() for name in certified}
    found = {source for folder, source in listing.sources
             if _belongs(folder, listing.build, root)
             and not _is_generated(source, listing.build, root)}
    return sorted(Path(os.path.relpath(source, root)).as_posix()
                  for source in found - known)


# uses-cert: stamp GOLD 7A4E-8577-C2FF-3070
def _belongs(folder, build, root):
    """True for the folder of a target defined by the project itself."""
    return (folder.is_relative_to(root)
            and not _is_generated(folder, build, root))


# uses-cert: stamp GOLD C4A5-BE79-1D6B-A485
def _is_generated(path, build, root):
    """True below the build folder, unless that holds the sources too."""
    return path.is_relative_to(build) and not root.is_relative_to(build)


# uses-cert: stamp GOLD 47B6-4540-75C6-0D90
def report(result, listing_path, scope):
    """Add to a check result the compiled sources that are not covered.

    scope is the pair (root of the sources, certificate data).
    """
    listing = parse(Path(listing_path).read_text(encoding="utf-8"))
    for name in uncovered(listing, scope[0], _certified_paths(scope[1])):
        if name not in result.problems["uncertified"]:
            result.add("uncertified", name)


# uses-cert: stamp GOLD 5890-E9B9-E954-AC36
def _certified_paths(data):
    """Paths of the files in the certificate."""
    return [entry["path"] for entry in data["files"]]
