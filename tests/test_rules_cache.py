"""fetch-rules accepts a branch, a tag or a commit SHA (full or short)."""
import subprocess
from types import SimpleNamespace

import pytest

from uses_certifier import rules_cache


def _git(repo, *args):
    """Run git in repo and return its output."""
    result = subprocess.run(["git", "-C", str(repo), *args], check=True,
                            capture_output=True, text=True)
    return result.stdout.strip()


def _commit(repo, text):
    """Commit a file with the given text and return the new commit SHA."""
    (repo / "rules.txt").write_text(text, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", text)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def source(tmp_path, monkeypatch):
    """A local rules repository: two commits, a tag on the first one."""
    repo = tmp_path / "source"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    _git(repo, "config", "uploadpack.allowReachableSHA1InWant", "true")
    first = _commit(repo, "first")
    _git(repo, "tag", "v1")
    second = _commit(repo, "second")
    monkeypatch.setenv(rules_cache.CACHE_ENV, str(tmp_path / "cache"))
    return SimpleNamespace(url=str(repo), first=first, second=second)


def _head(path):
    """The commit checked out in the cache folder."""
    return _git(path, "rev-parse", "HEAD")


def test_branch_fetches_its_head(source):
    path = rules_cache.fetch("main", url=source.url)
    assert _head(path) == source.second


def test_tag_fetches_the_tagged_commit(source):
    path = rules_cache.fetch("v1", url=source.url)
    assert _head(path) == source.first


def test_full_sha_fetches_that_commit(source):
    path = rules_cache.fetch(source.first, url=source.url)
    assert _head(path) == source.first


def test_short_sha_fetches_that_commit(source):
    path = rules_cache.fetch(source.first[:7], url=source.url)
    assert _head(path) == source.first


def test_short_sha_works_after_a_shallow_branch_fetch(source):
    rules_cache.fetch("main", url=source.url)
    path = rules_cache.fetch(source.first[:7], url=source.url)
    assert _head(path) == source.first


def test_sha_moves_an_existing_cache_to_another_commit(source):
    rules_cache.fetch("main", url=source.url)
    path = rules_cache.fetch(source.first, url=source.url)
    assert _head(path) == source.first


@pytest.mark.parametrize("ref", ["0" * 40, "fedcba9"])
def test_unknown_sha_is_a_fetch_error(source, ref):
    with pytest.raises(rules_cache.FetchError):
        rules_cache.fetch(ref, url=source.url)


def test_checked_out_commit_must_match_the_sha(source):
    path = rules_cache.fetch("main", url=source.url)
    with pytest.raises(rules_cache.FetchError, match="differs"):
        rules_cache._check_commit(path, source.first)


@pytest.mark.parametrize("ref", ["a" * 40, "0123abc", "deadbeef"])
def test_hex_refs_of_valid_length_are_shas(ref):
    assert rules_cache.is_commit_sha(ref)


@pytest.mark.parametrize("ref", ["main", "v1", "facade", "cafe", "a" * 41,
                                 "xyz1234", "Abcdef1"])
def test_other_refs_are_not_shas(ref):
    assert not rules_cache.is_commit_sha(ref)
