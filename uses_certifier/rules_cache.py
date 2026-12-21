# uses-cert: stamp-file GOLD 8E53-03B9-BA38-36EC
"""Local copy of the uses-rules repository, fetched on demand."""
import os
import re
import subprocess
from pathlib import Path

from .constants import COMMIT_SHA_PATTERN, FULL_SHA_LENGTH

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


# uses-cert: stamp GOLD 2756-60AB-F32D-30A6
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


# uses-cert: stamp GOLD CABA-8C99-74E6-C5B1
def is_commit_sha(ref):
    """True when ref is a commit SHA: 7 to 40 lowercase hex digits."""
    return re.fullmatch(COMMIT_SHA_PATTERN, ref) is not None


# uses-cert: stamp GOLD 1B8C-B06E-BCB0-DFA1
def _fetch_commit(path, sha, url):
    """Check out the commit named by a full or an abbreviated SHA."""
    _ensure_repo(path, url)
    target = _fetch_sha(path, sha)
    _git("-C", str(path), "checkout", "--quiet", target)
    _check_commit(path, sha)


# uses-cert: stamp GOLD 6267-1692-304C-3E4E
def _ensure_repo(path, url):
    """Create the cache as an empty git repository, unless it is one."""
    if (path / ".git").is_dir():
        return
    path.mkdir(parents=True, exist_ok=True)
    _git("-C", str(path), "init", "--quiet")
    _git("-C", str(path), "remote", "add", "origin", url)


# uses-cert: stamp GOLD FACC-34C8-7F33-074C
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


# uses-cert: stamp GOLD 4799-CCC8-1C8D-CE68
def _check_commit(path, sha):
    """Refuse a checkout whose commit is not the one that was asked for."""
    head = _git("-C", str(path), "rev-parse", "HEAD")
    if not head.startswith(sha):
        raise FetchError("fetched commit differs from the requested SHA")


# uses-cert: stamp GOLD EFAD-735A-505D-E1B9
def _git(*args):
    """Run git, turning a failure into a readable error."""
    try:
        result = subprocess.run(["git", *args], check=True,
                                capture_output=True, text=True)
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FetchError(f"git {' '.join(args)} failed: {detail.strip()}")
