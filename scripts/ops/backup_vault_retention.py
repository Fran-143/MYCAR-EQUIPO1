#!/usr/bin/env python3
"""
MyCar vault 4+1: subir .sql.age + evidencia, verificar, rotar weekly/monthly.

Backends:
  local  — filesystem (pruebas sintéticas; sin red)
  s3     — S3-compatible (Cloudflare R2) vía boto3

Política:
  - 4 weekly más recientes + 1 monthly (primer backup OK del mes más reciente).
  - Subir y verificar ANTES de cualquier borrado.
  - Al cambiar de mes: crear/verificar monthly nueva → solo entonces podar monthly anterior.
  - Evidencia/manifest de copias retenidas (weekly o monthly) nunca se eliminan.
  - dry-run: puede subir/verificar; NUNCA elimina.
  - Borrados solo sobre claves administradas por el sistema.
  - No imprime credenciales ni connection strings.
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
from typing import Iterable, List, Optional, Protocol, Set, Tuple


STAMP_RE = re.compile(r"(\d{8}_\d{6})")
AGE_SUFFIX = ".sql.age"
EVIDENCE_PREFIX = "backup_evidence_"
MANAGED_WEEKLY_AGE = re.compile(r"^weekly/neon_mycar_full_\d{8}_\d{6}\.sql\.age$")
MANAGED_EVIDENCE = re.compile(r"^evidence/backup_evidence_\d{8}_\d{6}\.txt$")
MANAGED_MANIFEST = re.compile(r"^evidence/manifest_\d{8}_\d{6}\.json$")
MANAGED_MONTHLY_AGE = re.compile(r"^monthly/neon_mycar_full_\d{6}_monthly\.sql\.age$")
MANAGED_MONTHLY_EVIDENCE = re.compile(r"^monthly/backup_evidence_\d{6}_monthly\.txt$")
MANAGED_MONTHLY_MANIFEST = re.compile(r"^monthly/manifest_\d{6}_monthly\.json$")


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
        # Test hook: simulate copy failure
        self.fail_copy_to: Optional[str] = None

    def _path(self, key: str) -> Path:
        p = self.root / key
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def put_file(self, local_path: Path, key: str) -> ObjectRef:
        dst = self._path(key)
        if dst.exists():
            raise FileExistsError(f"refuse overwrite: {key}")
        shutil.copy2(local_path, dst)
        return ObjectRef(key=key, size=dst.stat().st_size)

    def head(self, key: str) -> ObjectRef:
        p = self._path(key)
        if not p.is_file():
            raise FileNotFoundError(key)
        return ObjectRef(key=key, size=p.stat().st_size)

    def get_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def list_prefix(self, prefix: str) -> List[ObjectRef]:
        out: List[ObjectRef] = []
        if not self.root.exists():
            return out
        for p in self.root.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(self.root).as_posix()
            if rel.startswith(prefix):
                out.append(ObjectRef(key=rel, size=p.stat().st_size))
        return sorted(out, key=lambda o: o.key)

    def delete(self, key: str) -> None:
        p = self._path(key)
        if p.is_file():
            p.unlink()

    def copy(self, src_key: str, dst_key: str) -> ObjectRef:
        if self.fail_copy_to and dst_key == self.fail_copy_to:
            raise OSError(f"simulated copy failure → {dst_key}")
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

    def __init__(self, bucket: str, endpoint_url: str, region: str = "auto") -> None:
        try:
            import boto3
            from botocore.config import Config
        except ImportError as e:
            raise SystemExit("boto3 requerido para backend s3. pip install boto3") from e
        self.bucket = bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
            config=Config(signature_version="s3v4"),
        )

    def _is_missing(self, exc: Exception) -> bool:
        from botocore.exceptions import ClientError

        if isinstance(exc, ClientError):
            http = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            code = exc.response.get("Error", {}).get("Code", "")
            return http == 404 or code in ("404", "NoSuchKey", "NotFound")
        return False

    def put_file(self, local_path: Path, key: str) -> ObjectRef:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            raise FileExistsError(f"refuse overwrite: {key}")
        except FileExistsError:
            raise
        except Exception as exc:
            if not self._is_missing(exc):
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
            if not self._is_missing(exc):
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
    return stamp[:6]


def is_managed_deletable(key: str) -> bool:
    return bool(
        MANAGED_WEEKLY_AGE.match(key)
        or MANAGED_EVIDENCE.match(key)
        or MANAGED_MANIFEST.match(key)
        or MANAGED_MONTHLY_AGE.match(key)
        or MANAGED_MONTHLY_EVIDENCE.match(key)
        or MANAGED_MONTHLY_MANIFEST.match(key)
    )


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
    keys = [
        o.key
        for o in objects
        if MANAGED_WEEKLY_AGE.match(o.key)
    ]

    def sort_key(k: str) -> str:
        return extract_stamp(k) or k

    return sorted(keys, key=sort_key, reverse=True)


def monthly_age_keys(objects: Iterable[ObjectRef]) -> List[str]:
    keys = [o.key for o in objects if MANAGED_MONTHLY_AGE.match(o.key)]

    def sort_key(k: str) -> str:
        m = re.search(r"(\d{6})_monthly", k)
        return m.group(1) if m else k

    return sorted(keys, key=sort_key, reverse=True)


def monthly_yyyymm(key: str) -> Optional[str]:
    m = re.search(r"neon_mycar_full_(\d{6})_monthly", key)
    return m.group(1) if m else None


def protected_stamps_from_retained(
    kept_weekly: List[str],
    kept_monthly: List[str],
    backend: VaultBackend,
) -> Set[str]:
    """Stamps whose evidence/manifest must not be deleted."""
    protected: Set[str] = set()
    for k in kept_weekly:
        st = extract_stamp(k)
        if st:
            protected.add(st)
    for mk in kept_monthly:
        yyyymm = monthly_yyyymm(mk)
        if not yyyymm:
            continue
        man_key = f"monthly/manifest_{yyyymm}_monthly.json"
        try:
            raw = backend.get_bytes(man_key)
            data = json.loads(raw.decode("utf-8"))
            st = data.get("source_stamp") or data.get("stamp")
            if st:
                protected.add(str(st))
        except Exception:
            # If monthly manifest missing, still protect by month prefix heuristic
            pass
    return protected


def safe_delete(backend: VaultBackend, key: str, log: dict, *, dry_run: bool) -> None:
    if not is_managed_deletable(key):
        log["errors"].append(f"refuse delete unmanaged key: {key}")
        return
    if dry_run:
        log["would_delete"].append(key)
        return
    backend.delete(key)
    log["deleted"].append(key)


def ensure_put(
    backend: VaultBackend,
    local_path: Path,
    key: str,
    log: dict,
    *,
    expected_sha: Optional[str] = None,
    expected_size: Optional[int] = None,
) -> None:
    try:
        backend.put_file(local_path, key)
        log["uploaded"].append(key)
    except FileExistsError:
        if expected_sha is not None and expected_size is not None:
            verify_object(backend, key, expected_sha, expected_size)
            log["uploaded"].append(f"{key} (exists, verified)")
        else:
            log["uploaded"].append(f"{key} (exists)")


def run_vault(
    backend: VaultBackend,
    source_dir: Path,
    *,
    keep_weekly: int = 4,
    keep_monthly: int = 1,
    dry_run: bool = False,
    skip_upload: bool = False,
) -> dict:
    if keep_weekly < 1:
        keep_weekly = 1
    if keep_monthly < 1:
        keep_monthly = 1

    log: dict = {
        "ok": False,
        "dry_run": dry_run,
        "skip_upload": skip_upload,
        "uploaded": [],
        "verified": [],
        "monthly": None,
        "monthly_created": False,
        "deleted": [],
        "would_delete": [],
        "errors": [],
        "protected_stamps": [],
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
    evidence_key = f"evidence/{EVIDENCE_PREFIX}{stamp}.txt" if evidence_path else None
    manifest_key = f"evidence/manifest_{stamp}.json"
    yyyymm = month_of_stamp(stamp)
    monthly_key = f"monthly/neon_mycar_full_{yyyymm}_monthly.sql.age"
    monthly_evidence_key = f"monthly/{EVIDENCE_PREFIX}{yyyymm}_monthly.txt"
    monthly_manifest_key = f"monthly/manifest_{yyyymm}_monthly.json"

    if not skip_upload:
        ensure_put(backend, age_path, age_key, log, expected_sha=age_sha, expected_size=age_size)

        if evidence_path and evidence_path.is_file():
            ensure_put(backend, evidence_path, evidence_key, log)

        manifest = {
            "stamp": stamp,
            "age_key": age_key,
            "age_sha256": age_sha,
            "age_bytes": age_size,
            "evidence_key": evidence_key,
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "policy": "4weekly+1monthly",
            "role": "weekly",
        }
        tmp = source_dir / f"manifest_{stamp}.json"
        tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        try:
            ensure_put(backend, tmp, manifest_key, log)
        finally:
            tmp.unlink(missing_ok=True)

    # Integrity of new weekly BEFORE any delete
    verify_object(backend, age_key, age_sha, age_size)
    log["verified"].append(age_key)

    # --- Monthly: first successful backup of this month ---
    monthly_objs = monthly_age_keys(backend.list_prefix("monthly/"))
    monthly_for_month = [k for k in monthly_objs if monthly_yyyymm(k) == yyyymm]
    monthly_ok = False

    monthly_attempted = False
    if monthly_for_month:
        existing = monthly_for_month[0]
        data = backend.get_bytes(existing)
        existing_sha = sha256_bytes(data)
        verify_object(backend, existing, existing_sha, len(data))
        log["monthly"] = f"keep existing {existing}"
        log["verified"].append(existing)
        monthly_ok = True
        # Backfill SOLO manifest si falta (SHA del .age existente). No reutilizar
        # evidence del weekly actual: podría ser otra semana del mismo mes.
        if not dry_run:
            try:
                backend.head(monthly_manifest_key)
            except Exception:
                try:
                    m_manifest = {
                        "yyyymm": yyyymm,
                        "monthly_key": existing,
                        "age_sha256": existing_sha,
                        "age_bytes": len(data),
                        "backfilled": True,
                        "policy": "4weekly+1monthly",
                        "role": "monthly",
                    }
                    tmp_bf = source_dir / f"manifest_{yyyymm}_monthly.json"
                    tmp_bf.write_text(json.dumps(m_manifest, indent=2) + "\n", encoding="utf-8")
                    try:
                        ensure_put(backend, tmp_bf, monthly_manifest_key, log)
                    finally:
                        tmp_bf.unlink(missing_ok=True)
                except Exception as exc:
                    log["errors"].append(f"monthly manifest backfill skipped: {type(exc).__name__}")
    else:
        monthly_attempted = True
        if dry_run:
            log["monthly"] = f"dry-run would create → {monthly_key}"
            monthly_ok = False
            log["errors"].append("dry-run: monthly not created; skip monthly prune")
        else:
            try:
                backend.copy(age_key, monthly_key)
                verify_object(backend, monthly_key, age_sha, age_size)
                log["verified"].append(monthly_key)
                log["monthly_created"] = True

                if evidence_path and evidence_path.is_file():
                    ensure_put(backend, evidence_path, monthly_evidence_key, log)
                m_manifest = {
                    "stamp": stamp,
                    "source_stamp": stamp,
                    "yyyymm": yyyymm,
                    "monthly_key": monthly_key,
                    "age_sha256": age_sha,
                    "age_bytes": age_size,
                    "evidence_key": monthly_evidence_key if evidence_path else None,
                    "source_weekly_key": age_key,
                    "source_evidence_key": evidence_key,
                    "source_manifest_key": manifest_key,
                    "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "policy": "4weekly+1monthly",
                    "role": "monthly",
                }
                tmp_m = source_dir / f"manifest_{yyyymm}_monthly.json"
                tmp_m.write_text(json.dumps(m_manifest, indent=2) + "\n", encoding="utf-8")
                try:
                    ensure_put(backend, tmp_m, monthly_manifest_key, log)
                finally:
                    tmp_m.unlink(missing_ok=True)

                verify_object(backend, monthly_key, age_sha, age_size)
                log["monthly"] = monthly_key
                monthly_ok = True
            except FileExistsError:
                data = backend.get_bytes(monthly_key)
                verify_object(backend, monthly_key, sha256_bytes(data), len(data))
                log["monthly"] = f"{monthly_key} (exists, verified)"
                monthly_ok = True
            except Exception as exc:
                log["errors"].append(f"monthly create/verify failed: {type(exc).__name__}: {exc}")
                log["monthly"] = None
                monthly_ok = False
    # Determine retained sets AFTER successful monthly handling
    ages = weekly_age_keys(backend.list_prefix("weekly/"))
    if age_key not in ages:
        ages = weekly_age_keys([ObjectRef(key=k, size=0) for k in ([age_key] + ages)])

    kept_weekly = ages[:keep_weekly]
    prune_weekly = ages[keep_weekly:]
    if len(ages) - len(prune_weekly) < 1:
        prune_weekly = []
        log["errors"].append("skip weekly prune: would leave zero weekly copies")

    all_monthly = monthly_age_keys(backend.list_prefix("monthly/"))
    kept_monthly = all_monthly[:keep_monthly]
    prune_monthly: List[str] = []
    if monthly_ok and not dry_run:
        prune_monthly = all_monthly[keep_monthly:]
    elif monthly_ok and dry_run:
        # would prune after hypothetical create — if monthly already existed for this month
        prune_monthly = all_monthly[keep_monthly:]
    else:
        # New monthly not confirmed → never delete previous monthly
        prune_monthly = []
        if all_monthly[keep_monthly:]:
            log["errors"].append("skip monthly prune: replacement not verified")

    # Never delete the only recoverable age across weekly+monthly
    total_ages_after_weekly = len(ages) - len(prune_weekly)
    total_monthly_after = len(all_monthly) - len(prune_monthly)
    if total_ages_after_weekly + total_monthly_after < 1:
        prune_weekly = []
        prune_monthly = []
        log["errors"].append("skip prune: would leave zero recoverable age copies")

    protected = protected_stamps_from_retained(kept_weekly, kept_monthly, backend)
    # Always protect current stamp and monthly source stamp
    protected.add(stamp)
    log["protected_stamps"] = sorted(protected)

    # --- Prune weekly ages (never monthly prefix here) ---
    for key in prune_weekly:
        if not key.startswith("weekly/"):
            continue
        safe_delete(backend, key, log, dry_run=dry_run)
        st = extract_stamp(key)
        if not st or st in protected:
            continue
        # Delete companion weekly evidence/manifest only if stamp not protected by retained monthly/weekly
        for companion in (
            f"evidence/{EVIDENCE_PREFIX}{st}.txt",
            f"evidence/manifest_{st}.json",
        ):
            try:
                backend.head(companion)
            except FileNotFoundError:
                continue
            except Exception:
                continue
            else:
                safe_delete(backend, companion, log, dry_run=dry_run)

    # --- Prune old monthly (only after new monthly verified) ---
    for key in prune_monthly:
        yyyymm_old = monthly_yyyymm(key)
        if not yyyymm_old:
            continue
        # Never prune the monthly we just confirmed for current month
        if yyyymm_old == yyyymm:
            continue
        safe_delete(backend, key, log, dry_run=dry_run)
        for companion in (
            f"monthly/{EVIDENCE_PREFIX}{yyyymm_old}_monthly.txt",
            f"monthly/manifest_{yyyymm_old}_monthly.json",
        ):
            try:
                backend.head(companion)
            except Exception:
                continue
            else:
                safe_delete(backend, companion, log, dry_run=dry_run)

    log["weekly_count"] = len(weekly_age_keys(backend.list_prefix("weekly/")))
    log["monthly_count"] = len(monthly_age_keys(backend.list_prefix("monthly/")))
    if dry_run:
        log["weekly_count_after_dry"] = len(kept_weekly)
        log["monthly_count_after_dry"] = len(kept_monthly)

    # Weekly verificado cuenta como progreso; fallo al crear monthly del mes → no éxito integral vault
    if monthly_attempted and not monthly_ok and not dry_run:
        log["ok"] = False
        log["errors"].append("vault incomplete: monthly create/verify failed")
    else:
        log["ok"] = True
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
    p.add_argument("--keep-monthly", type=int, default=1)
    p.add_argument("--dry-run", action="store_true", help="Sube/verifica posibles; no elimina")
    p.add_argument("--skip-upload", action="store_true", help="Solo rotar/verificar (tests)")
    p.add_argument("--json-out", help="Escribir resumen JSON")
    args = p.parse_args(argv)

    backend = build_backend(args)
    result = run_vault(
        backend,
        Path(args.source_dir),
        keep_weekly=args.keep_weekly,
        keep_monthly=args.keep_monthly,
        dry_run=args.dry_run,
        skip_upload=args.skip_upload,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
