#!/usr/bin/env python3
"""
M3 cierre — UPDATE/DELETE sobre objetos existentes (AccessDenied real).
NoSuchKey no cuenta. Verifica que el objeto sigue listable tras los intentos.
Por defecto solo usa keys sintéticas m3-isolation-probe/.
Con MYCAR_M3_ALLOW_EXISTING_MUTATION_PROBE=1 permite el archivo más pequeño
de cada bucket (denegación esperada; post-check de integridad).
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


def main() -> int:
    url = os.environ.get("MYCAR_SUPABASE_BACKUP_URL", "").strip()
    pub = os.environ.get("MYCAR_SUPABASE_BACKUP_PUBLISHABLE", "").strip()
    access = os.environ.get("MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN", "").strip()
    allow_existing = os.environ.get("MYCAR_M3_ALLOW_EXISTING_MUTATION_PROBE", "").strip() in (
        "1",
        "true",
        "yes",
    )
    if not url or not pub or not access:
        print("REFUSE: need URL + PUBLISHABLE + ACCESS_TOKEN", file=sys.stderr)
        return 2
    auth.assert_no_service_secret(pub, access)

    report: Dict[str, Any] = {"phase": "M3_mutation", "allow_existing": allow_existing, "results": []}
    failures: List[str] = []

    for bucket in sorted(auth.ALLOWED_BACKUP_BUCKETS):
        target = auth.find_existing_object_for_mutation_probe(
            url,
            pub,
            access,
            bucket,
            prefer_synthetic=True,
            allow_non_synthetic=allow_existing,
        )
        if not target:
            failures.append(f"no_target:{bucket}")
            report["results"].append({"bucket": bucket, "error": "no_suitable_target"})
            continue
        r = auth.probe_update_delete_denied_on_existing(
            url,
            pub,
            access,
            bucket,
            target["key"],
            remote_id=target.get("id"),
        )
        r["synthetic_target"] = bool(target.get("synthetic"))
        r["size"] = target.get("size")
        # nunca incluir key completa
        report["results"].append(r)
        if r.get("critical_write_succeeded"):
            failures.append(f"CRITICAL_WRITE:{bucket}")
        if not r.get("update_rls_confirmed"):
            failures.append(
                f"update_not_rls:{bucket}:class={r.get('update_class')}:http={r.get('update')}"
            )
        if not r.get("delete_rls_confirmed"):
            failures.append(
                f"delete_not_rls:{bucket}:class={r.get('delete_class')}:http={r.get('delete')}"
            )
        if not r.get("object_intact"):
            failures.append(f"object_missing_after_probe:{bucket}")

    summary = {
        "go": len(failures) == 0,
        "failures": failures,
        "update_delete_rls_ok": len(failures) == 0,
    }
    print(json.dumps({"summary": summary, "detail": report}, indent=2))
    return 0 if summary["go"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
