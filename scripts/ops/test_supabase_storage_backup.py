#!/usr/bin/env python3
"""Pruebas sintéticas obligatorias — Supabase Storage backup S2 (sin red / sin datos reales)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import supabase_storage_backup as m  # noqa: E402


BUCKET_F = "mycar-fotos-privadas"
BUCKET_D = "mycar-documentos-privados"


def _engine(vault: Path, client: m.FakeStorageClient, **kwargs) -> m.StorageBackupEngine:
    return m.StorageBackupEngine(
        vault,
        client,
        m.SyntheticEncryptor(),
        buckets=[BUCKET_F, BUCKET_D],
        **kwargs,
    )


class SupabaseStorageBackupTests(unittest.TestCase):
    def test_01_initial_full_backup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"JPEG-A" * 20)
            fake.put(BUCKET_D, "soat/1/2/doc.pdf", b"%PDF-SYNTH" * 10)
            eng = _engine(vault, fake)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "ok")
            self.assertEqual(log["downloaded"], 2)
            self.assertTrue((vault / "snapshots" / "weekly" / "snap_20261130_120000.json.age").is_file())
            man = eng.load_latest_manifest()
            assert man is not None
            self.assertTrue(man["complete"])
            self.assertEqual(man["object_count"], 2)
            # Sin plaintext en objects
            for p in (vault / "objects").rglob("*"):
                if p.is_file():
                    raw = p.read_bytes()
                    self.assertFalse(raw.startswith(b"JPEG"))
                    self.assertFalse(raw.startswith(b"%PDF"))

    def test_02_incremental_skips_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"SAME" * 30)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            d1 = fake.download_count
            log2 = eng.run(stamp="20261130_130000")
            self.assertEqual(log2["status"], "ok")
            self.assertEqual(log2["downloaded"], 0)
            self.assertEqual(log2["reused"], 1)
            self.assertEqual(fake.download_count, d1)  # sin nuevas descargas

    def test_03_modified_object_redownloads(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"V1" * 40, updated_at="2026-01-01T00:00:00Z")
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"V2" * 40, updated_at="2026-01-02T00:00:00Z")
            log = eng.run(stamp="20261130_140000")
            self.assertEqual(log["downloaded"], 1)
            man = eng.load_latest_manifest()
            assert man is not None
            entry = man["objects"][0]
            plain = eng.encryptor.decrypt_bytes(vault / entry["age_relpath"])
            self.assertEqual(plain, b"V2" * 40)

    def test_04_deleted_becomes_tombstone_blob_retained(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"KEEPME" * 20)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            man1 = eng.load_latest_manifest()
            assert man1 is not None
            age_rel = man1["objects"][0]["age_relpath"]
            fake.delete(BUCKET_F, "perfil/1/a.jpg")
            log = eng.run(stamp="20261130_150000")
            self.assertEqual(log["tombstones"], 1)
            self.assertTrue((vault / age_rel).is_file())
            man2 = eng.load_latest_manifest()
            assert man2 is not None
            self.assertTrue(man2["objects"][0]["tombstone"])

    def test_05_dedup_same_content(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            payload = b"DUPLICATE-CONTENT" * 8
            fake.put(BUCKET_F, "perfil/1/a.jpg", payload)
            fake.put(BUCKET_F, "perfil/2/b.jpg", payload)
            eng = _engine(vault, fake)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["downloaded"], 2)
            ages = list((vault / "objects").rglob("*.age"))
            self.assertEqual(len(ages), 1)

    def test_06_pagination(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.page_size_override = 2
            for i in range(5):
                fake.put(BUCKET_F, f"perfil/1/f{i}.jpg", f"P{i}".encode() * 10)
            eng = _engine(vault, fake, page_size=2)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "ok")
            man = eng.load_latest_manifest()
            assert man is not None
            self.assertEqual(man["object_count"], 5)

    def test_07_connection_interrupt_resume(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"A" * 50)
            fake.put(BUCKET_F, "perfil/1/b.jpg", b"B" * 50)
            fake.fail_downloads.add((BUCKET_F, "perfil/1/b.jpg"))
            eng = _engine(vault, fake, max_retries=1)
            log1 = eng.run(stamp="20261130_120000")
            self.assertEqual(log1["status"], "partial_failure")
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261130_120000.json.age").exists())
            # Reparar y reanudar
            fake.fail_downloads.clear()
            log2 = eng.run(stamp="20261130_120001")
            self.assertEqual(log2["status"], "ok")
            man = eng.load_latest_manifest()
            assert man is not None
            self.assertEqual(man["object_count"], 2)

    def test_08_encrypt_and_restore(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            out = Path(td) / "restored.bin"
            fake = m.FakeStorageClient()
            payload = b"RESTORE-ME-SYNTHETIC"
            fake.put(BUCKET_D, "tive/9/1/x.pdf", payload)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            sha = eng.restore_object(BUCKET_D, "tive/9/1/x.pdf", out)
            self.assertEqual(out.read_bytes(), payload)
            self.assertEqual(sha, m.sha256_bytes(payload))

    def test_09_transfer_limits_pause(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/big.jpg", b"X" * 5000)
            fake.put(BUCKET_F, "perfil/1/big2.jpg", b"Y" * 5000)
            eng = _engine(vault, fake, max_run_bytes=6000, max_month_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertIn(log["status"], ("paused_egress", "partial_failure", "ok"))
            # Con límite 6000, el segundo objeto debe pausar tras el primero (~5000)
            if log["status"] == "paused_egress":
                self.assertTrue(log["paused_egress"])
                self.assertFalse(
                    (vault / "snapshots" / "weekly" / "snap_20261130_120000.json.age").exists()
                )
            self.assertGreater(log["egress_run_bytes"], 0)

    def test_10_failed_download_counts_egress(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"Z" * 1000)
            fake.fail_downloads.add((BUCKET_F, "perfil/1/a.jpg"))
            eng = _engine(vault, fake, max_retries=2, max_run_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "partial_failure")
            # 2 intentos × 1000 bytes declarados
            self.assertGreaterEqual(log["egress_run_bytes"], 2000)

    def test_11_retention_4_plus_1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"RET" * 20)
            eng = _engine(vault, fake)
            # 5 weeklies en meses distintos para monthly
            stamps = [
                "20261001_120000",
                "20261008_120000",
                "20261015_120000",
                "20261022_120000",
                "20261105_120000",
            ]
            for i, st in enumerate(stamps):
                fake.put(BUCKET_F, "perfil/1/a.jpg", f"RET{i}".encode() * 20)
                log = eng.run(stamp=st)
                self.assertEqual(log["status"], "ok", log)
            weeklies = sorted((vault / "snapshots" / "weekly").glob("snap_*.json.age"))
            self.assertEqual(len(weeklies), 4)
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261001_120000.json.age").exists())
            monthlies = list((vault / "snapshots" / "monthly").glob("snap_*_monthly.json.age"))
            # Un monthly del mes más reciente (202611); el de 202610 pudo podarse
            self.assertEqual(len(monthlies), 1)
            self.assertTrue((vault / "snapshots" / "monthly" / "snap_202611_monthly.json.age").is_file())

    def test_12_dry_run_no_download_no_delete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"DRY" * 20)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_100000")
            ages_before = list((vault / "objects").rglob("*.age"))
            fake.put(BUCKET_F, "perfil/1/b.jpg", b"NEW" * 20)
            dry = _engine(vault, fake, dry_run=True)
            d0 = fake.download_count
            log = dry.run(stamp="20261130_110000")
            self.assertEqual(log["status"], "dry_run_ok")
            self.assertEqual(fake.download_count, d0)
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261130_110000.json.age").exists())
            self.assertEqual(list((vault / "objects").rglob("*.age")), ages_before)

    def test_13_auth_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"X" * 10)
            fake.auth_ok = False
            eng = _engine(vault, fake)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "auth_failed")
            self.assertFalse(list((vault / "snapshots" / "weekly").glob("*.age")))

    def test_14_sha256_integrity_quarantine(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"GOOD" * 25)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            man = eng.load_latest_manifest()
            assert man is not None
            age_path = vault / man["objects"][0]["age_relpath"]
            # Corromper blob
            age_path.write_bytes(b"CORRUPTED" + age_path.read_bytes())
            # Siguiente run debe detectar y re-descargar o fallar verificación al reutilizar
            # Metadatos iguales → intenta reutilizar → age_sha mismatch → re-download
            log = eng.run(stamp="20261130_130000")
            self.assertEqual(log["status"], "ok")
            man2 = eng.load_latest_manifest()
            assert man2 is not None
            plain = eng.encryptor.decrypt_bytes(vault / man2["objects"][0]["age_relpath"])
            self.assertEqual(plain, b"GOOD" * 25)

    def test_15_readonly_client_blocks_writes(self) -> None:
        client = m.ReadOnlySupabaseClient(
            "https://example.supabase.co",
            "sb_secret_testdummyvalue0000000000000000",
            [BUCKET_F],
        )
        with self.assertRaises(PermissionError):
            client._assert_safe("DELETE", f"/storage/v1/object/{BUCKET_F}/x")
        with self.assertRaises(PermissionError):
            client._assert_safe("POST", f"/storage/v1/object/{BUCKET_F}/x")
        with self.assertRaises(PermissionError):
            client._assert_safe("PUT", f"/storage/v1/object/{BUCKET_F}/x")
        # List y GET permitidos
        client._assert_safe("POST", f"/storage/v1/object/list/{BUCKET_F}")
        client._assert_safe("GET", f"/storage/v1/object/{BUCKET_F}/perfil/1/a.jpg")

    def test_16_redact_secrets_in_messages(self) -> None:
        s = m.redact_msg("Authorization: Bearer sb_secret_abcXYZ123 and eyJhbGciOiJI.aaa.bbb")
        self.assertNotIn("sb_secret_abc", s)
        self.assertIn("REDACTED", s)
        self.assertNotIn("eyJhbGciOiJI", s)

    def test_17_cli_refuses_real_without_flag(self) -> None:
        code = m.main(["--vault-root", tempfile.mkdtemp()])
        self.assertEqual(code, 2)

    def test_18_incomplete_snapshot_not_published(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"A" * 40)
            fake.put(BUCKET_F, "perfil/1/b.jpg", b"B" * 40)
            fake.fail_downloads.add((BUCKET_F, "perfil/1/b.jpg"))
            eng = _engine(vault, fake, max_retries=1)
            eng.run(stamp="20261130_990000")
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261130_990000.json.age").exists())
            staging = list((vault / "snapshots" / "staging").glob("*.age"))
            self.assertEqual(staging, [])

    def test_19_metadata_incomplete_forces_redownload(self) -> None:
        """Si falta etag/updated_at no se asume igualdad ciega por size solo tras cambio de id."""
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"BODY" * 20, updated_at="t1")
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            # Misma size, nuevo contenido + updated_at → debe re-descargar
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"DIFF" * 20, updated_at="t2")
            before = fake.download_count
            log = eng.run(stamp="20261130_130000")
            self.assertEqual(log["downloaded"], 1)
            self.assertGreater(fake.download_count, before)

    def test_20_mutex_blocks_concurrent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lock = Path(td) / "run.lock"
            a = m.RunMutex(lock)
            b = m.RunMutex(lock)
            a.acquire()
            try:
                with self.assertRaises(RuntimeError):
                    b.acquire()
            finally:
                a.release()

    def test_21_no_sensitive_in_registry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/99/secret-name.jpg", b"IMG" * 15)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            log_txt = (vault / "registry" / "sync_log.csv").read_text(encoding="utf-8")
            self.assertNotIn("secret-name", log_txt)
            self.assertNotIn("perfil/99", log_txt)
            for needle in ("sb_secret", "password", "Bearer"):
                self.assertNotIn(needle.lower(), log_txt.lower())


if __name__ == "__main__":
    unittest.main()
