#!/usr/bin/env python3
"""
Restore drill local: descifra 1 objeto del último snapshot weekly y verifica SHA-256.
No toca Supabase remoto. Sin service_role.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import supabase_storage_backup as m  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--vault-root", default=r"C:\Proyectos\MyCarSecure\SupabaseStorage")
    p.add_argument(
        "--age-identity",
        default=os.path.join(
            os.path.expanduser("~"), "MyCarSecure", "mycar-supabase-storage-age.key"
        ),
    )
    p.add_argument(
        "--age-recipient",
        default="",
        help="Opcional; se lee del .recipient.txt si vacío",
    )
    args = p.parse_args()
    vault = Path(args.vault_root)
    identity = Path(args.age_identity)
    recip = args.age_recipient.strip()
    if not recip:
        rf = Path(os.path.expanduser("~")) / "MyCarSecure" / "mycar-supabase-storage-age.recipient.txt"
        recip = rf.read_text(encoding="utf-8").strip()
    if not identity.is_file():
        print("REFUSE: missing age identity", file=sys.stderr)
        return 2
    if not recip.startswith("age1"):
        print("REFUSE: bad recipient", file=sys.stderr)
        return 2

    enc = m.AgeCliEncryptor(recip, identity)
    # Cliente fake: restore solo lee vault local
    eng = m.StorageBackupEngine(vault, m.FakeStorageClient(), enc, list(m.DEFAULT_BUCKETS))
    man = eng.load_latest_manifest()
    if not man or not man.get("complete"):
        print("REFUSE: no complete snapshot", file=sys.stderr)
        return 3
    objs = [o for o in man.get("objects", []) if not o.get("tombstone")]
    if not objs:
        print("REFUSE: empty manifest", file=sys.stderr)
        return 3
    # Elegir el más pequeño para drill rápido
    objs.sort(key=lambda o: int(o.get("size") or 0))
    target = objs[0]
    bucket = target["bucket"]
    key = target["key"]
    key_fp = m.key_fingerprint(key)
    with tempfile.TemporaryDirectory(prefix="mycar-sb-restore-") as td:
        dest = Path(td) / "restored.bin"
        sha = eng.restore_object(bucket, key, dest)
        if sha != target["content_sha256"]:
            print(json.dumps({"ok": False, "error": "sha_mismatch", "key_fp": key_fp}))
            return 1
        if dest.stat().st_size != int(target["size"]):
            print(json.dumps({"ok": False, "error": "size_mismatch", "key_fp": key_fp}))
            return 1
        # Re-cifrar lab con misma identity para cerrar el ciclo age
        lab_age = Path(td) / "rewrap.age"
        enc.encrypt_bytes(dest.read_bytes(), lab_age)
        roundtrip = enc.decrypt_bytes(lab_age)
        if m.sha256_bytes(roundtrip) != sha:
            print(json.dumps({"ok": False, "error": "rewrap_mismatch", "key_fp": key_fp}))
            return 1
        print(
            json.dumps(
                {
                    "ok": True,
                    "snapshot_stamp": man.get("stamp"),
                    "object_count": len(objs),
                    "restored_key_fp": key_fp,
                    "restored_size": int(target["size"]),
                    "sha256_ok": True,
                    "age_roundtrip_ok": True,
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
