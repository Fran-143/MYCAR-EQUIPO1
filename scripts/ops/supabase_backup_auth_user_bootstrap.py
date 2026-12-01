#!/usr/bin/env python3
"""
Bootstrap local A′: password grant → imprime SOLO JSON {refresh_token,user_id}.
Lee secretos desde env (no argv). Usado por store_supabase_backup_credential.ps1.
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
    url = os.environ.get("MYCAR_SB_BOOTSTRAP_URL", "").strip()
    pub = os.environ.get("MYCAR_SB_BOOTSTRAP_PUBLISHABLE", "").strip()
    email = os.environ.get("MYCAR_SB_BOOTSTRAP_EMAIL", "").strip()
    password = os.environ.get("MYCAR_SB_BOOTSTRAP_PASSWORD", "").strip()
    if not all((url, pub, email, password)):
        print("missing bootstrap env", file=sys.stderr)
        return 2
    try:
        auth.assert_no_service_secret(pub)
        data = auth.login_password(url, pub, email, password)
        refresh = data.get("refresh_token")
        if not refresh:
            print("no refresh_token", file=sys.stderr)
            return 3
        user_id = ""
        user = data.get("user")
        if isinstance(user, dict) and user.get("id"):
            user_id = str(user["id"])
        # Solo campos necesarios; nunca access_token ni password
        print(json.dumps({"refresh_token": refresh, "user_id": user_id}, separators=(",", ":")))
        return 0
    except Exception as e:
        print(auth.redact_tokens(str(e)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
