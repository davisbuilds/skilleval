import fcntl
import json
import os
from pathlib import Path
from urllib.parse import quote

import pytest

from skilleval import cli, store_index
from skilleval.errors import SkillEvalError
from skilleval.storage import initialize
from skilleval.store_index import retire, store_status


def manifest(directory: Path, **fields: object) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "experiment.json").write_text(json.dumps({"schema_version": 1, **fields}))


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    root = home / "Application Support/store"
    initialize(root)
    study = root / "experiments/study-a"
    manifest(
        study,
        **{"class": "study", "purpose": "write-spec ON/OFF", "entry": "report.json"},
        depends_on=["captures/cap-1"],
    )
    (study / "report.json").write_text(
        json.dumps(
            {
                "image": str(root / "images/img-1/image.tar"),
                "old": str(home / "Dev/.worktrees/old-x/.local/runs/plan.json"),
            }
        )
    )
    manifest(root / "experiments/scratch-b", **{"class": "scratch", "purpose": "probe"})
    (root / "experiments/scratch-b/events.jsonl").write_text(
        json.dumps({"uri": "file://" + str(root / "captures/cap-1").replace(" ", "%20")})
    )
    (root / "experiments/scratch-b/log.txt").write_text("nothing shared\n")
    (root / "experiments/loose-c").mkdir()
    (root / "experiments/loose-c/run.json").write_text("{}")
    (root / "captures/cap-1").mkdir()
    (root / "captures/cap-1/manifest.json").write_text("{}")
    (root / "images/img-1").mkdir()
    (root / "images/img-1/image.tar").write_bytes(b"\0" * 64)
    (root / "images/img-orphan").mkdir()
    (root / "images/img-orphan/image.tar").write_bytes(
        b"\0binary " + str(root / "images/img-1").encode()
    )
    retired = json.dumps({"was": str(root / "images/img-orphan")})
    (root / "audits/old-receipt.json").write_text(retired)
    return root


def entry(report: dict, name: str) -> dict:
    return next(item for item in report["entries"] if item["entry"] == name)


def test_status_reports_classes_consumers_and_outside_locators(store: Path) -> None:
    report = store_status(store)
    assert report["status"] == "ok"
    study = entry(report, "experiments/study-a")
    assert (study["class"], study["purpose"], study["entry_report"]) == (
        "study",
        "write-spec ON/OFF",
        "report.json",
    )
    assert study["files"] == 2 and study["bytes"] > 0
    assert entry(report, "experiments/scratch-b")["class"] == "scratch"
    assert entry(report, "experiments/loose-c")["class"] is None
    assert entry(report, "captures/cap-1")["referenced_by"] == [
        "experiments/scratch-b",
        "experiments/study-a",
    ]
    assert entry(report, "images/img-1")["referenced_by"] == ["experiments/study-a"]
    assert entry(report, "images/img-orphan")["referenced_by"] == []
    assert {"entry": "experiments/loose-c", "issue": "unindexed"} in report["issues"]
    assert report["external_locators"] == [
        {
            "prefix": str(Path.home() / "Dev/.worktrees/old-x"),
            "exists": False,
            "referenced_by": ["experiments/study-a"],
        }
    ]
    assert report["skipped_binary_files"] == 2


def test_status_finds_references_across_read_chunks(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(store_index, "CHUNK_BYTES", 16)
    (store / "experiments/scratch-b/log.txt").write_text(
        "x" * 13 + str(store / "images/img-orphan/image.tar") + "\n"
    )
    assert entry(store_status(store), "images/img-orphan")["referenced_by"] == [
        "experiments/scratch-b"
    ]


def test_invalid_manifests_are_reported_not_trusted(store: Path) -> None:
    (store / "experiments/loose-c/experiment.json").write_text(
        json.dumps({"schema_version": 1, "class": "keeper"})
    )
    report = store_status(store)
    assert entry(report, "experiments/loose-c")["class"] is None
    assert {"entry": "experiments/loose-c", "issue": "invalid-manifest"} in report["issues"]


def test_retire_refuses_referenced_entries_and_previews_by_default(store: Path) -> None:
    blocked = retire("images/img-1", "superseded", root=store)
    assert blocked["status"] == "blocked"
    assert blocked["referenced_by"] == ["experiments/study-a"]
    preview = retire("experiments/scratch-b", "probe finished", root=store)
    assert preview["status"] == "eligible"
    assert preview["applied"] is False
    assert (store / "experiments/scratch-b/log.txt").exists()
    assert not (store / "audits/retirements.jsonl").exists()


def test_retire_apply_deletes_and_appends_receipt(store: Path) -> None:
    result = retire("experiments/study-a", "pilot superseded by v2", apply=True, root=store)
    assert result["status"] == "retired"
    assert not (store / "experiments/study-a").exists()
    lines = [json.loads(line) for line in (store / "audits/retirements.jsonl").open()]
    assert [line["status"] for line in lines] == ["retiring", "retired"]
    receipt = lines[1]
    assert {k: receipt[k] for k in ("entry", "class", "purpose", "reason", "files")} == {
        "entry": "experiments/study-a",
        "class": "study",
        "purpose": "write-spec ON/OFF",
        "reason": "pilot superseded by v2",
        "files": 2,
    }
    assert receipt["bytes"] > 0 and receipt["host"] and receipt["retired_at"]
    assert receipt["external_prefixes"] == [str(Path.home() / "Dev/.worktrees/old-x")]
    assert retire("images/img-1", "no consumers left", root=store)["status"] == "eligible"
    retire("experiments/scratch-b", "done", apply=True, root=store)
    assert len((store / "audits/retirements.jsonl").read_text().splitlines()) == 4


def test_retire_refuses_a_running_study(store: Path) -> None:
    run = store / "experiments/scratch-b/study"
    run.mkdir()
    descriptor = os.open(run / ".study.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = retire("experiments/scratch-b", "done", apply=True, root=store)
    finally:
        os.close(descriptor)
    assert (result["status"], result["running"]) == ("blocked", ["study/.study.lock"])
    assert run.exists()
    assert retire("experiments/scratch-b", "done", apply=True, root=store)["status"] == "retired"


@pytest.mark.parametrize(
    "target",
    ["audits/old-receipt.json", "experiments", "experiments/../images", "experiments/missing"],
)
def test_retire_targets_one_existing_entry(store: Path, target: str) -> None:
    with pytest.raises(SkillEvalError):
        retire(target, "x", apply=True, root=store)


def test_retire_requires_a_reason_and_refuses_symlinks(store: Path, tmp_path: Path) -> None:
    with pytest.raises(SkillEvalError, match="reason"):
        retire("experiments/scratch-b", "  ", root=store)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep").write_text("keep")
    (store / "experiments/linked").symlink_to(outside, target_is_directory=True)
    with pytest.raises(SkillEvalError):
        retire("experiments/linked", "x", apply=True, root=store)
    assert (outside / "keep").exists()


def test_cli_status_and_retire(store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["storage", "status", "--root", str(store)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "ok"
    blocked = ["storage", "retire", "images/img-1", "--reason", "x", "--root", str(store)]
    assert cli.main(blocked) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "blocked"
    applied = ["storage", "retire", "experiments/scratch-b", "--reason", "done"]
    assert cli.main([*applied, "--apply", "--root", str(store)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "retired"
    assert not (store / "experiments/scratch-b").exists()


def test_retire_waits_for_vm_recovery(store: Path) -> None:
    ticket = store / "experiments/scratch-b/native/recovery.json"
    ticket.parent.mkdir()
    record = {
        "kind": "skilleval-lifecycle-recovery",
        "cleanup_complete": False,
        "runtime_home_removed": False,
        "runtime_home": str(store.parent / "vm-home"),
    }
    ticket.write_text(json.dumps(record))
    result = retire("experiments/scratch-b", "done", apply=True, root=store)
    assert (result["status"], result["unrecovered"]) == ("blocked", ["native/recovery.json"])
    ticket.write_text(json.dumps(record | {"cleanup_complete": True, "runtime_home_removed": True}))
    (store.parent / "vm-home").mkdir()
    assert retire("experiments/scratch-b", "done", root=store)["status"] == "blocked"
    (store.parent / "vm-home").rmdir()
    assert retire("experiments/scratch-b", "done", root=store)["status"] == "eligible"


def test_unreadable_consumer_directories_block_retirement(store: Path) -> None:
    hidden = store / "experiments/study-a/hidden"
    hidden.mkdir()
    (hidden / "ref.txt").write_text(str(store / "images/img-orphan"))
    hidden.chmod(0)
    try:
        report = store_status(store)
        result = retire("images/img-orphan", "unused", apply=True, root=store)
    finally:
        hidden.chmod(0o700)
    assert report["unreadable_files"] == ["experiments/study-a/hidden"]
    assert (result["status"], result["unreadable"]) == (
        "blocked",
        ["experiments/study-a/hidden"],
    )
    assert (store / "images/img-orphan").exists()


def test_json_escaped_non_ascii_store_paths_are_consumers(tmp_path: Path) -> None:
    root = tmp_path / "rené store"
    initialize(root)
    (root / "captures/cap-1").mkdir()
    manifest(root / "experiments/run", **{"class": "study", "purpose": "x"})
    (root / "experiments/run/report.json").write_text(
        json.dumps({"capture": str(root / "captures/cap-1")}, ensure_ascii=True)
    )
    assert "\\u00e9" in (root / "experiments/run/report.json").read_text()
    assert entry(store_status(root), "captures/cap-1")["referenced_by"] == ["experiments/run"]


def test_study_locks_stay_held_through_deletion(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock = store / "experiments/scratch-b/study/.study.lock"
    lock.parent.mkdir()
    lock.touch()
    observed: list[bool] = []
    real = store_index.shutil.rmtree

    def contended(path: Path, *args: object, **kwargs: object) -> None:
        descriptor = os.open(lock, os.O_RDWR)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            observed.append(False)
        except BlockingIOError:
            observed.append(True)
        finally:
            os.close(descriptor)
        real(path)

    monkeypatch.setattr(store_index.shutil, "rmtree", contended)
    assert retire("experiments/scratch-b", "done", apply=True, root=store)["status"] == "retired"
    assert observed == [True]


def test_unwritable_receipts_prevent_deletion(store: Path) -> None:
    audits = store / "audits"
    audits.chmod(0o500)
    try:
        with pytest.raises(OSError):
            retire("experiments/scratch-b", "done", apply=True, root=store)
    finally:
        audits.chmod(0o700)
    assert (store / "experiments/scratch-b/log.txt").exists()


def test_receipt_records_intent_before_outcome(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupted(path: Path, *args: object, **kwargs: object) -> None:
        raise OSError("disk went away")

    monkeypatch.setattr(store_index.shutil, "rmtree", interrupted)
    with pytest.raises(SkillEvalError, match="partial"):
        retire("experiments/scratch-b", "done", apply=True, root=store)
    lines = [json.loads(line) for line in (store / "audits" / "retirements.jsonl").open()]
    assert [line["status"] for line in lines] == ["retiring", "partial"]
    assert {line["entry"] for line in lines} == {"experiments/scratch-b"}


def test_large_recovered_tickets_do_not_block_retirement(store: Path) -> None:
    ticket = store / "experiments/scratch-b/native/recovery.json"
    ticket.parent.mkdir()
    record = {
        "kind": "skilleval-lifecycle-recovery",
        "cleanup_complete": True,
        "runtime_home_removed": True,
        "runtime_home": str(store.parent / "vm-home"),
        "inventory": "x" * (2 * 1024 * 1024),
    }
    ticket.write_text(json.dumps(record))
    result = retire("experiments/scratch-b", "done", root=store)
    assert (result["status"], result["unrecovered"]) == ("eligible", [])


def test_outside_locators_keep_spaces_in_existing_directories(store: Path) -> None:
    legacy = Path.home() / "Dev/old worktree"
    (legacy / ".local/runs").mkdir(parents=True)
    (store / "experiments/scratch-b/plan.json").write_text(
        json.dumps({"plan": str(legacy / ".local/runs/plan.json")})
    )
    (store / "experiments/scratch-b/notes.md").write_text(
        f"see {Path.home()}/Dev/gone dir is retired\n"
    )
    locators = {item["prefix"]: item["exists"] for item in store_status(store)["external_locators"]}
    assert locators[str(legacy / ".local")] is True
    assert locators[str(Path.home() / "Dev/gone")] is False
    assert not any(" is retired" in prefix for prefix in locators)


def test_outside_locators_decode_escaped_non_ascii_homes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "renée"
    monkeypatch.setenv("HOME", str(home))
    root = home / "store"
    initialize(root)
    legacy = home / "Dev/légacy dir"
    (legacy / ".local").mkdir(parents=True)
    manifest(root / "experiments/run", **{"class": "study", "purpose": "x"})
    (root / "experiments/run/plan.json").write_text(
        json.dumps({"plan": str(legacy / ".local/plan.json")}, ensure_ascii=True)
    )
    (root / "experiments/run/uri.txt").write_text(
        "file://" + quote(str(home / "Dev/elsewhere/x.json")) + "\n"
    )
    locators = {item["prefix"]: item["exists"] for item in store_status(root)["external_locators"]}
    assert locators == {str(legacy / ".local"): True, str(home / "Dev/elsewhere/x.json"): False}
