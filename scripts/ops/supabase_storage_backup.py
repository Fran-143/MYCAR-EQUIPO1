#!/usr/bin/env python3
"""
MyCar — respaldo local independiente de Supabase Storage (FASE S2).

- Vault: C:\\Proyectos\\MyCarSecure\\SupabaseStorage (configurable)
- Independiente del backup Neon; sin R2; costo $0
- Solo list + download; bloquea upload/delete/write remotos
- Cifrado age (o sintetico en pruebas); SHA-256; manifiestos cifrados
- Incremental, deduplicacion content-addressed, retencion 4+1
- Limites de transferencia por run y mensuales (cuentan fallos/reintentos)
- Dry-run: inventario sin descarga ni borrados
- Real mode OFF por defecto (--allow-real requerido + credenciales)

No imprime tokens, object keys completas ni nombres sensibles.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Protocol, Tuple

DEFAULT_BUCKETS = ("mycar-fotos-privadas", "mycar-documentos-privados")
DEFAULT_MAX_RUN_BYTES = 250 * 1024 * 1024
DEFAULT_MAX_MONTH_BYTES = 1024 * 1024 * 1024
PAGE_SIZE = 100
WEEKLY_KEEP = 4
MONTHLY_KEEP = 1
BLOCKED_METHODS = frozenset({"PUT", "PATCH", "DELETE"})
BLOCKED_PATH_MARKERS = (
    "/object/upload",
    "/bucket",
    "/render/",
)
SNAP_WEEKLY_RE = re.compile(r"^snap_(\d{8}_\d{6})\.json\.age$")
SNAP_MONTHLY_RE = re.compile(r"^snap_(\d{6})_monthly\.json\.age$")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def stamp_now() -> str:
    return utc_now().strftime("%Y%m%d_%H%M%S")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def key_fingerprint(object_key: str) -> str:
    return hashlib.sha256(object_key.encode("utf-8")).hexdigest()[:12]


def redact_msg(msg: str) -> str:
    msg = re.sub(r"sb_secret_[A-Za-z0-9_-]+", "sb_secret_[REDACTED]", msg)
    msg = re.sub(r"eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9._-]+", "jwt_[REDACTED]", msg)
    msg = re.sub(r"(?i)(authorization|apikey|password|token)\s*[:=]\s*\S+", r"\1=[REDACTED]", msg)
    return msg


@dataclass(frozen=True)
class RemoteObjectMeta:
    bucket: str
    key: str
    size: int
    updated_at: Optional[str] = None
    etag: Optional[str] = None
    id: Optional[str] = None

    @property
    def fp(self) -> str:
        return key_fingerprint(self.key)


@dataclass
class ManifestEntry:
    bucket: str
    key: str
    size: int
    content_sha256: str
    age_relpath: str
    age_sha256: str
    updated_at: Optional[str] = None
    etag: Optional[str] = None
    remote_id: Optional[str] = None
    tombstone: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bucket": self.bucket,
            "key": self.key,
            "key_fp": key_fingerprint(self.key),
            "size": self.size,
            "content_sha256": self.content_sha256,
            "age_relpath": self.age_relpath,
            "age_sha256": self.age_sha256,
            "updated_at": self.updated_at,
            "etag": self.etag,
            "remote_id": self.remote_id,
            "tombstone": self.tombstone,
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "ManifestEntry":
        return ManifestEntry(
            bucket=d["bucket"],
            key=d["key"],
            size=int(d["size"]),
            content_sha256=d["content_sha256"],
            age_relpath=d["age_relpath"],
            age_sha256=d["age_sha256"],
            updated_at=d.get("updated_at"),
            etag=d.get("etag"),
            remote_id=d.get("remote_id"),
            tombstone=bool(d.get("tombstone", False)),
        )


class StorageClient(Protocol):
    def list_objects(self, bucket: str, *, page_size: int = PAGE_SIZE) -> List[RemoteObjectMeta]: ...
    def download(self, bucket: str, key: str) -> bytes: ...


class Encryptor(Protocol):
    def encrypt_bytes(self, plaintext: bytes, dest: Path) -> None: ...
    def decrypt_bytes(self, src: Path) -> bytes: ...


class SyntheticEncryptor:
    """Cifrado de prueba. No deja plaintext en el vault."""

    MAGIC = b"MYCAR-SYNTH-AGE1\n"

    def __init__(self, passphrase: str = "mycar-synthetic-test-only") -> None:
        self._key = hashlib.sha256(passphrase.encode("utf-8")).digest()

    def _xor(self, data: bytes) -> bytes:
        key = self._key
        return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

    def encrypt_bytes(self, plaintext: bytes, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = self.MAGIC + struct.pack(">I", len(plaintext)) + self._xor(plaintext)
        tmp = dest.with_suffix(dest.suffix + ".partial")
        tmp.write_bytes(payload)
        tmp.replace(dest)

    def decrypt_bytes(self, src: Path) -> bytes:
        raw = src.read_bytes()
        if not raw.startswith(self.MAGIC):
            raise ValueError("not a synthetic age blob")
        body = raw[len(self.MAGIC) :]
        (n,) = struct.unpack(">I", body[:4])
        return self._xor(body[4 : 4 + n])


class AgeCliEncryptor:
    def __init__(self, recipient: str, identity_path: Optional[Path] = None) -> None:
        if not recipient or not recipient.strip():
            raise ValueError("AGE recipient vacío")
        self.recipient = recipient.strip()
        self.identity_path = identity_path

    def encrypt_bytes(self, plaintext: bytes, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".partial")
        proc = subprocess.run(
            ["age", "-r", self.recipient, "-o", str(tmp)],
            input=plaintext,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            tmp.unlink(missing_ok=True)
            err = (proc.stderr or b"").decode("utf-8", errors="replace")
            raise RuntimeError(f"age encrypt failed: {redact_msg(err)[:200]}")
        tmp.replace(dest)

    def decrypt_bytes(self, src: Path) -> bytes:
        if self.identity_path is None or not self.identity_path.is_file():
            raise RuntimeError("age identity required for decrypt")
        proc = subprocess.run(
            ["age", "-d", "-i", str(self.identity_path), str(src)],
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or b"").decode("utf-8", errors="replace")
            raise RuntimeError(f"age decrypt failed: {redact_msg(err)[:200]}")
        return proc.stdout


def age_available() -> bool:
    try:
        r = subprocess.run(["age", "--version"], capture_output=True, check=False)
        return r.returncode == 0
    except OSError:
        return False


class FakeStorageClient:
    """Almacenamiento en memoria con paginación y fallos inyectables."""

    def __init__(self) -> None:
        self._objs: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.fail_downloads: set[Tuple[str, str]] = set()
        self.download_count = 0
        self.list_count = 0
        self.auth_ok = True
        self.page_size_override: Optional[int] = None

    def put(self, bucket: str, key: str, data: bytes, *, updated_at: Optional[str] = None) -> None:
        self._objs[(bucket, key)] = {
            "data": data,
            "size": len(data),
            "updated_at": updated_at or utc_now().isoformat(),
            "etag": sha256_bytes(data)[:16],
            "id": sha256_bytes(f"{bucket}:{key}".encode())[:32],
        }

    def delete(self, bucket: str, key: str) -> None:
        self._objs.pop((bucket, key), None)

    def list_objects(self, bucket: str, *, page_size: int = PAGE_SIZE) -> List[RemoteObjectMeta]:
        if not self.auth_ok:
            raise PermissionError("auth failed")
        self.list_count += 1
        ps = self.page_size_override or page_size
        items = sorted(
            (
                RemoteObjectMeta(
                    bucket=bucket,
                    key=k,
                    size=int(v["size"]),
                    updated_at=v.get("updated_at"),
                    etag=v.get("etag"),
                    id=v.get("id"),
                )
                for (b, k), v in self._objs.items()
                if b == bucket
            ),
            key=lambda m: m.key,
        )
        out: List[RemoteObjectMeta] = []
        for i in range(0, len(items), ps):
            out.extend(items[i : i + ps])
        return out

    def download(self, bucket: str, key: str) -> bytes:
        if not self.auth_ok:
            raise PermissionError("auth failed")
        if (bucket, key) in self.fail_downloads:
            raise ConnectionError("injected download failure")
        self.download_count += 1
        obj = self._objs.get((bucket, key))
        if obj is None:
            raise FileNotFoundError(f"missing {bucket}/{key_fingerprint(key)}")
        return obj["data"]


class ReadOnlySupabaseClient:
    """Cliente HTTP restringido a list + download de buckets autorizados."""

    def __init__(self, base_url: str, secret: str, allowed_buckets: Iterable[str]) -> None:
        self.base_url = base_url.rstrip("/")
        self._secret = secret
        self.allowed_buckets = frozenset(allowed_buckets)
        if not (secret.startswith("sb_secret_") or secret.startswith("eyJ")):
            raise ValueError("secret format not accepted")

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self._secret}",
            "apikey": self._secret,
            "Content-Type": "application/json",
        }

    def _assert_safe(self, method: str, path: str) -> None:
        m = method.upper()
        if m in BLOCKED_METHODS:
            raise PermissionError(f"blocked method {m}")
        low = path.lower()
        if m == "POST":
            if "/storage/v1/object/list/" not in low:
                raise PermissionError("POST only allowed for object list")
            return
        if m == "GET":
            if "/storage/v1/object/" not in low:
                raise PermissionError("GET only allowed for object download")
            if "/object/list/" in low:
                return
            for marker in BLOCKED_PATH_MARKERS:
                if marker in low:
                    raise PermissionError("blocked path marker")
            return
        raise PermissionError(f"method not allowed: {m}")

    def _request(self, method: str, path: str, body: Optional[bytes] = None) -> bytes:
        self._assert_safe(method, path)
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, data=body, method=method.upper(), headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"http_{e.code}") from None
        except urllib.error.URLError as e:
            raise ConnectionError(redact_msg(str(e.reason))) from None

    def list_objects(self, bucket: str, *, page_size: int = PAGE_SIZE) -> List[RemoteObjectMeta]:
        if bucket not in self.allowed_buckets:
            raise PermissionError("bucket not allowed")
        out: List[RemoteObjectMeta] = []
        offset = 0
        while True:
            payload = json.dumps(
                {
                    "prefix": "",
                    "limit": page_size,
                    "offset": offset,
                    "sortBy": {"column": "name", "order": "asc"},
                }
            ).encode("utf-8")
            raw = self._request("POST", f"/storage/v1/object/list/{bucket}", payload)
            items = json.loads(raw.decode("utf-8"))
            if not isinstance(items, list):
                raise RuntimeError("unexpected list payload")
            if not items:
                break
            for it in items:
                name = it.get("name") or it.get("key")
                if not name or str(name).endswith("/"):
                    continue
                meta = it.get("metadata") or {}
                size = meta.get("size")
                if size is None:
                    size = it.get("size") or 0
                out.append(
                    RemoteObjectMeta(
                        bucket=bucket,
                        key=str(name),
                        size=int(size or 0),
                        updated_at=it.get("updated_at") or meta.get("lastModified"),
                        etag=meta.get("eTag") or meta.get("etag") or it.get("etag"),
                        id=it.get("id"),
                    )
                )
            if len(items) < page_size:
                break
            offset += page_size
        return out

    def download(self, bucket: str, key: str) -> bytes:
        if bucket not in self.allowed_buckets:
            raise PermissionError("bucket not allowed")
        parts = "/".join(urllib.request.quote(p, safe="") for p in key.split("/"))
        return self._request("GET", f"/storage/v1/object/{bucket}/{parts}")


@dataclass
class EgressMeter:
    max_run_bytes: int
    max_month_bytes: int
    run_bytes: int = 0
    month_key: str = field(default_factory=lambda: utc_now().strftime("%Y%m"))
    month_bytes: int = 0
    paused: bool = False
    path: Optional[Path] = None

    @classmethod
    def load(cls, path: Path, max_run: int, max_month: int) -> "EgressMeter":
        m = cls(max_run_bytes=max_run, max_month_bytes=max_month, path=path)
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                stored_month = data.get("month_key") or m.month_key
                if stored_month == m.month_key:
                    m.month_bytes = int(data.get("month_bytes", 0))
            except (json.JSONDecodeError, OSError, ValueError, TypeError):
                pass
        return m

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                {
                    "month_key": self.month_key,
                    "month_bytes": self.month_bytes,
                    "last_run_bytes": self.run_bytes,
                    "updated_utc": utc_now().isoformat(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def can_download(self, nbytes: int) -> bool:
        if self.paused:
            return False
        if self.run_bytes + nbytes > self.max_run_bytes:
            return False
        if self.month_bytes + nbytes > self.max_month_bytes:
            return False
        return True

    def record(self, nbytes: int) -> None:
        n = max(0, int(nbytes))
        self.run_bytes += n
        self.month_bytes += n
        if self.run_bytes >= self.max_run_bytes or self.month_bytes >= self.max_month_bytes:
            self.paused = True
        self.save()


class RunMutex:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._fh: Any = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self.path, "a+", encoding="utf-8")
        try:
            if os.name == "nt":
                import msvcrt

                self._fh.seek(0)
                msvcrt.locking(self._fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            try:
                self._fh.close()
            except OSError:
                pass
            self._fh = None
            raise RuntimeError("another backup run is active (mutex)") from e
        self._fh.seek(0)
        self._fh.truncate()
        self._fh.write(json.dumps({"pid": os.getpid(), "started_utc": utc_now().isoformat()}))
        self._fh.flush()

    def release(self) -> None:
        if self._fh is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                self._fh.seek(0)
                try:
                    msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            else:
                import fcntl

                fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            self._fh.close()
        except OSError:
            pass
        self._fh = None


def object_age_relpath(content_sha: str) -> str:
    return f"objects/{content_sha[:2]}/{content_sha}.age"


def metadata_suggests_change(prev: ManifestEntry, remote: RemoteObjectMeta) -> bool:
    """Heurística: cualquier discrepancia de metadatos obliga a re-descargar.

    No se confía solo en size o ETag; si falta algún campo, se asume posible cambio
    salvo que remote_id + size + etag + updated_at coincidan todos.
    """
    if prev.tombstone:
        return True
    if prev.size != remote.size:
        return True
    if prev.etag and remote.etag and prev.etag != remote.etag:
        return True
    if prev.updated_at and remote.updated_at and prev.updated_at != remote.updated_at:
        return True
    if prev.remote_id and remote.id and prev.remote_id != remote.id:
        return True
    # Metadatos incompletos en remoto o local → no asumir igualdad
    if remote.etag is None or remote.updated_at is None:
        if prev.size == remote.size and prev.etag == remote.etag and prev.updated_at == remote.updated_at:
            return False
        return True
    return False


class StorageBackupEngine:
    def __init__(
        self,
        vault_root: Path,
        client: StorageClient,
        encryptor: Encryptor,
        buckets: Iterable[str] = DEFAULT_BUCKETS,
        *,
        max_run_bytes: int = DEFAULT_MAX_RUN_BYTES,
        max_month_bytes: int = DEFAULT_MAX_MONTH_BYTES,
        dry_run: bool = False,
        page_size: int = PAGE_SIZE,
        max_retries: int = 3,
    ) -> None:
        self.vault = vault_root
        self.client = client
        self.encryptor = encryptor
        self.buckets = list(buckets)
        self.dry_run = dry_run
        self.page_size = page_size
        self.max_retries = max_retries
        self.objects_dir = self.vault / "objects"
        self.weekly_dir = self.vault / "snapshots" / "weekly"
        self.monthly_dir = self.vault / "snapshots" / "monthly"
        self.staging_dir = self.vault / "snapshots" / "staging"
        self.state_dir = self.vault / "state"
        self.registry_dir = self.vault / "registry"
        self.quarantine_dir = self.vault / "quarantine"
        self.meter = EgressMeter.load(
            self.state_dir / "egress_meter.json", max_run_bytes, max_month_bytes
        )
        self.log: Dict[str, Any] = {
            "status": "init",
            "dry_run": dry_run,
            "downloaded": 0,
            "reused": 0,
            "tombstones": 0,
            "errors": [],
            "egress_run_bytes": 0,
            "egress_month_bytes": 0,
            "paused_egress": False,
            "snapshot": None,
        }

    def ensure_layout(self) -> None:
        for d in (
            self.objects_dir,
            self.weekly_dir,
            self.monthly_dir,
            self.staging_dir,
            self.state_dir,
            self.registry_dir,
            self.quarantine_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)

    def _registry_append(self, line: str) -> None:
        path = self.registry_dir / "sync_log.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip() + "\n")

    def load_latest_manifest(self) -> Optional[Dict[str, Any]]:
        snaps = sorted(self.weekly_dir.glob("snap_*.json.age"), reverse=True)
        if not snaps:
            return None
        raw = self.encryptor.decrypt_bytes(snaps[0])
        return json.loads(raw.decode("utf-8"))

    def index_from_manifest(self, man: Optional[Dict[str, Any]]) -> Dict[Tuple[str, str], ManifestEntry]:
        out: Dict[Tuple[str, str], ManifestEntry] = {}
        if not man:
            return out
        for item in man.get("objects", []):
            e = ManifestEntry.from_dict(item)
            out[(e.bucket, e.key)] = e
        return out

    def _load_checkpoint(self) -> Dict[str, Any]:
        p = self.state_dir / "checkpoint.json"
        if not p.is_file():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _save_checkpoint(self, data: Dict[str, Any]) -> None:
        p = self.state_dir / "checkpoint.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(p)

    def _clear_checkpoint(self) -> None:
        p = self.state_dir / "checkpoint.json"
        p.unlink(missing_ok=True)

    def _store_object_encrypted(self, content: bytes, content_sha: str) -> Tuple[str, str]:
        rel = object_age_relpath(content_sha)
        dest = self.vault / rel
        if dest.is_file():
            try:
                plain = self.encryptor.decrypt_bytes(dest)
                if sha256_bytes(plain) == content_sha:
                    return rel, sha256_file(dest)
            except Exception:  # noqa: BLE001 — blob corrupto → cuarentena
                pass
            q = self.quarantine_dir / f"{content_sha}_{stamp_now()}.age"
            dest.replace(q)
        if self.dry_run:
            return rel, "dry-run"
        self.encryptor.encrypt_bytes(content, dest)
        age_sha = sha256_file(dest)
        plain = self.encryptor.decrypt_bytes(dest)
        if sha256_bytes(plain) != content_sha:
            q = self.quarantine_dir / f"{content_sha}.age"
            dest.replace(q)
            raise RuntimeError(f"integrity decrypt mismatch fp={content_sha[:12]}")
        return rel, age_sha

    def _download_with_retries(self, meta: RemoteObjectMeta) -> bytes:
        last_err: Optional[BaseException] = None
        declared = max(meta.size, 1)
        for attempt in range(1, self.max_retries + 1):
            if not self.meter.can_download(declared):
                self.meter.paused = True
                raise RuntimeError("egress limit reached")
            try:
                data = self.client.download(meta.bucket, meta.key)
                # Contabilizar bytes reales descargados
                self.meter.record(len(data))
                return data
            except Exception as e:  # noqa: BLE001 — reintento controlado
                last_err = e
                # Fallos y reintentos también consumen cuota (tamaño declarado)
                self.meter.record(declared)
                if attempt >= self.max_retries:
                    break
        assert last_err is not None
        raise last_err

    def inventory(self) -> List[RemoteObjectMeta]:
        all_meta: List[RemoteObjectMeta] = []
        for bucket in self.buckets:
            all_meta.extend(self.client.list_objects(bucket, page_size=self.page_size))
        return all_meta

    def run(self, *, stamp: Optional[str] = None) -> Dict[str, Any]:
        self.ensure_layout()
        mutex = RunMutex(self.state_dir / "run.lock")
        mutex.acquire()
        try:
            return self._run_locked(stamp=stamp or stamp_now())
        finally:
            mutex.release()

    def _run_locked(self, *, stamp: str) -> Dict[str, Any]:
        self.log = {
            "status": "init",
            "dry_run": self.dry_run,
            "downloaded": 0,
            "reused": 0,
            "tombstones": 0,
            "errors": [],
            "egress_run_bytes": 0,
            "egress_month_bytes": 0,
            "paused_egress": False,
            "snapshot": None,
            "stamp": stamp,
        }
        # Contador de run: reiniciar bytes de esta ejecución (mensual se conserva)
        self.meter.run_bytes = 0
        self.meter.paused = False
        try:
            remote = self.inventory()
        except PermissionError as e:
            self.log["status"] = "auth_failed"
            self.log["errors"].append(redact_msg(str(e)))
            self._registry_append(
                f"{utc_now().isoformat()},status=auth_failed,dry_run={self.dry_run}"
            )
            return self.log

        prev_man = self.load_latest_manifest()
        prev_idx = self.index_from_manifest(prev_man)
        checkpoint = self._load_checkpoint()
        done_fps = set(checkpoint.get("done_fps", []))

        entries: List[ManifestEntry] = []
        remote_keys = {(m.bucket, m.key) for m in remote}

        for meta in remote:
            fp = meta.fp
            prev = prev_idx.get((meta.bucket, meta.key))
            need_download = True
            if prev and not prev.tombstone and not metadata_suggests_change(prev, meta):
                # Metadatos coherentes: reutilizar objeto local si el .age existe
                age_path = self.vault / prev.age_relpath
                if age_path.is_file() and (self.dry_run or sha256_file(age_path) == prev.age_sha256):
                    entries.append(prev)
                    self.log["reused"] += 1
                    need_download = False
                else:
                    need_download = True

            if not need_download:
                continue

            if self.dry_run:
                # Inventario: no descarga
                entries.append(
                    ManifestEntry(
                        bucket=meta.bucket,
                        key=meta.key,
                        size=meta.size,
                        content_sha256=prev.content_sha256 if prev else "dry-run-pending",
                        age_relpath=prev.age_relpath if prev else object_age_relpath("0" * 64),
                        age_sha256=prev.age_sha256 if prev else "dry-run",
                        updated_at=meta.updated_at,
                        etag=meta.etag,
                        remote_id=meta.id,
                        tombstone=False,
                    )
                )
                continue

            if fp in done_fps and prev and (self.vault / prev.age_relpath).is_file():
                # Reanudación: ya completado en run parcial
                entries.append(prev)
                self.log["reused"] += 1
                continue

            if not self.meter.can_download(max(meta.size, 1)):
                self.meter.paused = True
                self.log["status"] = "paused_egress"
                self.log["paused_egress"] = True
                self.log["errors"].append("egress limit — run paused; snapshot not published")
                self._save_checkpoint(
                    {
                        "stamp": stamp,
                        "done_fps": sorted(done_fps),
                        "paused_utc": utc_now().isoformat(),
                    }
                )
                self._finalize_meter()
                self._registry_append(
                    f"{utc_now().isoformat()},status=paused_egress,run_bytes={self.meter.run_bytes},"
                    f"month_bytes={self.meter.month_bytes},dry_run={self.dry_run}"
                )
                return self.log

            try:
                data = self._download_with_retries(meta)
            except Exception as e:  # noqa: BLE001
                self.log["errors"].append(f"download_fail fp={fp} err={redact_msg(str(e))[:120]}")
                self._save_checkpoint({"stamp": stamp, "done_fps": sorted(done_fps)})
                self.log["status"] = "partial_failure"
                self._finalize_meter()
                self._registry_append(
                    f"{utc_now().isoformat()},status=partial_failure,fp={fp},dry_run={self.dry_run}"
                )
                return self.log

            content_sha = sha256_bytes(data)
            if meta.size > 0 and len(data) != meta.size:
                # Metadato size no fiable → no fallar, pero registrar
                self.log["errors"].append(f"size_mismatch fp={fp} meta={meta.size} actual={len(data)}")

            try:
                age_rel, age_sha = self._store_object_encrypted(data, content_sha)
            except Exception as e:  # noqa: BLE001
                self.log["errors"].append(f"encrypt_fail fp={fp} err={redact_msg(str(e))[:120]}")
                self.log["status"] = "partial_failure"
                self._save_checkpoint({"stamp": stamp, "done_fps": sorted(done_fps)})
                self._finalize_meter()
                return self.log

            entries.append(
                ManifestEntry(
                    bucket=meta.bucket,
                    key=meta.key,
                    size=len(data),
                    content_sha256=content_sha,
                    age_relpath=age_rel,
                    age_sha256=age_sha,
                    updated_at=meta.updated_at,
                    etag=meta.etag or sha256_bytes(data)[:16],
                    remote_id=meta.id,
                    tombstone=False,
                )
            )
            done_fps.add(fp)
            self.log["downloaded"] += 1
            self._save_checkpoint({"stamp": stamp, "done_fps": sorted(done_fps)})

        # Tombstones: estaban en snapshot previo, ausentes en remoto
        for (bucket, key), prev in prev_idx.items():
            if (bucket, key) in remote_keys:
                continue
            tomb = ManifestEntry(
                bucket=bucket,
                key=key,
                size=prev.size,
                content_sha256=prev.content_sha256,
                age_relpath=prev.age_relpath,
                age_sha256=prev.age_sha256,
                updated_at=prev.updated_at,
                etag=prev.etag,
                remote_id=prev.remote_id,
                tombstone=True,
            )
            entries.append(tomb)
            self.log["tombstones"] += 1

        if self.dry_run:
            self.log["status"] = "dry_run_ok"
            self.log["inventory_count"] = len(remote)
            self._finalize_meter()
            self._registry_append(
                f"{utc_now().isoformat()},status=dry_run_ok,inventory={len(remote)},"
                f"reused={self.log['reused']},tombstones={self.log['tombstones']}"
            )
            return self.log

        # Publicar snapshot solo si completo
        manifest = {
            "stamp": stamp,
            "created_utc": utc_now().isoformat(),
            "complete": True,
            "buckets": self.buckets,
            "object_count": len(entries),
            "objects": [e.to_dict() for e in entries],
        }
        if not self._verify_manifest_objects(entries):
            self.log["status"] = "integrity_failed"
            self.log["errors"].append("manifest object verification failed — snapshot not published")
            self._finalize_meter()
            self._registry_append(f"{utc_now().isoformat()},status=integrity_failed,stamp={stamp}")
            return self.log

        staging = self.staging_dir / f"snap_{stamp}.json.age"
        self.encryptor.encrypt_bytes(json.dumps(manifest, indent=2).encode("utf-8"), staging)
        # Verificar round-trip del manifiesto
        roundtrip = json.loads(self.encryptor.decrypt_bytes(staging).decode("utf-8"))
        if not roundtrip.get("complete") or roundtrip.get("stamp") != stamp:
            staging.unlink(missing_ok=True)
            self.log["status"] = "manifest_verify_failed"
            self._finalize_meter()
            return self.log

        final = self.weekly_dir / f"snap_{stamp}.json.age"
        staging.replace(final)
        self.log["snapshot"] = final.name

        self._update_monthly(stamp, final)
        self._retain_and_gc()
        self._clear_checkpoint()
        self.log["status"] = "ok"
        self._finalize_meter()
        self._registry_append(
            f"{utc_now().isoformat()},status=ok,stamp={stamp},downloaded={self.log['downloaded']},"
            f"reused={self.log['reused']},tombstones={self.log['tombstones']},"
            f"run_bytes={self.meter.run_bytes},month_bytes={self.meter.month_bytes}"
        )
        return self.log

    def _finalize_meter(self) -> None:
        self.log["egress_run_bytes"] = self.meter.run_bytes
        self.log["egress_month_bytes"] = self.meter.month_bytes
        self.log["paused_egress"] = self.meter.paused
        self.meter.save()

    def _verify_manifest_objects(self, entries: List[ManifestEntry]) -> bool:
        for e in entries:
            if e.tombstone:
                # Tombstone: el blob local debe seguir existiendo mientras haya refs
                p = self.vault / e.age_relpath
                if not p.is_file():
                    self.log["errors"].append(f"missing tombstone blob fp={key_fingerprint(e.key)}")
                    return False
                continue
            p = self.vault / e.age_relpath
            if not p.is_file():
                self.log["errors"].append(f"missing object blob sha={e.content_sha256[:12]}")
                return False
            if sha256_file(p) != e.age_sha256:
                self.log["errors"].append(f"age sha mismatch sha={e.content_sha256[:12]}")
                return False
        return True

    def _update_monthly(self, stamp: str, weekly_path: Path) -> None:
        yyyymm = stamp[:6]
        monthly_name = f"snap_{yyyymm}_monthly.json.age"
        monthly_path = self.monthly_dir / monthly_name
        if monthly_path.is_file():
            return
        # Primer snapshot OK del mes → copia del manifiesto weekly
        data = weekly_path.read_bytes()
        tmp = monthly_path.with_suffix(monthly_path.suffix + ".partial")
        tmp.write_bytes(data)
        tmp.replace(monthly_path)

    def _all_retained_entries(self) -> List[ManifestEntry]:
        entries: List[ManifestEntry] = []
        for folder in (self.weekly_dir, self.monthly_dir):
            for snap in folder.glob("snap_*.json.age"):
                try:
                    man = json.loads(self.encryptor.decrypt_bytes(snap).decode("utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                for item in man.get("objects", []):
                    entries.append(ManifestEntry.from_dict(item))
        return entries

    def _retain_and_gc(self) -> None:
        weeklies = sorted(
            [p for p in self.weekly_dir.glob("snap_*.json.age") if SNAP_WEEKLY_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        prune_w = weeklies[WEEKLY_KEEP:]
        monthlies = sorted(
            [p for p in self.monthly_dir.glob("snap_*.json.age") if SNAP_MONTHLY_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        prune_m = monthlies[MONTHLY_KEEP:]

        # Primero: determinar blobs referenciados por snapshots que SE CONSERVAN
        keep_snaps = weeklies[:WEEKLY_KEEP] + monthlies[:MONTHLY_KEEP]
        referenced: set[str] = set()
        for snap in keep_snaps:
            try:
                man = json.loads(self.encryptor.decrypt_bytes(snap).decode("utf-8"))
            except Exception:  # noqa: BLE001
                continue
            for item in man.get("objects", []):
                referenced.add(item["age_relpath"])

        # Verificar integridad de blobs referenciados antes de borrar snapshots
        for rel in referenced:
            p = self.vault / rel
            if not p.is_file():
                self.log["errors"].append(f"gc abort: missing ref {rel[:40]}")
                return

        if self.dry_run:
            self.log["would_prune_weekly"] = [p.name for p in prune_w]
            self.log["would_prune_monthly"] = [p.name for p in prune_m]
            return

        for p in prune_w + prune_m:
            p.unlink(missing_ok=True)

        # GC objetos sin referencias
        for age_file in self.objects_dir.rglob("*.age"):
            rel = age_file.relative_to(self.vault).as_posix()
            if rel not in referenced:
                age_file.unlink(missing_ok=True)

    def restore_object(
        self, bucket: str, key: str, dest: Path, *, snapshot: Optional[str] = None
    ) -> str:
        """Restaura un objeto a dest (laboratorio). Devuelve content_sha256."""
        man: Optional[Dict[str, Any]] = None
        if snapshot:
            path = self.weekly_dir / snapshot
            if not path.is_file():
                path = self.monthly_dir / snapshot
            man = json.loads(self.encryptor.decrypt_bytes(path).decode("utf-8"))
        else:
            man = self.load_latest_manifest()
        if not man:
            raise FileNotFoundError("no snapshot")
        entry = None
        for item in man["objects"]:
            if item["bucket"] == bucket and item["key"] == key:
                entry = ManifestEntry.from_dict(item)
                break
        if entry is None:
            raise FileNotFoundError(f"key not in snapshot fp={key_fingerprint(key)}")
        plain = self.encryptor.decrypt_bytes(self.vault / entry.age_relpath)
        if sha256_bytes(plain) != entry.content_sha256:
            raise RuntimeError("restore integrity failed")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(plain)
        return entry.content_sha256


def apply_windows_acl_hint(path: Path) -> None:
    """Mejor esfuerzo: icacls restringido al usuario actual (Windows)."""
    if os.name != "nt":
        return
    try:
        user = os.environ.get("USERNAME") or ""
        if not user:
            return
        subprocess.run(
            [
                "icacls",
                str(path),
                "/inheritance:r",
                "/grant:r",
                f"{user}:(OI)(CI)F",
                "SYSTEM:(OI)(CI)F",
                "Administrators:(OI)(CI)F",
            ],
            capture_output=True,
            check=False,
        )
    except OSError:
        pass


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="MyCar Supabase Storage local backup (S2)")
    p.add_argument(
        "--vault-root",
        default=r"C:\Proyectos\MyCarSecure\SupabaseStorage",
        help="Raíz del vault local",
    )
    p.add_argument("--buckets", default=",".join(DEFAULT_BUCKETS))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--synthetic", action="store_true", help="Modo prueba (FakeStorage; sin red)")
    p.add_argument(
        "--allow-real",
        action="store_true",
        help="Permite cliente real (OFF por defecto; requiere credenciales)",
    )
    p.add_argument("--max-run-bytes", type=int, default=DEFAULT_MAX_RUN_BYTES)
    p.add_argument("--max-month-bytes", type=int, default=DEFAULT_MAX_MONTH_BYTES)
    p.add_argument("--page-size", type=int, default=PAGE_SIZE)
    p.add_argument("--age-recipient", default=os.environ.get("MYCAR_SUPABASE_AGE_RECIPIENT", ""))
    p.add_argument(
        "--age-identity",
        default=os.environ.get("MYCAR_SUPABASE_AGE_IDENTITY", ""),
        help="Ruta a identidad age (solo restore/lab)",
    )
    p.add_argument("--use-synthetic-crypto", action="store_true", help="Forzar SyntheticEncryptor")
    p.add_argument("--stamp", default="", help="Stamp fijo (pruebas)")
    p.add_argument("--apply-acl", action="store_true")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    vault = Path(args.vault_root)
    buckets = [b.strip() for b in args.buckets.split(",") if b.strip()]

    if not args.synthetic and not args.allow_real:
        print(
            "REFUSE: real mode disabled. Use --synthetic for tests or "
            "--allow-real after explicit authorization.",
            file=sys.stderr,
        )
        return 2

    encryptor: Encryptor
    if args.allow_real and not args.synthetic:
        if args.use_synthetic_crypto:
            encryptor = SyntheticEncryptor()
        elif not args.age_recipient:
            print("REFUSE: real backup requires --age-recipient", file=sys.stderr)
            return 2
        elif not age_available():
            print("REFUSE: age CLI not found", file=sys.stderr)
            return 2
        else:
            identity = Path(args.age_identity) if args.age_identity else None
            encryptor = AgeCliEncryptor(args.age_recipient, identity)
    else:
        encryptor = SyntheticEncryptor()

    client: StorageClient
    if args.synthetic:
        client = FakeStorageClient()
        print("SYNTHETIC_EMPTY: use test_supabase_storage_backup.py for fixtures", file=sys.stderr)
    else:
        url = os.environ.get("MYCAR_SUPABASE_BACKUP_URL", "").strip()
        secret = os.environ.get("MYCAR_SUPABASE_BACKUP_SECRET", "").strip()
        if not url or not secret:
            print("REFUSE: missing MYCAR_SUPABASE_BACKUP_URL/SECRET in env", file=sys.stderr)
            return 2
        client = ReadOnlySupabaseClient(url, secret, buckets)

    engine = StorageBackupEngine(
        vault,
        client,
        encryptor,
        buckets,
        max_run_bytes=args.max_run_bytes,
        max_month_bytes=args.max_month_bytes,
        dry_run=args.dry_run,
        page_size=args.page_size,
    )
    if args.apply_acl:
        apply_windows_acl_hint(vault)

    result = engine.run(stamp=args.stamp or None)
    # Salida segura (sin keys/secrets)
    safe = {
        k: result[k]
        for k in (
            "status",
            "dry_run",
            "stamp",
            "downloaded",
            "reused",
            "tombstones",
            "egress_run_bytes",
            "egress_month_bytes",
            "paused_egress",
            "snapshot",
            "inventory_count",
            "errors",
        )
        if k in result
    }
    print(json.dumps(safe, indent=2))
    status = result.get("status")
    if status in ("ok", "dry_run_ok"):
        return 0
    if status == "paused_egress":
        return 3
    if status == "auth_failed":
        return 4
    return 1


if __name__ == "__main__":
    sys.exit(main())
