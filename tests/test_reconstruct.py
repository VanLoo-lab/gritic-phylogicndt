"""Exercise Git archive reconstruction using local repositories."""

import os
import subprocess

import pytest

import reconstruct


@pytest.fixture
def pinned_clone(tmp_path, monkeypatch):
    source = tmp_path / "upstream clone"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", source, "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.org", *args],
            env=env,
        )

    source.mkdir()
    git("init", "--quiet", "--object-format=sha1", "--template=")
    tracked = source / "data.txt"
    tracked.write_text("pinned contents\n")
    git("add", "data.txt")
    git("commit", "--quiet", "-m", "Pinned upstream")
    pinned = git("rev-parse", "HEAD").decode().strip()
    expected = git("-c", "tar.umask=0022", "-c", f"core.attributesFile={os.devnull}", "archive", pinned)
    # Older protocol versions can reject a request for an unadvertised ancestor.
    tracked.write_text("newer contents\n")
    git("commit", "--quiet", "-am", "Advance upstream")
    monkeypatch.setattr(reconstruct, "UPSTREAM_COMMIT", pinned)
    return source, expected


@pytest.mark.parametrize("local_override", [True, False], ids=["local-clone", "fetch"])
def test_archive_isolates_repository_state(tmp_path, pinned_clone, monkeypatch, local_override):
    source, expected = pinned_clone
    (source / ".git/info").mkdir(exist_ok=True)
    (source / ".git/info/attributes").write_text("data.txt export-ignore\n")
    template = tmp_path / "template"
    (template / "info").mkdir(parents=True)
    (template / "info/attributes").write_text("data.txt export-ignore\n")
    monkeypatch.setenv("GIT_TEMPLATE_DIR", str(template))
    for name in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_OBJECT_DIRECTORY",
                 "GIT_INDEX_FILE", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        monkeypatch.setenv(name, str(tmp_path / "other checkout" / name))
    monkeypatch.setenv("GIT_DEFAULT_HASH", "sha256")

    if local_override:
        monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", str(source))
    else:
        monkeypatch.delenv("GRITIC_PHYLOGICNDT_UPSTREAM", raising=False)
        # Only the caller's mirror can satisfy this fetch. Keep the test offline.
        url = "https://upstream.invalid/fixture.git"
        monkeypatch.setattr(reconstruct, "UPSTREAM_URL", url)
        monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
        monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
        monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.{source.as_uri()}.insteadOf")
        monkeypatch.setenv("GIT_CONFIG_VALUE_0", url)
        monkeypatch.setenv("GIT_CONFIG_KEY_1", "protocol.version")
        monkeypatch.setenv("GIT_CONFIG_VALUE_1", "0")

    archive = tmp_path / "source.tar"
    reconstruct._archive_upstream(tmp_path, archive)
    assert archive.read_bytes() == expected


def test_relative_local_override_names_the_setting(tmp_path, monkeypatch):
    monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", "relative/upstream")
    with pytest.raises(ValueError, match="GRITIC_PHYLOGICNDT_UPSTREAM must be an absolute path"):
        reconstruct._archive_upstream(tmp_path, tmp_path / "source.tar")


@pytest.mark.parametrize("use_mirror", [True, False])
def test_upstream_failure_explains_local_mirror(tmp_path, monkeypatch, use_mirror):
    missing = tmp_path / "absent"
    if use_mirror:
        monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", str(missing))
    else:
        monkeypatch.delenv("GRITIC_PHYLOGICNDT_UPSTREAM", raising=False)
        monkeypatch.setattr(reconstruct, "UPSTREAM_URL", missing.as_uri())
    with pytest.raises(RuntimeError, match="Set GRITIC_PHYLOGICNDT_UPSTREAM") as exc:
        with reconstruct.reconstructed_source():
            pytest.fail("reconstruction unexpectedly succeeded")
    assert reconstruct.UPSTREAM_COMMIT in str(exc.value)
    assert repr(str(missing) if use_mirror else None) in str(exc.value)
