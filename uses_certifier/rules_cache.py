# uses-cert: stamp-file GOLD F67A-EA38-5AB0-E4E4
"""Local copy of the uses-rules repository, fetched on demand."""
import os
import re
import subprocess
from pathlib import Path

from .constants import COMMIT_SHA_PATTERN, FULL_SHA_LENGTH

REPO_URL = "https://github.com/manvalan/uses-rules"
CACHE_ENV = "USES_RULES_CACHE"


# uses-cert: stamp GOLD B1C2-BD4F-E182-D6A4
class FetchError(Exception):
    """The rules repository could not be downloaded."""


# uses-cert: stamp GOLD C8BB-5291-59FA-7695
def cache_dir():
    """Folder of the cached rules (USES_RULES_CACHE or the user cache)."""
    if os.environ.get(CACHE_ENV):
        return Path(os.environ[CACHE_ENV])
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "uses-certifier" / "uses-rules"


# uses-cert: stamp GOLD 858A-1DA9-A31F-D361
def cached():
    """The cached rules folder, or None when it was never fetched."""
    path = cache_dir()
    return path if (path / "rules").is_dir() else None


# uses-cert: stamp GOLD 680F-F933-51B2-C3FE
def fetch(ref="main", url=None):
    """Download or update the rules at a branch, a tag or a commit SHA."""
    path = cache_dir()
    if is_commit_sha(ref):
        _fetch_commit(path, ref, url or REPO_URL)
    elif (path / ".git").is_dir():
        _git("-C", str(path), "fetch", "--depth", "1", "origin", ref)
        _git("-C", str(path), "checkout", "--quiet", "FETCH_HEAD")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        _git("clone", "--quiet", "--depth", "1", "--branch", ref,
             url or REPO_URL, str(path))
    return path


# uses-cert: stamp GOLD 8EA3-69E7-2D00-DCAF
def is_commit_sha(ref):
    """True when ref is a commit SHA: 7 to 40 lowercase hex digits."""
    return re.fullmatch(COMMIT_SHA_PATTERN, ref) is not None


# uses-cert: stamp GOLD 7B6C-0ACA-2272-2DCF
def _fetch_commit(path, sha, url):
    """Check out the commit named by a full or an abbreviated SHA."""
    _ensure_repo(path, url)
    target = _fetch_sha(path, sha)
    _git("-C", str(path), "checkout", "--quiet", target)
    _check_commit(path, sha)


# uses-cert: stamp GOLD 53CC-61B2-3709-CA4F
def _ensure_repo(path, url):
    """Create the cache as an empty git repository, unless it is one."""
    if (path / ".git").is_dir():
        return
    path.mkdir(parents=True, exist_ok=True)
    _git("-C", str(path), "init", "--quiet")
    _git("-C", str(path), "remote", "add", "origin", url)


# uses-cert: stamp GOLD 0310-0D8D-67BC-FAF7
def _fetch_sha(path, sha):
    """Fetch the commit and return the name to check out."""
    repo = str(path)
    if len(sha) == FULL_SHA_LENGTH:
        _git("-C", repo, "fetch", "--quiet", "--depth", "1", "origin", sha)
        return "FETCH_HEAD"
    # An abbreviated SHA can only be resolved against the full history.
    unshallow = ["--unshallow"] if (path / ".git" / "shallow").is_file() else []
    _git("-C", repo, "fetch", "--quiet", *unshallow, "origin")
    return _git("-C", repo, "rev-parse", "--verify", "--quiet",
                sha + "^{commit}")


# uses-cert: stamp GOLD B5A4-33E9-EFDF-F02D
def _check_commit(path, sha):
    """Refuse a checkout whose commit is not the one that was asked for."""
    head = _git("-C", str(path), "rev-parse", "HEAD")
    if not head.startswith(sha):
        raise FetchError("fetched commit differs from the requested SHA")


# uses-cert: stamp GOLD 7EB0-DE6E-C85D-1453
def _git(*args):
    """Run git, turning a failure into a readable error."""
    try:
        result = subprocess.run(["git", *args], check=True,
                                capture_output=True, text=True)
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FetchError(f"git {' '.join(args)} failed: {detail.strip()}")
