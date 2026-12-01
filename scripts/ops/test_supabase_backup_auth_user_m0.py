#!/usr/bin/env python3
"""Pruebas sintéticas M0 — aislamiento opción A′ (sin red / sin prod)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import supabase_backup_auth_user as a  # noqa: E402


BACKUP_UID = "11111111-1111-1111-1111-111111111111"
OTHER_UID = "22222222-2222-2222-2222-222222222222"
B_FOTOS = "mycar-fotos-privadas"
B_DOCS = "mycar-documentos-privados"
B_OTHER = "otro-bucket-privado"


class AuthUserM0Tests(unittest.TestCase):
    def test_headers_forbid_secret_key(self) -> None:
        with self.assertRaises(ValueError):
            a.build_user_auth_headers("sb_secret_xxx", "eyJabc.def.ghi")
        h = a.build_user_auth_headers("sb_publishable_lab", "eyJabc.def.ghi")
        self.assertEqual(h["apikey"], "sb_publishable_lab")
        self.assertEqual(h["Authorization"], "Bearer eyJabc.def.ghi")
        self.assertNotIn("sb_secret", h["apikey"])

    def test_refresh_rotates_credential_blob(self) -> None:
        blob = a.credential_blob_dumps("sb_publishable_lab", "refresh-old", user_id=BACKUP_UID)
        access, new_blob = a.apply_refresh_response(
            blob,
            {
                "access_token": "eyJaccess.new.token",
                "refresh_token": "refresh-new",
                "user": {"id": BACKUP_UID},
            },
        )
        self.assertEqual(access, "eyJaccess.new.token")
        loaded = a.credential_blob_loads(new_blob)
        self.assertEqual(loaded["refresh_token"], "refresh-new")
        self.assertEqual(loaded["publishable"], "sb_publishable_lab")
        # Sin rotación de refresh: conservar
        access2, blob2 = a.apply_refresh_response(
            new_blob, {"access_token": "eyJaccess.2.token"}
        )
        self.assertEqual(a.credential_blob_loads(blob2)["refresh_token"], "refresh-new")
        self.assertTrue(access2.startswith("eyJ"))

    def test_credential_rejects_secret_as_publishable(self) -> None:
        with self.assertRaises(ValueError):
            a.credential_blob_loads(
                a.credential_blob_dumps("sb_secret_nope", "r1")
            )

    def test_proposed_policy_allows_select_only_on_two_buckets(self) -> None:
        policies = a.proposed_backup_policies(BACKUP_UID)
        self.assertTrue(
            a.simulate_storage_access(
                policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_FOTOS, cmd="SELECT"
            )
        )
        self.assertTrue(
            a.simulate_storage_access(
                policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_DOCS, cmd="SELECT"
            )
        )
        for cmd in ("INSERT", "UPDATE", "DELETE"):
            self.assertFalse(
                a.simulate_storage_access(
                    policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_FOTOS, cmd=cmd
                )
            )
        self.assertFalse(
            a.simulate_storage_access(
                policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_OTHER, cmd="SELECT"
            )
        )
        self.assertFalse(
            a.simulate_storage_access(
                policies, role="authenticated", uid=OTHER_UID, bucket_id=B_FOTOS, cmd="SELECT"
            )
        )

    def test_owner_policy_does_not_grant_backup_uid(self) -> None:
        policies = [
            a.SyntheticPolicy(
                name="owners_read_own",
                table="objects",
                cmd="SELECT",
                roles=("authenticated",),
                using_sql="auth.uid()::text = (storage.foldername(name))[1]",
            )
        ] + a.proposed_backup_policies(BACKUP_UID)
        # Backup uid no está en path → solo entra por policy propuesta
        self.assertTrue(
            a.simulate_storage_access(
                policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_FOTOS, cmd="SELECT"
            )
        )

    def test_dangerous_select_true_detected(self) -> None:
        policies = [
            a.SyntheticPolicy(
                name="open_read",
                table="objects",
                cmd="SELECT",
                roles=("authenticated",),
                using_sql="true",
            )
        ]
        dangers = a.find_dangerous_authenticated_grants(policies)
        self.assertTrue(any("select_all" in d for d in dangers))

    def test_dangerous_write_authenticated_detected(self) -> None:
        policies = [
            a.SyntheticPolicy(
                name="open_insert",
                table="objects",
                cmd="INSERT",
                roles=("authenticated",),
                using_sql="true",
            )
        ]
        dangers = a.find_dangerous_authenticated_grants(policies)
        self.assertTrue(any("broad_write" in d for d in dangers))

    def test_isolation_with_app_policies_synthetic(self) -> None:
        """App policies típicas + backup: backup no escribe; anon no lee backups."""
        policies = [
            a.SyntheticPolicy(
                name="auth_insert_own",
                table="objects",
                cmd="INSERT",
                roles=("authenticated",),
                using_sql="auth.uid()::text = (storage.foldername(name))[1]",
            ),
            a.SyntheticPolicy(
                name="auth_select_own",
                table="objects",
                cmd="SELECT",
                roles=("authenticated",),
                using_sql="auth.uid()::text = (storage.foldername(name))[1]",
            ),
        ] + a.proposed_backup_policies(BACKUP_UID)
        self.assertFalse(
            a.simulate_storage_access(
                policies, role="authenticated", uid=BACKUP_UID, bucket_id=B_FOTOS, cmd="INSERT"
            )
        )
        self.assertFalse(
            a.simulate_storage_access(
                policies, role="anon", uid="", bucket_id=B_FOTOS, cmd="SELECT"
            )
        )
        self.assertEqual(a.find_dangerous_authenticated_grants(policies), [])

    def test_redact_tokens(self) -> None:
        s = a.redact_tokens("refresh_token=abc123eyJhbG.xx.yy sb_publishable_xyz")
        self.assertNotIn("abc123", s)
        self.assertIn("REDACTED", s)

    def test_policy_qual_covers_both_buckets(self) -> None:
        good = (
            "auth.uid() = '11111111-1111-1111-1111-111111111111'::uuid AND "
            "bucket_id IN ('mycar-fotos-privadas', 'mycar-documentos-privados')"
        )
        self.assertTrue(a.policy_qual_covers_both_buckets(good))
        bad_one = "auth.uid() = 'x'::uuid AND bucket_id = 'mycar-fotos-privadas'"
        self.assertFalse(a.policy_qual_covers_both_buckets(bad_one))
        uid_only = "auth.uid() = '11111111-1111-1111-1111-111111111111'::uuid"
        self.assertFalse(a.policy_qual_covers_both_buckets(uid_only))

    def test_probe_key_is_synthetic_only(self) -> None:
        self.assertIn("m3-isolation-probe", a.M3_SYNTHETIC_OBJECT_KEY)
        with self.assertRaises(ValueError):
            a.probe_write_denied(
                "https://example.supabase.co",
                "sb_publishable_lab",
                "eyJabc.def.ghi",
                B_FOTOS,
                object_key="users/real/path.jpg",
            )

    def test_classify_storage_deny_rls_legacy_400(self) -> None:
        body = (
            '{"statusCode":"403","error":"Unauthorized",'
            '"message":"new row violates row-level security policy"}'
        )
        self.assertEqual(a.classify_storage_deny(400, body), "rls_or_auth")
        self.assertEqual(
            a.classify_storage_deny(400, '{"code":"AccessDenied","message":"x"}'),
            "rls_or_auth",
        )
        self.assertEqual(
            a.classify_storage_deny(
                400,
                '{"statusCode":"415","error":"invalid_mime_type","code":"InvalidMimeType"}',
            ),
            "invalid_request",
        )
        self.assertEqual(
            a.classify_storage_deny(
                400,
                '{"error":"FastifyError","message":"Body cannot be empty when content-type is set"}',
            ),
            "invalid_request",
        )
        self.assertEqual(a.classify_storage_deny(400, '{"message":"bad request"}'), "http_400_unclassified")
        self.assertEqual(
            a.classify_storage_deny(
                400,
                '{"statusCode":"404","error":"not_found","message":"Object not found","code":"NoSuchKey"}',
            ),
            "not_found",
        )
        self.assertEqual(a.classify_storage_deny(404, "{}"), "not_found")
        self.assertEqual(a.classify_storage_deny(200, "ok"), "allowed")

    def test_probe_payload_mime_per_bucket(self) -> None:
        data_f, mime_f = a._probe_payload_for_bucket(B_FOTOS)
        data_d, mime_d = a._probe_payload_for_bucket(B_DOCS)
        self.assertEqual(mime_f, "image/jpeg")
        self.assertEqual(mime_d, "application/pdf")
        self.assertTrue(data_f.startswith(b"\xff\xd8"))
        self.assertTrue(data_d.startswith(b"%PDF"))

    def test_delete_nosuchkey_is_not_rls_confirmed(self) -> None:
        """Cierre M3: NoSuchKey no prueba denegación DELETE."""
        self.assertEqual(
            a.classify_storage_deny(
                400,
                '{"statusCode":"404","error":"not_found","code":"NoSuchKey"}',
            ),
            "not_found",
        )
        # Simula resultado de sonda: delete_rls_confirmed solo si rls_or_auth
        del_class = "not_found"
        self.assertFalse(del_class == "rls_or_auth")
        self.assertEqual(
            a.classify_storage_deny(
                400,
                '{"statusCode":"403","error":"Unauthorized","message":"new row violates row-level security policy","code":"AccessDenied"}',
            ),
            "rls_or_auth",
        )


if __name__ == "__main__":
    unittest.main()
