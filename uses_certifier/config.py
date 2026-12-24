# uses-cert: stamp-file GOLD 4D45-22E4-DCBE-4262
"""Configuration of the project being certified (.uses-certifier.yaml)."""
from dataclasses import dataclass, field, replace
from fnmatch import fnmatch
from pathlib import Path

import yaml

FILENAME = ".uses-certifier.yaml"
DEFAULT_EXCLUDE = [
    ".git/*", "*/.git/*", "*/node_modules/*", "node_modules/*",
    "*/__pycache__/*", "*venv/*", "build/*", "dist/*", "*.min.js",
]
STRICT, MIGRATION = "strict", "migration"
CERTIFICATE = "certification/uses-certificate.json"
AUTHORIZATIONS = "certification/authorizations.yaml"


# uses-cert: stamp GOLD D509-EB08-AE79-5CF7
class ConfigError(ValueError):
    """The project configuration is not valid."""


# uses-cert: stamp GOLD 338F-CF9E-ECF7-CA85
# uses-cert: ignore[CC-008] one field per key of .uses-certifier.yaml
@dataclass
class ProjectConfig:
    """Project choices: rulesets, exclusions, thresholds, minimum level,
    mode (strict, or migration for existing programs) and where the
    certificate and the authorizations live."""

    rulesets: list = field(default_factory=list)
    exclude: list = field(default_factory=list)
    overrides: dict = field(default_factory=dict)
    min_level: str = ""
    rules_path: str = ""
    mode: str = STRICT
    certificate: str = CERTIFICATE
    migration_min_coverage: float = 0
    authorizations: str = AUTHORIZATIONS

    # uses-cert: stamp GOLD 3259-A348-C5CC-B3DB
    def __post_init__(self):
        if self.mode not in (STRICT, MIGRATION):
            raise ConfigError(f"unknown mode {self.mode!r}: use "
                             f"{STRICT} or {MIGRATION}")

    # uses-cert: stamp GOLD FB37-1ABB-71B8-4F5C
    def certificate_path(self, root):
        """Where the project's certificate lives, under root."""
        return Path(root) / self.certificate

    # uses-cert: stamp GOLD 0094-E550-DB5D-3A7C
    def authorizations_path(self, root):
        """Where the project's authorizations live, under root."""
        return Path(root) / self.authorizations

    # uses-cert: stamp GOLD 7400-772D-D83E-06D8
    @property
    def migrating(self):
        """True while an existing program is being migrated."""
        return self.mode == MIGRATION

    # uses-cert: stamp GOLD 6B7E-A0BA-8B88-947B
    def is_excluded(self, relpath):
        """True when the relative path matches an exclusion."""
        patterns = DEFAULT_EXCLUDE + self.exclude
        return any(fnmatch(relpath, pattern) for pattern in patterns)

    # uses-cert: stamp GOLD 9FAD-EFF5-0EDF-1017
    def apply_overrides(self, rules):
        """Apply the per-id rule changes."""
        return [replace(r, **self.overrides.get(r.id, {})) for r in rules]


# uses-cert: stamp GOLD 5451-7CEA-DF8E-4CC7
def find_root(folder):
    """The nearest folder, from folder upwards, with a configuration;
    folder itself when there is none."""
    folder = Path(folder).resolve()
    for candidate in [folder, *folder.parents]:
        if (candidate / FILENAME).is_file():
            return candidate
    return folder


# uses-cert: stamp GOLD 9BB1-39EB-6BCA-C49A
def load(root, explicit=None):
    """Read the project configuration, when present."""
    path = Path(explicit) if explicit else Path(root) / FILENAME
    if not path.is_file():
        return ProjectConfig()
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    known = ProjectConfig.__dataclass_fields__
    return ProjectConfig(**{k: v for k, v in data.items() if k in known})
