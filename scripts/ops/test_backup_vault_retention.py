#!/usr/bin/env python3
"""Pruebas sintéticas del vault 4+1 (filesystem local; sin Neon ni R2 real)."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

# Permitir import desde el mismo directorio
sys.path.insert(0, str(Path(__file__).resolve().parent))

from backup_vault_retention import (  # noqa: E402
    LocalBackend,
    run_vault,
    sha256_file,
)


def _write_fake_age(dir_: Path, stamp: str, payload: bytes) -> Path:
    p = dir_ / f"neon_mycar_full_{stamp}.sql.age"
    p.write_bytes(payload)
    (dir_ / f"backup_evidence_{stamp}.txt").write_text(
        f"stamp={stamp}\nage_bytes={len(payload)}\nnote=synthetic\n",
        encoding="utf-8",
    )
    return p


class VaultRetentionTests(unittest.TestCase):
    def test_upload_verify_and_monthly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "src"
            vault = root / "vault"
            src.mkdir()
            age = _write_fake_age(src, "20261130_120000", b"AGE-SYNTHETIC-" + b"A" * 64)
            backend = LocalBackend(vault)
            log = run_vault(backend, src, keep_weekly=4, dry_run=False)
            self.assertTrue(log["ok"])
            self.assertIn("weekly/neon_mycar_full_20261130_120000.sql.age", "".join(log["uploaded"]))
            self.assertEqual(log["monthly"], "monthly/neon_mycar_full_202611_monthly.sql.age")
            self.assertEqual(sha256_file(age), sha256_file(vault / "weekly" / age.name))
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())

    def test_keep_four_weekly_prune_oldest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            backend = LocalBackend(vault)
            # Seed 4 weekly
            for i, stamp in enumerate(
                ["20261101_010000", "20261108_010000", "20261115_010000", "20261122_010000"]
            ):
                src = root / f"src{i}"
                src.mkdir()
                _write_fake_age(src, stamp, b"X" * (80 + i))
                run_vault(backend, src, keep_weekly=4)

            # Add 5th → should prune oldest
            src5 = root / "src5"
            src5.mkdir()
            _write_fake_age(src5, "20261129_010000", b"Y" * 90)
            log = run_vault(backend, src5, keep_weekly=4)
            self.assertTrue(log["ok"])
            ages = sorted((vault / "weekly").glob("*.sql.age"))
            self.assertEqual(len(ages), 4)
            names = [a.name for a in ages]
            self.assertNotIn("neon_mycar_full_20261101_010000.sql.age", names)
            self.assertIn("neon_mycar_full_20261129_010000.sql.age", names)
            # monthly untouched / present for November
            self.assertTrue((vault / "monthly" / "neon_mycar_full_202611_monthly.sql.age").is_file())

    def test_never_delete_only_copy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            backend = LocalBackend(vault)
            src = root / "src"
            src.mkdir()
            _write_fake_age(src, "20261201_010000", b"ONLYCOPY" + b"Z" * 40)
            log = run_vault(backend, src, keep_weekly=4)
            self.assertTrue(log["ok"])
            ages = list((vault / "weekly").glob("*.sql.age"))
            self.assertEqual(len(ages), 1)
            # Force prune attempt with keep_weekly=0 would be bad — API uses keep>=1 path
            log2 = run_vault(backend, src, keep_weekly=0, skip_upload=True, dry_run=False)
            # With keep 0, safety should refuse to leave zero
            ages2 = list((vault / "weekly").glob("*.sql.age"))
            self.assertGreaterEqual(len(ages2), 1)
            self.assertTrue(log2["ok"] or "skip prune" in "".join(log2.get("errors", [])))

    def test_dry_run_no_delete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            backend = LocalBackend(vault)
            for i, stamp in enumerate(
                ["20261001_010000", "20261008_010000", "20261015_010000", "20261022_010000"]
            ):
                src = root / f"s{i}"
                src.mkdir()
                _write_fake_age(src, stamp, b"D" * (70 + i))
                run_vault(backend, src)

            src_n = root / "sn"
            src_n.mkdir()
            _write_fake_age(src_n, "20261029_010000", b"E" * 80)
            log = run_vault(backend, src_n, keep_weekly=4, dry_run=True)
            self.assertTrue(log["ok"])
            self.assertTrue(log["would_delete"])
            self.assertEqual(log["deleted"], [])
            # Still 5 because dry-run did not prune (upload still happened)
            ages = list((vault / "weekly").glob("*.sql.age"))
            self.assertEqual(len(ages), 5)

    def test_integrity_fail_wrong_size(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            backend = LocalBackend(vault)
            src = root / "src"
            src.mkdir()
            age = _write_fake_age(src, "20261130_990000", b"GOOD" + b"G" * 60)
            # Plant corrupt object with same key before upload path uses refuse-overwrite
            bad = vault / "weekly" / age.name
            bad.parent.mkdir(parents=True, exist_ok=True)
            bad.write_bytes(b"CORRUPT")
            with self.assertRaises(SystemExit) as cm:
                run_vault(backend, src)
            self.assertIn("INTEGRITY", str(cm.exception))

    def test_no_credentials_in_summary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "src"
            vault = root / "vault"
            src.mkdir()
            _write_fake_age(src, "20261130_111111", b"SAFE" + b"S" * 50)
            log = run_vault(LocalBackend(vault), src)
            blob = json.dumps(log)
            for needle in ("AWS_", "SECRET", "PASSWORD", "age1", "postgresql"):
                self.assertNotIn(needle.lower(), blob.lower())


if __name__ == "__main__":
    unittest.main()
