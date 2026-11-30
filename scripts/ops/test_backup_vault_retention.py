#!/usr/bin/env python3
"""Pruebas sintéticas vault 4+1 + watchdog (sin Neon ni R2 real)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backup_vault_retention import (  # noqa: E402
    LocalBackend,
    run_vault,
    sha256_file,
)
from backup_watchdog_eval import evaluate_runs  # noqa: E402


def _write_fake_age(dir_: Path, stamp: str, payload: bytes) -> Path:
    p = dir_ / f"neon_mycar_full_{stamp}.sql.age"
    p.write_bytes(payload)
    (dir_ / f"backup_evidence_{stamp}.txt").write_text(
        f"stamp={stamp}\nage_bytes={len(payload)}\nnote=synthetic\n",
        encoding="utf-8",
    )
    return p


def _ingest(vault: Path, stamp: str, payload: bytes, **kwargs):
    root = vault.parent
    src = root / f"src_{stamp}"
    src.mkdir(exist_ok=True)
    _write_fake_age(src, stamp, payload)
    return run_vault(LocalBackend(vault), src, **kwargs)


class VaultRetentionTests(unittest.TestCase):
    def test_01_first_monthly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            log = _ingest(vault, "20261102_010000", b"FIRST" + b"A" * 60)
            self.assertTrue(log["ok"])
            self.assertTrue(log["monthly_created"])
            self.assertEqual(log["monthly"], "monthly/neon_mycar_full_202611_monthly.sql.age")
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())
            self.assertTrue((vault / "monthly" / "backup_evidence_202611_monthly.txt").is_file())
            self.assertTrue((vault / "monthly" / "manifest_202611_monthly.json").is_file())
            man = json.loads((vault / "monthly" / "manifest_202611_monthly.json").read_text(encoding="utf-8"))
            self.assertEqual(man["age_sha256"], sha256_file(vault / "weekly" / "neon_mycar_full_20261102_010000.sql.age"))
            self.assertEqual(man["source_stamp"], "20261102_010000")

    def test_02_month_change_prunes_old_monthly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            _ingest(vault, "20261005_010000", b"OCT" + b"O" * 60)
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202610_monthly.sql.age").is_file())
            log = _ingest(vault, "20261102_010000", b"NOV" + b"N" * 60)
            self.assertTrue(log["ok"])
            self.assertTrue(log["monthly_created"])
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())
            self.assertFalse((vault / "monthly" / "neon_mycar_full_202610_monthly.sql.age").exists())
            self.assertFalse((vault / "monthly" / "backup_evidence_202610_monthly.txt").exists())
            self.assertFalse((vault / "monthly" / "manifest_202610_monthly.json").exists())
            self.assertEqual(log["monthly_count"], 1)

    def test_03_exact_four_weekly_plus_one_monthly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            stamps = [
                "20261101_010000",
                "20261108_010000",
                "20261115_010000",
                "20261122_010000",
                "20261129_010000",
            ]
            for i, st in enumerate(stamps):
                _ingest(vault, st, b"W" * (70 + i))
            ages = sorted((vault / "weekly").glob("*.sql.age"))
            self.assertEqual(len(ages), 4)
            self.assertNotIn("neon_mycar_full_20261101_010000.sql.age", [a.name for a in ages])
            monthlies = list((vault / "monthly").glob("*.sql.age"))
            self.assertEqual(len(monthlies), 1)
            # First of month preserved as monthly (Nov 1), even if weekly pruned
            self.assertEqual(monthlies[0].name, "neon_mycar_full_202611_monthly.sql.age")
            man = json.loads((vault / "monthly" / "manifest_202611_monthly.json").read_text(encoding="utf-8"))
            self.assertEqual(man["source_stamp"], "20261101_010000")

    def test_04_monthly_evidence_preserved_after_weekly_prune(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            _ingest(vault, "20261101_010000", b"KEEP" + b"K" * 60)
            for i, st in enumerate(["20261108_010000", "20261115_010000", "20261122_010000", "20261129_010000"]):
                _ingest(vault, st, b"X" * (80 + i))
            # Weekly of Nov 1 pruned, but monthly evidence remains
            self.assertFalse((vault / "weekly" / "neon_mycar_full_20261101_010000.sql.age").exists())
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())
            self.assertTrue((vault / "monthly" / "backup_evidence_202611_monthly.txt").is_file())
            self.assertTrue((vault / "monthly" / "manifest_202611_monthly.json").is_file())
            # Weekly evidence for Nov1 may be gone, monthly copy must remain
            self.assertIn("stamp=20261101_010000", (vault / "monthly" / "backup_evidence_202611_monthly.txt").read_text(encoding="utf-8"))

    def test_05_monthly_copy_failure_keeps_previous(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            _ingest(vault, "20261005_010000", b"OLD" + b"O" * 60)
            backend = LocalBackend(vault)
            backend.fail_copy_to = "monthly/neon_mycar_full_202611_monthly.sql.age"
            src = root / "src_fail"
            src.mkdir()
            _write_fake_age(src, "20261102_010000", b"NEW" + b"N" * 60)
            log = run_vault(backend, src)
            self.assertFalse(log["ok"])
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202610_monthly.sql.age").is_file())
            self.assertFalse((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").exists())
            # New weekly still stored
            self.assertTrue((vault / "weekly" / "neon_mycar_full_20261102_010000.sql.age").is_file())

    def test_06_sha256_integrity_fail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            backend = LocalBackend(vault)
            src = root / "src"
            src.mkdir()
            age = _write_fake_age(src, "20261130_990000", b"GOOD" + b"G" * 60)
            bad = vault / "weekly" / age.name
            bad.parent.mkdir(parents=True, exist_ok=True)
            bad.write_bytes(b"CORRUPT")
            with self.assertRaises(SystemExit) as cm:
                run_vault(backend, src)
            self.assertIn("INTEGRITY", str(cm.exception))

    def test_07_dry_run_no_deletions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            for i, st in enumerate(
                ["20261001_010000", "20261008_010000", "20261015_010000", "20261022_010000"]
            ):
                _ingest(vault, st, b"D" * (70 + i))
            before_weekly = list((vault / "weekly").glob("*.sql.age"))
            log = _ingest(vault, "20261029_010000", b"E" * 80, dry_run=True)
            self.assertTrue(log["ok"])
            self.assertEqual(log["deleted"], [])
            self.assertTrue(log["would_delete"])
            self.assertEqual(len(list((vault / "weekly").glob("*.sql.age"))), len(before_weekly) + 1)
            # Monthly del mes se puede crear en dry-run; no se borran monthlies previas
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202610_monthly.sql.age").is_file())
            # 5 weeklies siguen en disco (prune solo en would_delete)
            self.assertEqual(len(list((vault / "weekly").glob("*.sql.age"))), 5)

    def test_07b_dry_run_can_create_monthly_but_not_prune(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            _ingest(vault, "20261005_010000", b"OCT" + b"O" * 60)
            log = _ingest(vault, "20261102_010000", b"NOV" + b"N" * 60, dry_run=True)
            self.assertTrue(log["ok"])
            self.assertTrue(log["monthly_created"])
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())
            # Old monthly still present (would_delete only)
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202610_monthly.sql.age").is_file())
            self.assertEqual(log["deleted"], [])
            self.assertTrue(any("202610_monthly" in k for k in log["would_delete"]))

    def test_08_never_delete_only_copy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            log = _ingest(vault, "20261201_010000", b"ONLY" + b"Z" * 40)
            self.assertTrue(log["ok"])
            self.assertEqual(len(list((vault / "weekly").glob("*.sql.age"))), 1)
            log2 = run_vault(
                LocalBackend(vault),
                Path(td) / "src_20261201_010000",
                keep_weekly=0,
                skip_upload=True,
            )
            self.assertGreaterEqual(len(list((vault / "weekly").glob("*.sql.age"))), 1)
            self.assertTrue(log2["ok"] or "skip" in "".join(log2.get("errors", [])).lower())

    def test_12_no_secrets_in_summary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "vault"
            log = _ingest(vault, "20261130_111111", b"SAFE" + b"S" * 50)
            blob = json.dumps(log).lower()
            for needle in ("aws_", "secret", "password", "postgresql://", "age-secret"):
                self.assertNotIn(needle, blob)


class WatchdogEvalTests(unittest.TestCase):
    def test_09_schedule_ok(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)  # Monday
        runs = [
            {
                "event": "schedule",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-11-29T06:20:00Z",
                "html_url": "https://example.test/schedule-ok",
            }
        ]
        r = evaluate_runs(runs, now=now)
        self.assertTrue(r.ok)
        self.assertEqual(r.status, "schedule_ok")

    def test_10_schedule_failed_manual_success(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        runs = [
            {
                "event": "schedule",
                "status": "completed",
                "conclusion": "failure",
                "created_at": "2026-11-29T06:18:00Z",
                "html_url": "https://example.test/schedule-fail",
            },
            {
                "event": "workflow_dispatch",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-11-29T15:00:00Z",
                "html_url": "https://example.test/manual-ok",
            },
        ]
        r = evaluate_runs(runs, now=now)
        self.assertFalse(r.ok)
        self.assertEqual(r.status, "schedule_failed")
        self.assertIn("manual", r.detail.lower())
        self.assertEqual(r.manual_success_url, "https://example.test/manual-ok")

    def test_11_delayed_schedule_within_window(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        # Cron 06:17; GH starts 4h late — still inside WINDOW_AFTER=12h
        runs = [
            {
                "event": "schedule",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-11-29T10:30:00Z",
                "html_url": "https://example.test/delayed",
            }
        ]
        r = evaluate_runs(runs, now=now)
        self.assertTrue(r.ok)
        self.assertEqual(r.status, "schedule_ok")

    def test_schedule_missing_despite_manual(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        runs = [
            {
                "event": "workflow_dispatch",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-11-28T12:00:00Z",
                "html_url": "https://example.test/manual-only",
            }
        ]
        r = evaluate_runs(runs, now=now)
        self.assertFalse(r.ok)
        self.assertEqual(r.status, "schedule_missing")
        self.assertIsNotNone(r.manual_success_url)


if __name__ == "__main__":
    unittest.main()
