# uses-cert: stamp-file GOLD EFEB-CE6D-3ED8-38F5
"""Certification of a tree of sources."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import analyzers, duplicates, evaluator, markers, signatures
from .model import NOT_CERTIFIED
from .scoring import Scorer


# uses-cert: stamp GOLD 42CB-953A-05F1-0134
@dataclass
class Certification:
    """Result of certifying a project."""

    root: str
    rulebook: object
    scorer: Scorer
    modules: list = field(default_factory=list)
    failures: dict = field(default_factory=dict)

    # uses-cert: stamp GOLD F128-F92F-C812-BEE6
    @property
    def level(self):
        """Project level: the worst of its source files."""
        levels = [m.level for m in self.modules]
        if self.failures or not levels:
            return NOT_CERTIFIED
        return self.scorer.worst(levels)

    # uses-cert: stamp GOLD 5055-0E3D-F07A-EC6E
    def entities(self):
        """Every certified element."""
        for module in self.modules:
            yield from module.walk()


# uses-cert: stamp GOLD 20D4-C97D-447C-D669
def certify(root, rulebook, config, signer):
    """Analyse, evaluate and stamp every source under root."""
    result = _empty_result(Path(root), rulebook, signer)
    for path, relpath in discover(root, config):
        _analyze_into(result, path, relpath)
    _evaluate_all(result)
    return result


# uses-cert: stamp GOLD A401-5478-0A36-69F5
def _evaluate_all(result):
    """Apply the rules and stamp every analysed source."""
    duplicates.mark(result.modules)
    for module in result.modules:
        evaluator.evaluate(module, result.rulebook.rules)
        result.scorer.score_tree(module)


# uses-cert: stamp GOLD 987D-6F66-3429-5B7A
def _empty_result(root, rulebook, signer):
    """Empty result; for a single file the root is its folder."""
    base = root.parent if root.is_file() else root
    scorer = Scorer(rulebook.certification, rulebook.digest, signer)
    return Certification(str(base), rulebook, scorer)


# uses-cert: stamp GOLD 025C-F3CD-39AE-0368
def _analyze_into(result, path, relpath):
    """Add an analysed source, or the reason it was rejected."""
    try:
        module = analyze_file(path, relpath)
    except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
        result.failures[relpath] = f"{type(exc).__name__}: {exc}"
        return
    result.modules.append(module)


# uses-cert: stamp GOLD 3A7B-D7C2-3712-9B40
def analyze_file(path, relpath):
    """Analyse a source file; line numbers refer to the real file."""
    original = Path(path).read_text(encoding="utf-8")
    module = analyzers.analyze(path, markers.strip_stamps(original), relpath)
    _to_original_lines(module, markers.line_map(original))
    signatures.attach(module, original.splitlines())
    _number_duplicate_names(module)
    return module


# uses-cert: stamp GOLD EEB8-A49B-E599-4CC1
def _number_duplicate_names(module):
    """Give repeated names (anonymous callbacks, property setters) an
    ordinal, so that each element keeps its own certificate entry."""
    seen = {}
    for entity in module.walk():
        key = (entity.kind, entity.qualname)
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            entity.qualname = f"{entity.qualname}#{seen[key]}"


# uses-cert: stamp GOLD 87DD-3351-601C-93C6
def _to_original_lines(module, numbers):
    """Turn line numbers of the stamp-free source into real ones."""
    def real(number):
        return numbers[number - 1] if 0 < number <= len(numbers) else number
    for entity in module.walk():
        entity.first_line = real(entity.first_line)
        entity.start_line = real(entity.start_line)
        entity.end_line = real(entity.end_line)


# uses-cert: stamp GOLD 3512-5736-BEA6-5D48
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


# uses-cert: stamp GOLD 6603-E7B5-DDE8-47A8
def _walk(root):
    """Every file under root, skipping hidden folders."""
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in files:
            yield Path(folder) / name
