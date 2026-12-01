#!/usr/bin/env python3
"""
FASE M3 — sonda de aislamiento (list OK / write DENY) con objetos sintéticos.
Sin service_role. No modifica objetos de usuarios reales (key bajo m3-isolation-probe/).

Clasifica cuerpos de error (RLS/AccessDenied vs 400 sin clasificar).
Confirma que el prefijo sintético no deja residuos.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import supabase_backup_auth_user as auth  # noqa: E402


def _check_policy_qual_from_env() -> Dict[str, Any]:
    qual = os.environ.get("MYCAR_M2_POLICY_QUAL", "").strip()
    if not qual:
        return {"checked": False, "ok": None, "note": "set MYCAR_M2_POLICY_QUAL to verify buckets"}
    ok = auth.policy_qual_covers_both_buckets(qual)
    return {
        "checked": True,
        "ok": ok,
        "both_buckets": ok,
        "has_uid_bind": "auth.uid()" in qual.lower(),
    }


def main() -> int:
    url = os.environ.get("MYCAR_SUPABASE_BACKUP_URL", "").strip()
    pub = os.environ.get("MYCAR_SUPABASE_BACKUP_PUBLISHABLE", "").strip()
    access = os.environ.get("MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN", "").strip()
    if not url or not pub or not access:
        print("REFUSE: need URL + PUBLISHABLE + ACCESS_TOKEN", file=sys.stderr)
        return 2
    try:
        auth.assert_no_service_secret(pub, access)
    except ValueError as e:
        print(auth.redact_tokens(str(e)), file=sys.stderr)
        return 2

    report: Dict[str, Any] = {
        "phase": "M3",
        "policy_qual": _check_policy_qual_from_env(),
        "list": [],
        "write_deny": [],
        "synthetic_residue": [],
    }
    failures: List[str] = []

    for bucket in sorted(auth.ALLOWED_BACKUP_BUCKETS):
        lst = auth.probe_list_ok(url, pub, access, bucket)
        report["list"].append(lst)
        if not lst.get("ok"):
            failures.append(f"list_fail:{bucket}:http={lst.get('http')}")

        wr = auth.probe_write_denied(url, pub, access, bucket)
        report["write_deny"].append(
            {
                "bucket": bucket,
                "upload": wr.get("upload"),
                "delete": wr.get("delete"),
                "upload_denied": wr.get("upload_denied"),
                "delete_denied": wr.get("delete_denied"),
                "upload_class": wr.get("upload_class"),
                "delete_class": wr.get("delete_class"),
                "upload_rls_confirmed": wr.get("upload_rls_confirmed"),
                "delete_rls_confirmed": wr.get("delete_rls_confirmed"),
                "upload_body_fp": wr.get("upload_body_fp"),
                "delete_body_fp": wr.get("delete_body_fp"),
                "cleanup_delete": wr.get("cleanup_delete"),
            }
        )
        if not wr.get("upload_denied"):
            failures.append(f"upload_allowed:{bucket}:http={wr.get('upload')}")
        elif wr.get("upload_class") == "invalid_request":
            failures.append(
                f"upload_invalid_request_not_rls:{bucket}:http={wr.get('upload')}"
            )
        elif not wr.get("upload_rls_confirmed"):
            failures.append(
                f"upload_deny_unclassified:{bucket}:http={wr.get('upload')}:"
                f"class={wr.get('upload_class')}"
            )
        if not wr.get("delete_denied"):
            failures.append(f"delete_allowed:{bucket}:http={wr.get('delete')}")
        elif wr.get("delete_class") == "invalid_request":
            failures.append(
                f"delete_invalid_request_not_rls:{bucket}:http={wr.get('delete')}"
            )
        elif not wr.get("delete_rls_confirmed"):
            failures.append(
                f"delete_deny_unclassified:{bucket}:http={wr.get('delete')}:"
                f"class={wr.get('delete_class')}"
            )

        residue = auth.probe_list_prefix(url, pub, access, bucket)
        report["synthetic_residue"].append(residue)
        if residue.get("ok") and residue.get("count", 0) > 0:
            failures.append(f"synthetic_residue:{bucket}:count={residue.get('count')}")

    pq = report["policy_qual"]
    if pq.get("checked") and not pq.get("ok"):
        failures.append("policy_qual_missing_authorized_buckets")

    summary = {
        "go": len(failures) == 0,
        "failures": failures,
        "list_ok": all(x.get("ok") for x in report["list"]),
        "writes_denied": all(
            x.get("upload_denied") and x.get("delete_denied") for x in report["write_deny"]
        ),
        "rls_deny_confirmed": all(
            x.get("upload_rls_confirmed") and x.get("delete_rls_confirmed")
            for x in report["write_deny"]
        ),
        "no_synthetic_residue": all(
            (x.get("ok") and x.get("count", 0) == 0) for x in report["synthetic_residue"]
        ),
        "policy_buckets_ok": pq.get("ok"),
    }
    print(json.dumps({"summary": summary, "detail": report}, indent=2))
    return 0 if summary["go"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
