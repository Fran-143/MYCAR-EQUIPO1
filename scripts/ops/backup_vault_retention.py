#!/usr/bin/env python3
"""
MyCar vault 4+1: subir .sql.age + evidencia, verificar, rotar weekly/monthly.

Backends:
  local  — filesystem (pruebas sintéticas; sin red)
  s3     — S3-compatible (Cloudflare R2) vía boto3

Reglas:
  1) Subir y verificar ANTES de borrar.
  2) Nunca borrar la única copia weekly válida.
  3) No tocar monthly al depurar weekly.
  4) dry-run: sin eliminaciones reales.
  5) No imprime credenciales ni connection strings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Protocol, Tuple


STAMP_RE = re.compile(r"(\d{8}_\d{6})")
AGE_SUFFIX = ".sql.age"
EVIDENCE_PREFIX = "backup_evidence_"


@dataclass(frozen=True)
class ObjectRef:
    key: str
    size: int
    etag: Optional[str] = None


class VaultBackend(Protocol):
    def put_file(self, local_path: Path, key: str) -> ObjectRef: ...
    def head(self, key: str) -> ObjectRef: ...
    def get_bytes(self, key: str) -> bytes: ...
    def list_prefix(self, prefix: str) -> List[ObjectRef]: ...
    def delete(self, key: str) -> None: ...
    def copy(self, src_key: str, dst_key: str) -> ObjectRef: ...


class LocalBackend:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        p = self.root / key
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def put_file(self, local_path: Path, key: str) -> ObjectRef:
        dst = self._path(key)
        if dst.exists():
            raise FileExistsError(f"refuse overwrite: {key}")
        shutil.copy2(local_path, dst)
        size = dst.stat().st_size
        return ObjectRef(key=key, size=size)

    def head(self, key: str) -> ObjectRef:
        p = self._path(key)
        if not p.is_file():
            raise FileNotFoundError(key)
        return ObjectRef(key=key, size=p.stat().st_size)

    def get_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def list_prefix(self, prefix: str) -> List[ObjectRef]:
        out: List[ObjectRef] = []
        base = self.root
        if not base.exists():
            return out
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(base).as_posix()
            if rel.startswith(prefix):
                out.append(ObjectRef(key=rel, size=p.stat().st_size))
        return sorted(out, key=lambda o: o.key)

    def delete(self, key: str) -> None:
        p = self._path(key)
        if p.is_file():
            p.unlink()

    def copy(self, src_key: str, dst_key: str) -> ObjectRef:
        src = self._path(src_key)
        if not src.is_file():
            raise FileNotFoundError(src_key)
        dst = self._path(dst_key)
        if dst.exists():
            raise FileExistsError(f"refuse overwrite: {dst_key}")
        shutil.copy2(src, dst)
        return ObjectRef(key=dst_key, size=dst.stat().st_size)


class S3Backend:
    """R2 / S3 via boto3. Credentials from env (never logged)."""

    def __init__(
        self,
        bucket: str,
        endpoint_url: str,
        region: str = "auto",
    ) -> None:
        try:
            import boto3
            from botocore.config import Config
        except ImportError as e:
            raise SystemExit(
                "boto3 requerido para backend s3. pip install boto3"
            ) from e
        self.bucket = bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
            config=Config(signature_version="s3v4"),
        )

    def put_file(self, local_path: Path, key: str) -> ObjectRef:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            raise FileExistsError(f"refuse overwrite: {key}")
        except FileExistsError:
            raise
        except Exception as exc:
            # Expected: 404 Not Found
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            if code not in ("404", "NoSuchKey", "NotFound", ""):
                # head may raise ClientError 404 — continue; other errors abort
                from botocore.exceptions import ClientError

                if isinstance(exc, ClientError):
                    http = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
                    if http != 404:
                        raise
                elif code:
                    raise
        self.client.upload_file(str(local_path), self.bucket, key)
        return self.head(key)

    def head(self, key: str) -> ObjectRef:
        r = self.client.head_object(Bucket=self.bucket, Key=key)
        return ObjectRef(
            key=key,
            size=int(r["ContentLength"]),
            etag=str(r.get("ETag", "")).strip('"') or None,
        )

    def get_bytes(self, key: str) -> bytes:
        r = self.client.get_object(Bucket=self.bucket, Key=key)
        return r["Body"].read()

    def list_prefix(self, prefix: str) -> List[ObjectRef]:
        out: List[ObjectRef] = []
        token = None
        while True:
            kwargs = {"Bucket": self.bucket, "Prefix": prefix}
            if token:
                kwargs["ContinuationToken"] = token
            r = self.client.list_objects_v2(**kwargs)
            for obj in r.get("Contents") or []:
                out.append(
                    ObjectRef(
                        key=obj["Key"],
                        size=int(obj["Size"]),
                        etag=str(obj.get("ETag", "")).strip('"') or None,
                    )
                )
            if not r.get("IsTruncated"):
                break
            token = r.get("NextContinuationToken")
        return sorted(out, key=lambda o: o.key)

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def copy(self, src_key: str, dst_key: str) -> ObjectRef:
        try:
            self.client.head_object(Bucket=self.bucket, Key=dst_key)
            raise FileExistsError(f"refuse overwrite: {dst_key}")
        except FileExistsError:
            raise
        except Exception as exc:
            from botocore.exceptions import ClientError

            if isinstance(exc, ClientError):
                if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 404:
                    raise
            else:
                raise
        self.client.copy_object(
            Bucket=self.bucket,
            Key=dst_key,
            CopySource={"Bucket": self.bucket, "Key": src_key},
        )
        return self.head(dst_key)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_stamp(name: str) -> Optional[str]:
    m = STAMP_RE.search(name)
    return m.group(1) if m else None


def month_of_stamp(stamp: str) -> str:
    # stamp YYYYMMDD_HHMMSS → YYYYMM
    return stamp[:6]


def find_age_and_evidence(source_dir: Path) -> Tuple[Path, Optional[Path]]:
    ages = sorted(source_dir.glob(f"*{AGE_SUFFIX}"))
    if len(ages) != 1:
        raise SystemExit(f"se esperaba exactamente 1 *{AGE_SUFFIX} en {source_dir}, hay {len(ages)}")
    age = ages[0]
    stamp = extract_stamp(age.name)
    evidence = None
    if stamp:
        cand = source_dir / f"{EVIDENCE_PREFIX}{stamp}.txt"
        if cand.is_file():
            evidence = cand
        else:
            evs = sorted(source_dir.glob(f"{EVIDENCE_PREFIX}*.txt"))
            evidence = evs[0] if len(evs) == 1 else None
    return age, evidence


def verify_object(backend: VaultBackend, key: str, expected_sha: str, expected_size: int) -> None:
    meta = backend.head(key)
    if meta.size != expected_size:
        raise SystemExit(f"INTEGRITY_FAIL size {key}: got {meta.size} expected {expected_size}")
    data = backend.get_bytes(key)
    if len(data) != expected_size:
        raise SystemExit(f"INTEGRITY_FAIL download size {key}")
    got = sha256_bytes(data)
    if got.lower() != expected_sha.lower():
        raise SystemExit(f"INTEGRITY_FAIL sha256 {key}: got {got} expected {expected_sha}")


def weekly_age_keys(objects: Iterable[ObjectRef]) -> List[str]:
    keys = []
    for o in objects:
        if o.key.startswith("weekly/") and o.key.endswith(AGE_SUFFIX):
            keys.append(o.key)
    # newest first by stamp in filename
    def sort_key(k: str) -> str:
        return extract_stamp(k) or k

    return sorted(keys, key=sort_key, reverse=True)


def run_vault(
    backend: VaultBackend,
    source_dir: Path,
    *,
    keep_weekly: int = 4,
    dry_run: bool = False,
    skip_upload: bool = False,
) -> dict:
    log: dict = {
        "ok": False,
        "dry_run": dry_run,
        "skip_upload": skip_upload,
        "uploaded": [],
        "verified": [],
        "monthly": None,
        "deleted": [],
        "would_delete": [],
        "errors": [],
    }

    age_path, evidence_path = find_age_and_evidence(source_dir)
    stamp = extract_stamp(age_path.name)
    if not stamp:
        raise SystemExit(f"no se pudo extraer stamp de {age_path.name}")

    age_sha = sha256_file(age_path)
    age_size = age_path.stat().st_size
    if age_size < 32:
        raise SystemExit(f"age demasiado pequeño: {age_size}")

    age_key = f"weekly/{age_path.name}"
    evidence_key = None
    manifest_key = f"evidence/manifest_{stamp}.json"

    if not skip_upload:
        try:
            backend.put_file(age_path, age_key)
            log["uploaded"].append(age_key)
        except FileExistsError:
            # Idempotent: same key already present — verify it matches
            verify_object(backend, age_key, age_sha, age_size)
            log["uploaded"].append(f"{age_key} (exists, verified)")

        if evidence_path and evidence_path.is_file():
            evidence_key = f"evidence/{evidence_path.name}"
            try:
                backend.put_file(evidence_path, evidence_key)
                log["uploaded"].append(evidence_key)
            except FileExistsError:
                log["uploaded"].append(f"{evidence_key} (exists)")

        manifest = {
            "stamp": stamp,
            "age_key": age_key,
            "age_sha256": age_sha,
            "age_bytes": age_size,
            "evidence_key": evidence_key,
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "policy": "4weekly+1monthly",
        }
        tmp = source_dir / f"manifest_{stamp}.json"
        tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        try:
            backend.put_file(tmp, manifest_key)
            log["uploaded"].append(manifest_key)
        except FileExistsError:
            log["uploaded"].append(f"{manifest_key} (exists)")
        finally:
            tmp.unlink(missing_ok=True)

    # Integrity before any delete
    verify_object(backend, age_key, age_sha, age_size)
    log["verified"].append(age_key)

    # Monthly: first successful backup of this month → copy if monthly slot empty
    yyyymm = month_of_stamp(stamp)
    monthly_key = f"monthly/neon_mycar_full_{yyyymm}_monthly.sql.age"
    monthly_objs = [o for o in backend.list_prefix("monthly/") if o.key.endswith(AGE_SUFFIX)]
    monthly_for_month = [o for o in monthly_objs if yyyymm in o.key]
    if not monthly_for_month:
        if dry_run:
            log["monthly"] = f"dry-run would copy → {monthly_key}"
        else:
            try:
                backend.copy(age_key, monthly_key)
                verify_object(backend, monthly_key, age_sha, age_size)
                log["monthly"] = monthly_key
            except FileExistsError:
                log["monthly"] = f"{monthly_key} (exists)"
    else:
        log["monthly"] = f"keep existing {monthly_for_month[0].key}"

    # Retention weekly: keep N newest age objects; never delete last one
    ages = weekly_age_keys(backend.list_prefix("weekly/"))
    if age_key not in ages:
        ages = [age_key] + ages
        ages = weekly_age_keys(
            [ObjectRef(key=k, size=0) for k in ages]
        )

    to_delete = ages[keep_weekly:]
    # Safety: never delete if only one remains after planned deletes
    remaining_after = len(ages) - len(to_delete)
    if remaining_after < 1:
        to_delete = []
        log["errors"].append("skip prune: would leave zero weekly copies")

    for key in to_delete:
        # Never delete monthly path (already scoped to weekly/)
        if key.startswith("monthly/"):
            continue
        if dry_run:
            log["would_delete"].append(key)
        else:
            backend.delete(key)
            log["deleted"].append(key)
            # companion evidence with same stamp (optional)
            st = extract_stamp(key)
            if st:
                for prefix in ("evidence/", "weekly/"):
                    for o in backend.list_prefix(prefix):
                        if st in o.key and o.key != key and not o.key.endswith(AGE_SUFFIX):
                            # only delete evidence/manifest companions, not other ages
                            if "evidence" in o.key or "manifest" in o.key:
                                if dry_run:
                                    log["would_delete"].append(o.key)
                                else:
                                    backend.delete(o.key)
                                    log["deleted"].append(o.key)

    log["ok"] = True
    log["weekly_count"] = len(weekly_age_keys(backend.list_prefix("weekly/"))) if not dry_run else len(ages) - len(log["would_delete"])
    return log


def build_backend(args: argparse.Namespace) -> VaultBackend:
    if args.backend == "local":
        if not args.local_root:
            raise SystemExit("--local-root requerido para backend local")
        return LocalBackend(Path(args.local_root))
    if args.backend == "s3":
        bucket = args.bucket or os.environ.get("R2_BUCKET") or os.environ.get("MYCAR_BACKUP_R2_BUCKET")
        endpoint = args.endpoint or os.environ.get("R2_ENDPOINT") or os.environ.get("MYCAR_BACKUP_R2_ENDPOINT")
        if not bucket or not endpoint:
            raise SystemExit("R2_BUCKET y R2_ENDPOINT (o flags) requeridos para s3")
        # Access keys must already be in AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY
        if not os.environ.get("AWS_ACCESS_KEY_ID") or not os.environ.get("AWS_SECRET_ACCESS_KEY"):
            raise SystemExit("faltan AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY en el entorno")
        return S3Backend(bucket=bucket, endpoint_url=endpoint)
    raise SystemExit(f"backend desconocido: {args.backend}")


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="MyCar backup vault 4+1")
    p.add_argument("--backend", choices=("local", "s3"), default="local")
    p.add_argument("--local-root", help="Raíz del vault local")
    p.add_argument("--bucket", help="Nombre bucket R2/S3")
    p.add_argument("--endpoint", help="Endpoint S3-compatible")
    p.add_argument("--source-dir", required=True, help="Dir con .sql.age (+ evidence)")
    p.add_argument("--keep-weekly", type=int, default=4)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-upload", action="store_true", help="Solo rotar/verificar (tests)")
    p.add_argument("--json-out", help="Escribir resumen JSON")
    args = p.parse_args(argv)

    backend = build_backend(args)
    result = run_vault(
        backend,
        Path(args.source_dir),
        keep_weekly=args.keep_weekly,
        dry_run=args.dry_run,
        skip_upload=args.skip_upload,
    )
    # Resumen sin secretos
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
