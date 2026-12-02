# uses-cert: stamp-file GOLD 62B8-6BE9-28A3-6FDB
"""Local copy of the uses-rules repository, fetched on demand."""
import os
import subprocess
from pathlib import Path

REPO_URL = "https://github.com/manvalan/uses-rules"
CACHE_ENV = "USES_RULES_CACHE"


# uses-cert: stamp GOLD F1A0-0C23-04C4-5BE2
class FetchError(Exception):
    """The rules repository could not be downloaded."""


# uses-cert: stamp GOLD 9AD0-0D4C-CEFC-DB52
def cache_dir():
    """Folder of the cached rules (USES_RULES_CACHE or the user cache)."""
    if os.environ.get(CACHE_ENV):
        return Path(os.environ[CACHE_ENV])
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "uses-certifier" / "uses-rules"


# uses-cert: stamp GOLD 4E0C-F6D2-EFCA-6D97
def cached():
    """The cached rules folder, or None when it was never fetched."""
    path = cache_dir()
    return path if (path / "rules").is_dir() else None


# uses-cert: stamp GOLD ABDA-BC0F-ECC5-6AB6
def fetch(ref="main", url=None):
    """Download or update the rules at the given branch or tag."""
    path = cache_dir()
    if (path / ".git").is_dir():
        _git("-C", str(path), "fetch", "--depth", "1", "origin", ref)
        _git("-C", str(path), "checkout", "--quiet", "FETCH_HEAD")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        _git("clone", "--quiet", "--depth", "1", "--branch", ref,
             url or REPO_URL, str(path))
    return path


# uses-cert: stamp GOLD D9C4-594B-9BCB-1E24
def _git(*args):
    """Run git, turning a failure into a readable error."""
    try:
        subprocess.run(["git", *args], check=True, capture_output=True,
                       text=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FetchError(f"git {' '.join(args)} failed: {detail.strip()}")
