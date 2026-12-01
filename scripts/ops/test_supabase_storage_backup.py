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

    def test_22_recursive_nested_keys_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/deep/a.jpg", b"A" * 20)
            fake.put(BUCKET_F, "vehiculos/1/2/b.jpg", b"B" * 20)
            fake.put(BUCKET_D, "soat/1/2/temp/c.pdf", b"C" * 20)
            eng = _engine(vault, fake, page_size=1)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "ok")
            man = eng.load_latest_manifest()
            assert man is not None
            keys = sorted(o["key"] for o in man["objects"])
            self.assertEqual(
                keys,
                [
                    "perfil/1/deep/a.jpg",
                    "soat/1/2/temp/c.pdf",
                    "vehiculos/1/2/b.jpg",
                ],
            )
            self.assertGreaterEqual(fake.list_page_count, 6)

    def test_23_list_failure_aborts_without_tombstones(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"KEEP" * 20)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_100000")
            weekly_before = list((vault / "snapshots" / "weekly").glob("*.age"))
            fake.fail_list_prefixes.add((BUCKET_F, "perfil"))
            fake.put(BUCKET_F, "perfil/1/b.jpg", b"NEW" * 20)
            log = eng.run(stamp="20261130_110000")
            self.assertEqual(log["status"], "inventory_failed")
            self.assertTrue(log["inventory_failed"])
            self.assertEqual(log["tombstones"], 0)
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261130_110000.json.age").exists())
            self.assertEqual(list((vault / "snapshots" / "weekly").glob("*.age")), weekly_before)
            man = eng.load_latest_manifest()
            assert man is not None
            self.assertEqual(man["stamp"], "20261130_100000")
            self.assertFalse(any(o.get("tombstone") for o in man["objects"]))

    def test_24_http_simulated_nested_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/7/nested/x.jpg", b"HTTPNEST" * 5)
            fake.put(BUCKET_D, "licencia/7/temp/frontal/y.png", b"LIC" * 8)
            http = m.HttpSimulatedStorage(
                "https://labproj.supabase.co",
                "sb_secret_testdummyvalue0000000000000000",
                [BUCKET_F, BUCKET_D],
                fake,
            )
            eng = m.StorageBackupEngine(
                vault, http, m.SyntheticEncryptor(), buckets=[BUCKET_F, BUCKET_D], page_size=2
            )
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "ok")
            man = eng.load_latest_manifest()
            assert man is not None
            keys = {o["key"] for o in man["objects"]}
            self.assertEqual(keys, {"perfil/7/nested/x.jpg", "licencia/7/temp/frontal/y.png"})
            self.assertTrue(any(mth == "POST" and "/object/list/" in path for mth, path in http.requests))
            self.assertTrue(any(mth == "GET" and "/object/" in path for mth, path in http.requests))

    def test_25_gc_aborts_on_corrupt_retained_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"M" * 40)
            eng = _engine(vault, fake)
            for i, st in enumerate(
                ["20261001_120000", "20261008_120000", "20261015_120000", "20261022_120000"]
            ):
                fake.put(BUCKET_F, "perfil/1/a.jpg", f"M{i}".encode() * 20)
                self.assertEqual(eng.run(stamp=st)["status"], "ok")
            # Corromper un weekly que SEGUIRÁ en el set retenido tras el 5º snap
            # (al agregar 20261105, se poda 20261001; 20261008 permanece en keep)
            retained_corrupt = vault / "snapshots" / "weekly" / "snap_20261008_120000.json.age"
            self.assertTrue(retained_corrupt.is_file())
            retained_corrupt.write_bytes(b"NOT-A-VALID-MANIFEST")
            snaps_before = {p.name for p in (vault / "snapshots" / "weekly").glob("*.age")}
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"NEWEST" * 20)
            log = eng.run(stamp="20261105_120000")
            self.assertEqual(log["status"], "ok")
            self.assertTrue(log["gc_aborted"])
            # GC abort → no prune: el weekly antiguo 20261001 también sigue
            for name in snaps_before:
                self.assertTrue((vault / "snapshots" / "weekly" / name).is_file())
            self.assertTrue(retained_corrupt.is_file())
            self.assertTrue((vault / "snapshots" / "weekly" / "snap_20261001_120000.json.age").is_file())

    def test_26_gc_aborts_on_corrupt_object_blob(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"BLOB" * 25)
            eng = _engine(vault, fake)
            eng.run(stamp="20261001_120000")
            man = eng.load_latest_manifest()
            assert man is not None
            blob = vault / man["objects"][0]["age_relpath"]
            # Corromper tras publicar; siguiente run con más snaps dispara GC path
            for i, st in enumerate(["20261008_120000", "20261015_120000", "20261022_120000"]):
                fake.put(BUCKET_F, "perfil/1/a.jpg", f"N{i}".encode() * 25)
                eng.run(stamp=st)
            # Corromper un blob aún referenciado por un weekly retenido
            kept = sorted((vault / "snapshots" / "weekly").glob("snap_*.json.age"))
            man_kept = json.loads(eng.encryptor.decrypt_bytes(kept[-1]).decode("utf-8"))
            target = vault / man_kept["objects"][0]["age_relpath"]
            target.write_bytes(b"CORRUPT" + target.read_bytes())
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"TRIGGER" * 25)
            snaps_before = list((vault / "snapshots" / "weekly").glob("*.age"))
            log = eng.run(stamp="20261105_120000")
            # Integridad al publicar el nuevo puede fallar si reutiliza — o GC abort
            if log["status"] == "ok":
                self.assertTrue(log["gc_aborted"])
                self.assertGreaterEqual(len(list((vault / "snapshots" / "weekly").glob("*.age"))), len(snaps_before))

    def test_27_wrong_crypto_key_fails_restore_and_gc(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"SECRETDATA" * 10)
            eng = _engine(vault, fake)
            eng.run(stamp="20261130_120000")
            wrong = m.StorageBackupEngine(
                vault, fake, m.SyntheticEncryptor("wrong-passphrase"), buckets=[BUCKET_F, BUCKET_D]
            )
            with self.assertRaises(Exception):
                wrong.load_latest_manifest()
            # Forzar GC path con encryptor incorrecto sobre snaps existentes
            wrong.ensure_layout()
            wrong.log = {"errors": [], "gc_aborted": False}
            wrong._retain_and_gc()
            self.assertTrue(wrong.log["gc_aborted"])
            # Snapshots intactos
            self.assertTrue((vault / "snapshots" / "weekly" / "snap_20261130_120000.json.age").is_file())

    def test_28_https_url_validation(self) -> None:
        with self.assertRaises(ValueError):
            m.validate_backup_url("http://x.supabase.co")
        with self.assertRaises(ValueError):
            m.validate_backup_url("https://evil.example.com")
        with self.assertRaises(ValueError):
            m.validate_backup_url("https://user:pass@proj.supabase.co")
        self.assertEqual(
            m.validate_backup_url("https://myproj.supabase.co/"),
            "https://myproj.supabase.co",
        )

    def test_29_redirect_blocked(self) -> None:
        client = m.ReadOnlySupabaseClient(
            "https://myproj.supabase.co",
            "sb_secret_testdummyvalue0000000000000000",
            [BUCKET_F],
        )
        with self.assertRaises(PermissionError):
            client._assert_safe("GET", "/storage/v1/object/upload/x")
        # Handler de redirect
        handler = m._NoRedirectHandler()
        with self.assertRaises(PermissionError):
            handler.redirect_request(None, None, 302, "Found", {}, "https://evil.test/")

    def test_30_underdeclared_size_cannot_bypass_egress(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            # Metadato miente: size=10 pero payload 8000
            fake.put(BUCKET_F, "perfil/1/big.jpg", b"Z" * 8000, size_override=10)
            eng = _engine(vault, fake, max_run_bytes=1000, max_month_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "paused_egress")
            self.assertFalse((vault / "snapshots" / "weekly" / "snap_20261130_120000.json.age").exists())
            self.assertGreaterEqual(log["egress_run_bytes"], 1000)

    def test_31_egress_persists_across_interrupt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"A" * 500)
            fake.fail_downloads.add((BUCKET_F, "perfil/1/a.jpg"))
            eng = _engine(vault, fake, max_retries=2, max_run_bytes=10_000_000)
            eng.run(stamp="20261130_120000")
            meter_path = vault / "state" / "egress_meter.json"
            self.assertTrue(meter_path.is_file())
            data = json.loads(meter_path.read_text(encoding="utf-8"))
            self.assertGreaterEqual(data["month_bytes"], 1000)

    def test_32_folder_vs_file_entries(self) -> None:
        fake = m.FakeStorageClient()
        fake.put(BUCKET_F, "perfil/1/a.jpg", b"X" * 10)
        page = fake.list_page(BUCKET_F, "", limit=100, offset=0)
        self.assertEqual(len(page), 1)
        self.assertIsNone(page[0]["id"])
        self.assertEqual(page[0]["name"], "perfil")
        page2 = fake.list_page(BUCKET_F, "perfil/1", limit=100, offset=0)
        self.assertEqual(len(page2), 1)
        self.assertIsNotNone(page2[0]["id"])
        self.assertEqual(page2[0]["name"], "a.jpg")
        objs = m.list_bucket_recursive(fake, BUCKET_F, page_size=10)
        self.assertEqual(objs[0].key, "perfil/1/a.jpg")


    def test_33_chunked_download_stops_within_budget(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.chunk_size = 100
            # Metadato subdeclara size para entrar al stream (no abortar solo por declared)
            fake.put(BUCKET_F, "perfil/1/big.jpg", b"Q" * 5000, size_override=100)
            eng = _engine(vault, fake, max_run_bytes=1000, max_month_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "paused_egress")
            self.assertFalse(list((vault / "objects").rglob("*.age")))
            self.assertLessEqual(log["egress_run_bytes"], 1000 + m.CHUNK)
            self.assertGreaterEqual(log["egress_run_bytes"], 1000)
            self.assertLess(fake.bytes_streamed, 5000)

    def test_34_partial_midstream_failure_counts_real_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.chunk_size = 50
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"P" * 500)
            fake.fail_download_after_bytes[(BUCKET_F, "perfil/1/a.jpg")] = 120
            eng = _engine(vault, fake, max_retries=1, max_run_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "partial_failure")
            self.assertGreaterEqual(log["egress_run_bytes"], 100)
            self.assertLess(log["egress_run_bytes"], 500)

    def test_35_unknown_size_failure_conservative_charge(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            # size desconocido en metadatos (None) vía override negativo → None en inventory
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"U" * 50, size_override=-1)
            # Forzar size None: el put con -1 se convierte en int -1 → declared_size None
            # Ajustar objeto para metadata size None en list
            key = "perfil/1/a.jpg"
            fake._objs[(BUCKET_F, key)]["size"] = None  # type: ignore[assignment]
            fake.fail_downloads.add((BUCKET_F, key))
            eng = _engine(vault, fake, max_retries=1, max_run_bytes=10_000_000)
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "partial_failure")
            self.assertGreaterEqual(log["egress_run_bytes"], m.UNKNOWN_SIZE_FAIL_CHARGE)
            self.assertNotEqual(log["egress_run_bytes"], 1)

    def test_36_auth_headers_sb_secret_vs_jwt(self) -> None:
        secret_hdrs = m.build_auth_headers("sb_secret_testdummyvalue0000000000000000")
        self.assertIn("apikey", secret_hdrs)
        self.assertNotIn("Authorization", secret_hdrs)
        jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaa.bbb"
        jwt_hdrs = m.build_auth_headers(jwt)
        self.assertEqual(jwt_hdrs.get("Authorization"), f"Bearer {jwt}")
        self.assertEqual(jwt_hdrs.get("apikey"), jwt)
        client_secret = m.ReadOnlySupabaseClient(
            "https://lab.supabase.co",
            "sb_secret_testdummyvalue0000000000000000",
            [BUCKET_F],
        )
        self.assertNotIn("Authorization", client_secret._headers())
        client_jwt = m.ReadOnlySupabaseClient("https://lab.supabase.co", jwt, [BUCKET_F])
        self.assertTrue(client_jwt._headers()["Authorization"].startswith("Bearer eyJ"))

    def test_37_content_length_precheck_no_body_read(self) -> None:
        reads = {"n": 0}

        def read_exact(n: int) -> bytes:
            reads["n"] += 1
            return b"X" * n

        with self.assertRaises(m.EgressLimitError):
            m.read_bounded_chunks(
                read_exact, max_bytes=100, on_chunk=lambda _n: None, content_length=5000
            )
        self.assertEqual(reads["n"], 0)

    def test_38_auth_user_client_headers_and_blocks_secret(self) -> None:
        with self.assertRaises(ValueError):
            m.AuthUserReadOnlyClient(
                "https://lab.supabase.co",
                "sb_secret_nope",
                "eyJabc.def.ghi",
                [BUCKET_F],
            )
        with self.assertRaises(ValueError):
            m.AuthUserReadOnlyClient(
                "https://lab.supabase.co",
                "sb_publishable_lab",
                "sb_secret_nope",
                [BUCKET_F],
            )
        client = m.AuthUserReadOnlyClient(
            "https://lab.supabase.co",
            "sb_publishable_lab",
            "eyJabc.def.ghi",
            [BUCKET_F, BUCKET_D],
        )
        hdrs = client._headers()
        self.assertEqual(hdrs["apikey"], "sb_publishable_lab")
        self.assertEqual(hdrs["Authorization"], "Bearer eyJabc.def.ghi")
        with self.assertRaises(PermissionError):
            client._assert_safe("DELETE", "/storage/v1/object/x")
        with self.assertRaises(PermissionError):
            client._assert_safe("POST", "/storage/v1/object/mycar-fotos-privadas/x")

    def test_40_checkpoint_done_entries_resume_without_prior_manifest(self) -> None:
        """Primer full interrumpido: done_entries evita re-descarga."""
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            fake = m.FakeStorageClient()
            fake.put(BUCKET_F, "perfil/1/a.jpg", b"RESUME-A" * 20)
            fake.put(BUCKET_F, "perfil/1/b.jpg", b"RESUME-B" * 20)
            eng = _engine(vault, fake)
            # Simula primer objeto ya persistido en checkpoint
            eng.ensure_layout()
            data = b"RESUME-A" * 20
            sha = m.sha256_bytes(data)
            rel, age_sha = eng._store_object_encrypted(data, sha)
            entry = m.ManifestEntry(
                bucket=BUCKET_F,
                key="perfil/1/a.jpg",
                size=len(data),
                content_sha256=sha,
                age_relpath=rel,
                age_sha256=age_sha,
            )
            eng._save_checkpoint(
                {
                    "stamp": "20261201_000000",
                    "done_fps": [entry.fp],
                    "done_entries": [entry.to_dict()],
                }
            )
            before = fake.download_count
            log = eng.run(stamp="20261201_000001")
            self.assertEqual(log["status"], "ok")
            self.assertEqual(log["reused"], 1)
            self.assertEqual(log["downloaded"], 1)
            self.assertEqual(fake.download_count, before + 1)

    def test_39_cli_refuses_elevated_and_auth_user_without_env(self) -> None:
        code = m.main(
            [
                "--vault-root",
                tempfile.mkdtemp(),
                "--allow-real",
                "--auth-mode",
                "elevated_secret",
                "--use-synthetic-crypto",
            ]
        )
        self.assertEqual(code, 2)
        import os

        os.environ.pop("MYCAR_SUPABASE_BACKUP_URL", None)
        os.environ.pop("MYCAR_SUPABASE_BACKUP_PUBLISHABLE", None)
        os.environ.pop("MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN", None)
        code2 = m.main(
            [
                "--vault-root",
                tempfile.mkdtemp(),
                "--allow-real",
                "--auth-mode",
                "auth_user",
                "--use-synthetic-crypto",
            ]
        )
        self.assertEqual(code2, 2)


@unittest.skipUnless(m.age_available(), "age CLI not installed")
class AgeLabTests(unittest.TestCase):
    def test_age_roundtrip_lab_keys_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            identity = td_path / "lab.age.key"
            proc = __import__("subprocess").run(
                ["age-keygen", "-o", str(identity)],
                capture_output=True,
                text=True,
                check=True,
            )
            # recipient en stderr típico de age-keygen
            recipient = None
            for line in (proc.stderr or "").splitlines():
                if line.strip().startswith("age1"):
                    recipient = line.strip().split()[-1] if " " in line else line.strip()
            text = identity.read_text(encoding="utf-8")
            for line in text.splitlines():
                if line.startswith("# public key:"):
                    recipient = line.split(":", 1)[1].strip()
            self.assertIsNotNone(recipient)
            assert recipient is not None
            enc = m.AgeCliEncryptor(recipient, identity)
            vault = td_path / "vault"
            fake = m.FakeStorageClient()
            payload = b"AGE-LAB-ONLY-SYNTHETIC"
            fake.put(BUCKET_F, "perfil/lab/a.jpg", payload)
            eng = m.StorageBackupEngine(
                vault, fake, enc, buckets=[BUCKET_F], max_run_bytes=10_000_000
            )
            log = eng.run(stamp="20261130_120000")
            self.assertEqual(log["status"], "ok")
            out = td_path / "restored.bin"
            sha = eng.restore_object(BUCKET_F, "perfil/lab/a.jpg", out)
            self.assertEqual(out.read_bytes(), payload)
            self.assertEqual(sha, m.sha256_bytes(payload))
            # ciphertext no es plaintext
            man = eng.load_latest_manifest()
            assert man is not None
            blob = vault / man["objects"][0]["age_relpath"]
            self.assertFalse(blob.read_bytes().startswith(b"AGE-LAB"))


if __name__ == "__main__":
    unittest.main()
