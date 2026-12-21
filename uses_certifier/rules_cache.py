# uses-cert: stamp-file GOLD 6C9B-7641-8CC0-D508
"""Local copy of the uses-rules repository, fetched on demand."""
import os
import re
import subprocess
from pathlib import Path

from .constants import COMMIT_SHA_PATTERN, FULL_SHA_LENGTH

REPO_URL = "https://github.com/manvalan/uses-rules"
CACHE_ENV = "USES_RULES_CACHE"


# uses-cert: stamp GOLD 2ABB-9883-04C3-8380
class FetchError(Exception):
    """The rules repository could not be downloaded."""


# uses-cert: stamp GOLD B9FE-A011-EA54-E4C9
def cache_dir():
    """Folder of the cached rules (USES_RULES_CACHE or the user cache)."""
    if os.environ.get(CACHE_ENV):
        return Path(os.environ[CACHE_ENV])
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "uses-certifier" / "uses-rules"


# uses-cert: stamp GOLD 0CBA-2481-3565-FAE8
def cached():
    """The cached rules folder, or None when it was never fetched."""
    path = cache_dir()
    return path if (path / "rules").is_dir() else None


# uses-cert: stamp GOLD D7D9-90D7-8254-B79E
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


# uses-cert: stamp GOLD 9610-BA44-CD75-2DAE
def is_commit_sha(ref):
    """True when ref is a commit SHA: 7 to 40 lowercase hex digits."""
    return re.fullmatch(COMMIT_SHA_PATTERN, ref) is not None


# uses-cert: stamp GOLD A371-A71C-F171-7A2A
def _fetch_commit(path, sha, url):
    """Check out the commit named by a full or an abbreviated SHA."""
    _ensure_repo(path, url)
    target = _fetch_sha(path, sha)
    _git("-C", str(path), "checkout", "--quiet", target)
    _check_commit(path, sha)


# uses-cert: stamp GOLD 1697-6AA1-6FEE-4584
def _ensure_repo(path, url):
    """Create the cache as an empty git repository, unless it is one."""
    if (path / ".git").is_dir():
        return
    path.mkdir(parents=True, exist_ok=True)
    _git("-C", str(path), "init", "--quiet")
    _git("-C", str(path), "remote", "add", "origin", url)


# uses-cert: stamp GOLD F51B-911E-162E-C05E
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


# uses-cert: stamp GOLD 79A8-0908-DC25-DC22
def _check_commit(path, sha):
    """Refuse a checkout whose commit is not the one that was asked for."""
    head = _git("-C", str(path), "rev-parse", "HEAD")
    if not head.startswith(sha):
        raise FetchError("fetched commit differs from the requested SHA")


# uses-cert: stamp GOLD 7DED-1FF0-8558-5BAE
def _git(*args):
    """Run git, turning a failure into a readable error."""
    try:
        result = subprocess.run(["git", *args], check=True,
                                capture_output=True, text=True)
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FetchError(f"git {' '.join(args)} failed: {detail.strip()}")
