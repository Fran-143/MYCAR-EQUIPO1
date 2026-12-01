#!/usr/bin/env python3
"""
Renueva sesión A′: lee blob auth_user → refresh_token grant → JSON seguro.
Imprime: {access_token, publishable, credential_blob} (blob con refresh rotado si aplica).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import supabase_backup_auth_user as auth  # noqa: E402


def main() -> int:
    url = os.environ.get("MYCAR_SB_REFRESH_URL", "").strip()
    blob = os.environ.get("MYCAR_SB_REFRESH_BLOB", "").strip()
    if not url or not blob:
        print("missing refresh env", file=sys.stderr)
        return 2
    try:
        cur = auth.credential_blob_loads(blob)
        auth.assert_no_service_secret(cur["publishable"], cur["refresh_token"])
        data = auth.refresh_session(url, cur["publishable"], cur["refresh_token"])
        access, new_blob = auth.apply_refresh_response(blob, data)
        out = {
            "access_token": access,
            "publishable": cur["publishable"],
            "credential_blob": new_blob,
        }
        print(json.dumps(out, separators=(",", ":")))
        return 0
    except Exception as e:
        print(auth.redact_tokens(str(e)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
