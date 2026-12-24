# uses-cert: stamp-file GOLD 758A-B324-6FBD-2925
"""Certification of a tree of sources."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import analyzers, duplicates, evaluator, markers, signatures
from .model import NOT_CERTIFIED
from .scoring import Scorer


# uses-cert: stamp GOLD 417F-FE91-B66D-C8F4
@dataclass
class Certification:
    """Result of certifying a project."""

    root: str
    rulebook: object
    scorer: Scorer
    modules: list = field(default_factory=list)
    failures: dict = field(default_factory=dict)

    # uses-cert: stamp GOLD 9DDB-2CBF-4489-058C
    @property
    def level(self):
        """Project level: the worst of its source files."""
        levels = [m.level for m in self.modules]
        if self.failures or not levels:
            return NOT_CERTIFIED
        return self.ladder.worst(levels)

    # uses-cert: stamp GOLD BC14-268F-27B4-9565
    @property
    def ladder(self):
        """The levels the elements are certified against."""
        return self.scorer.ladder

    # uses-cert: stamp GOLD 94FE-7F84-E90F-E791
    def entities(self):
        """Every certified element."""
        for module in self.modules:
            yield from module.walk()


# uses-cert: stamp GOLD 64DA-A81C-D86B-E2CD
def certify(root, rulebook, config, signer):
    """Analyse, evaluate and stamp every source under root."""
    result = _empty_result(Path(root), rulebook, signer)
    for path, relpath in discover(root, config):
        _analyze_into(result, path, relpath)
    _evaluate_all(result)
    return result


# uses-cert: stamp GOLD DABF-18E0-5CDA-0579
def _evaluate_all(result):
    """Apply the rules and stamp every analysed source."""
    duplicates.mark(result.modules)
    for module in result.modules:
        evaluator.evaluate(module, result.rulebook.rules,
                           result.rulebook.grace)
        result.scorer.score_tree(module)


# uses-cert: stamp GOLD 6021-3757-B98D-7D34
def _empty_result(root, rulebook, signer):
    """Empty result; for a single file the root is its folder."""
    base = root.parent if root.is_file() else root
    scorer = Scorer(rulebook.certification, rulebook.digest, signer)
    return Certification(str(base), rulebook, scorer)


# uses-cert: stamp GOLD 15D8-03F9-963A-03F9
def _analyze_into(result, path, relpath):
    """Add an analysed source, or the reason it was rejected."""
    try:
        module = analyze_file(path, relpath)
    except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
        result.failures[relpath] = f"{type(exc).__name__}: {exc}"
        return
    result.modules.append(module)


# uses-cert: stamp GOLD 3FBE-B0A4-C5DF-4146
def analyze_file(path, relpath):
    """Analyse a source file; line numbers refer to the real file."""
    original = Path(path).read_text(encoding="utf-8")
    text = markers.strip_stamps(original)
    module = analyzers.analyze(path, text, relpath)
    signatures.attach(module, text.splitlines())
    _to_original_lines(module, markers.line_map(original))
    _number_duplicate_names(module)
    return module


# uses-cert: stamp GOLD F35D-1729-4E84-73A8
def _number_duplicate_names(module):
    """Give repeated names (anonymous callbacks, property setters) an
    ordinal, so that each element keeps its own certificate entry."""
    seen = {}
    for entity in module.walk():
        key = (entity.kind, entity.qualname)
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            entity.qualname = f"{entity.qualname}#{seen[key]}"


# uses-cert: stamp GOLD A8FF-EDC7-FAC2-FFF6
def _to_original_lines(module, numbers):
    """Turn line numbers of the stamp-free source into real ones."""
    def real(number):
        return numbers[number - 1] if 0 < number <= len(numbers) else number
    for entity in module.walk():
        entity.first_line = real(entity.first_line)
        entity.start_line = real(entity.start_line)
        entity.end_line = real(entity.end_line)


# uses-cert: stamp GOLD 5DA3-53BE-C69B-957D
def discover(root, config):
    """Supported sources under root, honouring exclusions."""
    root = Path(root)
    if root.is_file():
        yield root, root.name
        return
    for path in sorted(_walk(root)):
        relpath = path.relative_to(root).as_posix()
        if analyzers.is_supported(path) and not config.is_excluded(relpath):
            yield path, relpath


# uses-cert: stamp GOLD 82FD-4D3C-68B7-FDEB
def _walk(root):
    """Every file under root, skipping hidden folders."""
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in files:
            yield Path(folder) / name
