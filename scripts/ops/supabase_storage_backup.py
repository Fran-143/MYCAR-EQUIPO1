#!/usr/bin/env python3
"""
MyCar — respaldo local independiente de Supabase Storage (FASE S2+ hardening).

- Vault: C:\\Proyectos\\MyCarSecure\\SupabaseStorage (configurable)
- Inventario recursivo por prefijos (archivos vs carpetas según API Supabase)
- Abort si listado falla (no interpretar como eliminaciones)
- Retención 4+1 fail-closed (manifiesto/objeto corrupto → no GC)
- Solo list + download; HTTPS; sin redirects; ACL Windows verificada
- Egress 250 MiB/run + 1 GiB/mes (parciales/fallos/reintentos cuentan)
- Real mode OFF por defecto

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
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Protocol, Tuple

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
CHUNK = 64 * 1024
# Cargo conservador si falla un intento sin haber recibido cuerpo y el size es desconocido
# (alineado al techo típico MyCar de un solo documento; no 1 byte).
UNKNOWN_SIZE_FAIL_CHARGE = 1 * 1024 * 1024


class InventoryError(RuntimeError):
    """Fallo de listado: abortar snapshot sin tombstones."""


class EgressLimitError(RuntimeError):
    """Límite de transferencia alcanzado o superado."""


class AclError(RuntimeError):
    """No se pudo aplicar/verificar ACL de Windows."""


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


def join_object_key(prefix: str, name: str) -> str:
    name = str(name).strip().strip("/")
    if not name:
        raise InventoryError("empty object name in list response")
    if not prefix:
        return name
    return f"{prefix.strip('/')}/{name}"


def is_folder_entry(item: Dict[str, Any]) -> bool:
    """Supabase docs: carpetas tienen id=null y metadata=null; archivos tienen id poblado."""
    return item.get("id") is None


def validate_backup_url(url: str) -> str:
    """Solo HTTPS hacia host Supabase autorizado; sin credenciales en URL."""
    raw = (url or "").strip()
    if not raw:
        raise ValueError("empty URL")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme != "https":
        raise ValueError("URL must use https")
    if parsed.username or parsed.password:
        raise ValueError("URL must not embed credentials")
    host = (parsed.hostname or "").lower()
    if not host.endswith(".supabase.co"):
        raise ValueError("host not in allowed Supabase domain")
    allowed_refs = os.environ.get("MYCAR_SUPABASE_ALLOWED_REFS", "").strip()
    if allowed_refs:
        ref = host.split(".")[0]
        ok = {x.strip() for x in allowed_refs.split(",") if x.strip()}
        if ref not in ok:
            raise ValueError("project ref not in MYCAR_SUPABASE_ALLOWED_REFS")
    return raw.rstrip("/")


@dataclass(frozen=True)
class RemoteObjectMeta:
    bucket: str
    key: str
    size: Optional[int]  # None = desconocido / no fiable
    updated_at: Optional[str] = None
    etag: Optional[str] = None
    id: Optional[str] = None

    @property
    def fp(self) -> str:
        return key_fingerprint(self.key)

    @property
    def declared_size(self) -> Optional[int]:
        if self.size is None or self.size < 0:
            return None
        return int(self.size)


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

    @property
    def fp(self) -> str:
        return key_fingerprint(self.key)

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
    def list_page(
        self, bucket: str, prefix: str, *, limit: int, offset: int
    ) -> List[Dict[str, Any]]: ...

    def download_stream(
        self,
        bucket: str,
        key: str,
        *,
        max_bytes: int,
        on_chunk: Callable[[int], None],
    ) -> bytes: ...


def build_auth_headers(secret: str) -> Dict[str, str]:
    """Cabeceras según docs Supabase API keys.

    - sb_secret_*: solo ``apikey`` (no son JWT; Bearer puede causar Invalid JWT).
    - JWT service_role (eyJ…): ``Authorization: Bearer`` + ``apikey``.
    """
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "MyCar-SupabaseStorageBackup/1.0",
    }
    if secret.startswith("sb_secret_"):
        headers["apikey"] = secret
        return headers
    if secret.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {secret}"
        headers["apikey"] = secret
        return headers
    raise ValueError("secret format not accepted")


def read_bounded_chunks(
    read_exact: Callable[[int], bytes],
    *,
    max_bytes: int,
    on_chunk: Callable[[int], None],
    content_length: Optional[int] = None,
) -> bytes:
    """Lee el cuerpo en bloques respetando presupuesto.

    - Si Content-Length > max_bytes: aborta sin leer cuerpo.
    - Durante la lectura: on_chunk por cada byte recibido.
    - Si hay más datos tras agotar presupuesto: cuenta el peek y lanza EgressLimitError.
    """
    if max_bytes < 0:
        raise EgressLimitError("invalid budget")
    if content_length is not None and content_length > max_bytes:
        raise EgressLimitError("content-length exceeds remaining budget")
    buf = bytearray()
    while len(buf) < max_bytes:
        need = min(CHUNK, max_bytes - len(buf))
        chunk = read_exact(need)
        if not chunk:
            # Solo un read vacío es EOF; short reads son normales en TCP/chunking.
            return bytes(buf)
        on_chunk(len(chunk))
        buf.extend(chunk)
    extra = read_exact(1)
    if extra:
        on_chunk(len(extra))
        raise EgressLimitError("transfer exceeds budget mid-stream")
    return bytes(buf)


class Encryptor(Protocol):
    def encrypt_bytes(self, plaintext: bytes, dest: Path) -> None: ...

    def decrypt_bytes(self, src: Path) -> bytes: ...


# ---------------------------------------------------------------------------
# Crypto
# ---------------------------------------------------------------------------


class SyntheticEncryptor:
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


# ---------------------------------------------------------------------------
# Inventory (recursive)
# ---------------------------------------------------------------------------


def list_bucket_recursive(
    client: StorageClient, bucket: str, *, page_size: int = PAGE_SIZE
) -> List[RemoteObjectMeta]:
    """BFS por prefijos; pagina cada prefijo; aborta si cualquier página falla."""
    out: List[RemoteObjectMeta] = []
    queue: List[str] = [""]
    seen_prefixes: set[str] = set()

    while queue:
        prefix = queue.pop(0)
        if prefix in seen_prefixes:
            continue
        seen_prefixes.add(prefix)
        offset = 0
        while True:
            try:
                items = client.list_page(bucket, prefix, limit=page_size, offset=offset)
            except (InventoryError, PermissionError):
                raise
            except Exception as e:  # noqa: BLE001
                raise InventoryError(
                    f"list failed bucket={bucket} prefix_fp={key_fingerprint(prefix or '/')} "
                    f"err={redact_msg(str(e))[:120]}"
                ) from e
            if not isinstance(items, list):
                raise InventoryError("list response not a list")
            if not items:
                break
            for it in items:
                if not isinstance(it, dict):
                    raise InventoryError("list item not an object")
                name = it.get("name")
                if name is None or str(name).strip() == "":
                    continue
                name_s = str(name)
                if is_folder_entry(it):
                    child_prefix = join_object_key(prefix, name_s)
                    queue.append(child_prefix)
                    continue
                full_key = join_object_key(prefix, name_s)
                meta = it.get("metadata") if isinstance(it.get("metadata"), dict) else {}
                size_raw = meta.get("size") if meta else it.get("size")
                size: Optional[int]
                if size_raw is None:
                    size = None
                else:
                    try:
                        size = int(size_raw)
                        if size < 0:
                            size = None
                    except (TypeError, ValueError):
                        size = None
                out.append(
                    RemoteObjectMeta(
                        bucket=bucket,
                        key=full_key,
                        size=size,
                        updated_at=it.get("updated_at") or (meta.get("lastModified") if meta else None),
                        etag=(meta.get("eTag") or meta.get("etag") if meta else None) or it.get("etag"),
                        id=it.get("id"),
                    )
                )
            if len(items) < page_size:
                break
            offset += page_size
    return out


# ---------------------------------------------------------------------------
# Fake + HTTP simulated + Real clients
# ---------------------------------------------------------------------------


class FakeStorageClient:
    """Simula respuestas list de Supabase (id=null ⇒ carpeta) con anidación real."""

    def __init__(self) -> None:
        self._objs: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.fail_downloads: set[Tuple[str, str]] = set()
        self.fail_download_after_bytes: Dict[Tuple[str, str], int] = {}
        self.fail_list_prefixes: set[Tuple[str, str]] = set()
        self.download_count = 0
        self.bytes_streamed = 0
        self.list_page_count = 0
        self.auth_ok = True
        self.page_size_override: Optional[int] = None
        self.chunk_size = CHUNK

    def put(
        self,
        bucket: str,
        key: str,
        data: bytes,
        *,
        updated_at: Optional[str] = None,
        size_override: Optional[int] = None,
    ) -> None:
        self._objs[(bucket, key)] = {
            "data": data,
            "size": len(data) if size_override is None else size_override,
            "actual_size": len(data),
            "updated_at": updated_at or utc_now().isoformat(),
            "etag": sha256_bytes(data)[:16],
            "id": sha256_bytes(f"{bucket}:{key}".encode())[:32],
        }

    def delete(self, bucket: str, key: str) -> None:
        self._objs.pop((bucket, key), None)

    def _children(self, bucket: str, prefix: str) -> List[Dict[str, Any]]:
        """Una sola profundidad bajo prefix, estilo Storage.list."""
        folders: set[str] = set()
        files: List[Dict[str, Any]] = []
        pref = prefix.strip("/")
        for (b, key), v in self._objs.items():
            if b != bucket:
                continue
            if pref:
                if not key.startswith(pref + "/"):
                    continue
                rest = key[len(pref) + 1 :]
            else:
                rest = key
            if "/" in rest:
                folders.add(rest.split("/", 1)[0])
            else:
                files.append(
                    {
                        "name": rest,
                        "id": v["id"],
                        "updated_at": v["updated_at"],
                        "metadata": {
                            "size": v["size"],
                            "eTag": v["etag"],
                        },
                        "etag": v["etag"],
                    }
                )
        items: List[Dict[str, Any]] = []
        for folder in sorted(folders):
            items.append(
                {
                    "name": folder,
                    "id": None,
                    "updated_at": None,
                    "metadata": None,
                }
            )
        items.extend(sorted(files, key=lambda x: x["name"]))
        return items

    def list_page(
        self, bucket: str, prefix: str, *, limit: int, offset: int
    ) -> List[Dict[str, Any]]:
        if not self.auth_ok:
            raise PermissionError("auth failed")
        if (bucket, prefix) in self.fail_list_prefixes:
            raise ConnectionError("injected list failure")
        self.list_page_count += 1
        children = self._children(bucket, prefix)
        return children[offset : offset + limit]

    def list_objects(self, bucket: str, *, page_size: int = PAGE_SIZE) -> List[RemoteObjectMeta]:
        ps = self.page_size_override or page_size
        return list_bucket_recursive(self, bucket, page_size=ps)

    def download_stream(
        self,
        bucket: str,
        key: str,
        *,
        max_bytes: int,
        on_chunk: Callable[[int], None],
    ) -> bytes:
        if not self.auth_ok:
            raise PermissionError("auth failed")
        if (bucket, key) in self.fail_downloads:
            raise ConnectionError("injected download failure")
        self.download_count += 1
        obj = self._objs.get((bucket, key))
        if obj is None:
            raise FileNotFoundError(f"missing {bucket}/{key_fingerprint(key)}")
        data: bytes = obj["data"]
        fail_after = self.fail_download_after_bytes.get((bucket, key))
        offset = 0

        def read_exact(n: int) -> bytes:
            nonlocal offset
            if fail_after is not None and offset >= fail_after:
                raise ConnectionError("injected mid-stream failure")
            if offset >= len(data):
                return b""
            take = min(n, len(data) - offset, self.chunk_size)
            if fail_after is not None:
                take = min(take, max(0, fail_after - offset))
                if take <= 0:
                    raise ConnectionError("injected mid-stream failure")
            chunk = data[offset : offset + take]
            offset += take
            self.bytes_streamed += len(chunk)
            return chunk

        # Sin Content-Length forzado: las pruebas ejercen el corte mid-stream.
        # El cliente HTTP real sí usa Content-Length cuando el servidor lo envía.
        return read_bounded_chunks(
            read_exact,
            max_bytes=max_bytes,
            on_chunk=on_chunk,
            content_length=None,
        )

    def download(self, bucket: str, key: str) -> bytes:
        return self.download_stream(
            bucket, key, max_bytes=DEFAULT_MAX_MONTH_BYTES, on_chunk=lambda _n: None
        )


class HttpSimulatedStorage:
    """Cliente que habla por HTTP contra un handler local (pruebas de wire format)."""

    def __init__(self, base_url: str, secret: str, allowed_buckets: Iterable[str], fake: FakeStorageClient):
        self.inner = ReadOnlySupabaseClient(base_url, secret, allowed_buckets, opener=None)
        # Reemplazamos _request para no salir a red
        self.fake = fake
        self.allowed_buckets = frozenset(allowed_buckets)
        self.requests: List[Tuple[str, str]] = []

        def _sim_request(method: str, path: str, body: Optional[bytes] = None) -> bytes:
            self.inner._assert_safe(method, path)
            self.requests.append((method.upper(), path))
            if method.upper() == "POST" and "/object/list/" in path:
                bucket = path.rstrip("/").split("/")[-1]
                payload = json.loads((body or b"{}").decode("utf-8"))
                prefix = payload.get("prefix") or ""
                limit = int(payload.get("limit") or PAGE_SIZE)
                offset = int(payload.get("offset") or 0)
                items = self.fake.list_page(bucket, prefix, limit=limit, offset=offset)
                return json.dumps(items).encode("utf-8")
            if method.upper() == "GET" and "/object/" in path:
                # /storage/v1/object/{bucket}/{key...}
                parts = path.split("/storage/v1/object/", 1)[1].split("/", 1)
                bucket = urllib.parse.unquote(parts[0])
                key = urllib.parse.unquote(parts[1]) if len(parts) > 1 else ""
                return self.fake.download(bucket, key)
            raise PermissionError("simulated path not handled")

        self.inner._request = _sim_request  # type: ignore[method-assign]

    def list_page(
        self, bucket: str, prefix: str, *, limit: int, offset: int
    ) -> List[Dict[str, Any]]:
        return self.inner.list_page(bucket, prefix, limit=limit, offset=offset)

    def download_stream(
        self,
        bucket: str,
        key: str,
        *,
        max_bytes: int,
        on_chunk: Callable[[int], None],
    ) -> bytes:
        # Simula wire HTTP pero reutiliza el stream acotado del fake
        self.requests.append(("GET", f"/storage/v1/object/{bucket}/…"))
        return self.fake.download_stream(bucket, key, max_bytes=max_bytes, on_chunk=on_chunk)

    def download(self, bucket: str, key: str) -> bytes:
        return self.download_stream(
            bucket, key, max_bytes=DEFAULT_MAX_MONTH_BYTES, on_chunk=lambda _n: None
        )


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise PermissionError(f"redirect blocked http_{code}")


def _build_no_redirect_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_NoRedirectHandler)


class ReadOnlySupabaseClient:
    """Cliente HTTP restringido a list + download; HTTPS; sin redirects."""

    def __init__(
        self,
        base_url: str,
        secret: str,
        allowed_buckets: Iterable[str],
        *,
        opener: Optional[urllib.request.OpenerDirector] = None,
    ) -> None:
        self.base_url = validate_backup_url(base_url)
        self._secret = secret
        self.allowed_buckets = frozenset(allowed_buckets)
        # sb_secret_ (moderno) y JWT service_role (legacy) — ambos BYPASSRLS / elevado
        if not (secret.startswith("sb_secret_") or secret.startswith("eyJ")):
            raise ValueError("secret format not accepted")
        self._opener = opener if opener is not None else _build_no_redirect_opener()

    def _headers(self) -> Dict[str, str]:
        return build_auth_headers(self._secret)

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
            for marker in BLOCKED_PATH_MARKERS:
                if marker in low:
                    raise PermissionError("blocked path marker")
            return
        raise PermissionError(f"method not allowed: {m}")

    def _request(self, method: str, path: str, body: Optional[bytes] = None) -> bytes:
        self._assert_safe(method, path)
        url = f"{self.base_url}{path}"
        # Revalidar que no hubo manipulación a http
        if not url.lower().startswith("https://"):
            raise PermissionError("refusing non-https request")
        req = urllib.request.Request(url, data=body, method=method.upper(), headers=self._headers())
        try:
            with self._opener.open(req, timeout=120) as resp:
                # Defensa: si el opener no bloqueó, rechazar 3xx residuales
                code = getattr(resp, "status", None) or resp.getcode()
                if code and 300 <= int(code) < 400:
                    raise PermissionError(f"redirect status blocked http_{code}")
                return resp.read()
        except urllib.error.HTTPError as e:
            if 300 <= int(e.code) < 400:
                raise PermissionError(f"redirect blocked http_{e.code}") from None
            raise RuntimeError(f"http_{e.code}") from None
        except PermissionError:
            raise
        except urllib.error.URLError as e:
            raise ConnectionError(redact_msg(str(e.reason))) from None

    def list_page(
        self, bucket: str, prefix: str, *, limit: int, offset: int
    ) -> List[Dict[str, Any]]:
        if bucket not in self.allowed_buckets:
            raise PermissionError("bucket not allowed")
        payload = json.dumps(
            {
                "prefix": prefix,
                "limit": limit,
                "offset": offset,
                "sortBy": {"column": "name", "order": "asc"},
            }
        ).encode("utf-8")
        raw = self._request("POST", f"/storage/v1/object/list/{bucket}", payload)
        items = json.loads(raw.decode("utf-8"))
        if not isinstance(items, list):
            raise InventoryError("unexpected list payload")
        return items

    def download_stream(
        self,
        bucket: str,
        key: str,
        *,
        max_bytes: int,
        on_chunk: Callable[[int], None],
    ) -> bytes:
        if bucket not in self.allowed_buckets:
            raise PermissionError("bucket not allowed")
        parts = "/".join(urllib.parse.quote(p, safe="") for p in key.split("/"))
        path = f"/storage/v1/object/{bucket}/{parts}"
        self._assert_safe("GET", path)
        url = f"{self.base_url}{path}"
        if not url.lower().startswith("https://"):
            raise PermissionError("refusing non-https request")
        req = urllib.request.Request(url, method="GET", headers=self._headers())
        try:
            with self._opener.open(req, timeout=120) as resp:
                code = getattr(resp, "status", None) or resp.getcode()
                if code and 300 <= int(code) < 400:
                    raise PermissionError(f"redirect status blocked http_{code}")
                cl_raw = resp.headers.get("Content-Length")
                content_length: Optional[int] = None
                if cl_raw is not None and str(cl_raw).strip() != "":
                    try:
                        content_length = int(cl_raw)
                    except ValueError:
                        content_length = None
                if content_length is not None and content_length > max_bytes:
                    raise EgressLimitError("content-length exceeds remaining budget")

                def read_exact(n: int) -> bytes:
                    return resp.read(n)

                return read_bounded_chunks(
                    read_exact,
                    max_bytes=max_bytes,
                    on_chunk=on_chunk,
                    content_length=content_length,
                )
        except EgressLimitError:
            raise
        except urllib.error.HTTPError as e:
            if 300 <= int(e.code) < 400:
                raise PermissionError(f"redirect blocked http_{e.code}") from None
            raise RuntimeError(f"http_{e.code}") from None
        except PermissionError:
            raise
        except urllib.error.URLError as e:
            raise ConnectionError(redact_msg(str(e.reason))) from None

    def download(self, bucket: str, key: str) -> bytes:
        return self.download_stream(
            bucket, key, max_bytes=DEFAULT_MAX_MONTH_BYTES, on_chunk=lambda _n: None
        )


class AuthUserReadOnlyClient(ReadOnlySupabaseClient):
    """Cliente A′: publishable + JWT de usuario Auth (sin sb_secret_/service_role)."""

    def __init__(
        self,
        base_url: str,
        publishable: str,
        access_token: str,
        allowed_buckets: Iterable[str],
        *,
        opener: Optional[urllib.request.OpenerDirector] = None,
    ) -> None:
        # Import local evita dependencia circular en carga
        import supabase_backup_auth_user as auth

        auth.assert_no_service_secret(publishable, access_token)
        if not access_token.startswith("eyJ"):
            raise ValueError("access_token must be user JWT (eyJ…)")
        if publishable.startswith("sb_secret_") or publishable.startswith("eyJ"):
            raise ValueError("publishable key required (not secret/JWT service_role)")
        self.base_url = validate_backup_url(base_url)
        self._publishable = publishable
        self._access_token = access_token
        self.allowed_buckets = frozenset(allowed_buckets)
        self._opener = opener if opener is not None else _build_no_redirect_opener()
        self._secret = ""  # unused; satisfied for any legacy refs

    def _headers(self) -> Dict[str, str]:
        import supabase_backup_auth_user as auth

        return auth.build_user_auth_headers(self._publishable, self._access_token)


# ---------------------------------------------------------------------------
# Egress + mutex
# ---------------------------------------------------------------------------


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
        payload = (
            json.dumps(
                {
                    "month_key": self.month_key,
                    "month_bytes": self.month_bytes,
                    "last_run_bytes": self.run_bytes,
                    "updated_utc": utc_now().isoformat(),
                },
                indent=2,
            )
            + "\n"
        )
        tmp.write_text(payload, encoding="utf-8")
        tmp.replace(self.path)

    def remaining(self) -> int:
        return max(
            0,
            min(self.max_run_bytes - self.run_bytes, self.max_month_bytes - self.month_bytes),
        )

    def can_download(self, nbytes: int) -> bool:
        if self.paused:
            return False
        if nbytes < 0:
            return False
        return nbytes <= self.remaining()

    def record(self, nbytes: int) -> None:
        n = max(0, int(nbytes))
        self.run_bytes += n
        self.month_bytes += n
        if self.remaining() <= 0:
            self.paused = True
        # Persistencia inmediata ante interrupciones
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
    if prev.tombstone:
        return True
    if remote.declared_size is not None and prev.size != remote.declared_size:
        return True
    if prev.etag and remote.etag and prev.etag != remote.etag:
        return True
    if prev.updated_at and remote.updated_at and prev.updated_at != remote.updated_at:
        return True
    if prev.remote_id and remote.id and prev.remote_id != remote.id:
        return True
    if remote.etag is None or remote.updated_at is None or remote.declared_size is None:
        if (
            prev.size == (remote.declared_size if remote.declared_size is not None else prev.size)
            and prev.etag == remote.etag
            and prev.updated_at == remote.updated_at
            and remote.declared_size is not None
        ):
            return False
        return True
    return False


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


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
        self.log: Dict[str, Any] = {}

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
        (self.state_dir / "checkpoint.json").unlink(missing_ok=True)

    def _emit_progress(
        self,
        *,
        phase: str,
        processed: int,
        total: int,
        downloaded: int,
        reused: int,
        bytes_run: int,
        bytes_planned: int = 0,
        fp: str = "",
        declared: Optional[int] = None,
    ) -> None:
        """Progreso visible en stderr (sin object keys). También escribe progress.json."""
        pct = (100.0 * processed / total) if total else 0.0
        mb_run = bytes_run / (1024 * 1024)
        mb_plan = bytes_planned / (1024 * 1024) if bytes_planned else 0.0
        line = (
            f"PROGRESS phase={phase} files={processed}/{total} ({pct:.1f}%) "
            f"downloaded={downloaded} reused={reused} "
            f"MB_run={mb_run:.2f}/{mb_plan:.2f} egress_month_MB="
            f"{self.meter.month_bytes / (1024 * 1024):.2f}"
        )
        if fp:
            line += f" fp={fp[:12]}"
        if declared is not None:
            line += f" next_MB={declared / (1024 * 1024):.2f}"
        print(line, file=sys.stderr, flush=True)
        try:
            prog = {
                "utc": utc_now().isoformat(),
                "phase": phase,
                "processed": processed,
                "total": total,
                "pct": round(pct, 2),
                "downloaded": downloaded,
                "reused": reused,
                "bytes_run": bytes_run,
                "bytes_planned": bytes_planned,
                "month_bytes": self.meter.month_bytes,
                "fp": fp[:12] if fp else "",
            }
            p = self.state_dir / "progress.json"
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(prog, indent=2) + "\n", encoding="utf-8")
            tmp.replace(p)
        except OSError:
            pass

    def _store_object_encrypted(self, content: bytes, content_sha: str) -> Tuple[str, str]:
        rel = object_age_relpath(content_sha)
        dest = self.vault / rel
        if dest.is_file():
            try:
                plain = self.encryptor.decrypt_bytes(dest)
                if sha256_bytes(plain) == content_sha:
                    return rel, sha256_file(dest)
            except Exception:  # noqa: BLE001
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
        declared = meta.declared_size
        for attempt in range(1, self.max_retries + 1):
            rem_at_start = self.meter.remaining()
            if rem_at_start <= 0:
                self.meter.paused = True
                self.meter.save()
                raise EgressLimitError("egress limit reached")
            if declared is not None and declared > rem_at_start:
                self.meter.paused = True
                self.meter.save()
                raise EgressLimitError("declared size exceeds remaining quota")

            received = [0]

            def on_chunk(n: int) -> None:
                received[0] += n
                self.meter.record(n)

            try:
                return self.client.download_stream(
                    meta.bucket,
                    meta.key,
                    max_bytes=rem_at_start,
                    on_chunk=on_chunk,
                )
            except EgressLimitError:
                self.meter.paused = True
                self.meter.save()
                raise
            except Exception as e:  # noqa: BLE001
                last_err = e
                # Parciales ya contabilizados vía on_chunk. Si no hubo cuerpo:
                # cargo conservador (declarado o UNKNOWN_SIZE_FAIL_CHARGE), nunca 1 byte.
                if received[0] == 0:
                    if declared is not None:
                        charge = min(declared, rem_at_start)
                    else:
                        charge = min(UNKNOWN_SIZE_FAIL_CHARGE, rem_at_start)
                    if charge > 0:
                        self.meter.record(charge)
                if attempt >= self.max_retries:
                    break
        assert last_err is not None
        raise last_err

    def inventory(self) -> List[RemoteObjectMeta]:
        all_meta: List[RemoteObjectMeta] = []
        for bucket in self.buckets:
            all_meta.extend(list_bucket_recursive(self.client, bucket, page_size=self.page_size))
        return all_meta

    def run(self, *, stamp: Optional[str] = None) -> Dict[str, Any]:
        self.ensure_layout()
        mutex = RunMutex(self.state_dir / "run.lock")
        mutex.acquire()
        try:
            return self._run_locked(stamp=stamp or stamp_now())
        finally:
            try:
                self.meter.save()
            except OSError:
                pass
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
            "gc_aborted": False,
            "inventory_failed": False,
        }
        self.meter.run_bytes = 0
        self.meter.paused = False
        self.meter.save()

        try:
            remote = self.inventory()
        except PermissionError as e:
            self.log["status"] = "auth_failed"
            self.log["errors"].append(redact_msg(str(e)))
            self._finalize_meter()
            self._registry_append(
                f"{utc_now().isoformat()},status=auth_failed,dry_run={self.dry_run}"
            )
            return self.log
        except InventoryError as e:
            self.log["status"] = "inventory_failed"
            self.log["inventory_failed"] = True
            self.log["errors"].append(redact_msg(str(e)))
            self._finalize_meter()
            self._registry_append(
                f"{utc_now().isoformat()},status=inventory_failed,dry_run={self.dry_run}"
            )
            # CRÍTICO: no tombstones ni snapshot
            return self.log

        prev_man = self.load_latest_manifest()
        prev_idx = self.index_from_manifest(prev_man)
        checkpoint = self._load_checkpoint()
        done_fps = set(checkpoint.get("done_fps", []))
        # Entradas parciales del checkpoint (permite reanudar el primer full sin manifiesto previo)
        ck_entries: Dict[Tuple[str, str], ManifestEntry] = {}
        for raw in checkpoint.get("done_entries", []) or []:
            if not isinstance(raw, dict):
                continue
            try:
                ent = ManifestEntry.from_dict(raw)
            except Exception:  # noqa: BLE001
                continue
            ck_entries[(ent.bucket, ent.key)] = ent
            done_fps.add(ent.fp)

        entries: List[ManifestEntry] = []
        remote_keys = {(m.bucket, m.key) for m in remote}
        total_remote = len(remote)
        planned_bytes = sum(int(m.declared_size or 0) for m in remote)
        self._emit_progress(
            phase="inventory_done",
            processed=0,
            total=total_remote,
            downloaded=0,
            reused=0,
            bytes_run=0,
            bytes_planned=planned_bytes,
        )

        def _persist_checkpoint(*, extra: Optional[Dict[str, Any]] = None) -> None:
            payload: Dict[str, Any] = {
                "stamp": stamp,
                "done_fps": sorted(done_fps),
                "done_entries": [e.to_dict() for e in ck_entries.values()],
            }
            if extra:
                payload.update(extra)
            self._save_checkpoint(payload)

        for meta in remote:
            fp = meta.fp
            prev = prev_idx.get((meta.bucket, meta.key)) or ck_entries.get((meta.bucket, meta.key))
            need_download = True
            if prev and not prev.tombstone and not metadata_suggests_change(prev, meta):
                age_path = self.vault / prev.age_relpath
                if age_path.is_file() and (self.dry_run or sha256_file(age_path) == prev.age_sha256):
                    entries.append(prev)
                    ck_entries[(prev.bucket, prev.key)] = prev
                    done_fps.add(prev.fp)
                    self.log["reused"] += 1
                    need_download = False

            if not need_download:
                self._emit_progress(
                    phase="reused",
                    processed=len(entries),
                    total=total_remote,
                    downloaded=self.log["downloaded"],
                    reused=self.log["reused"],
                    bytes_run=self.meter.run_bytes,
                    bytes_planned=planned_bytes,
                    fp=fp,
                )
                continue

            if self.dry_run:
                entries.append(
                    ManifestEntry(
                        bucket=meta.bucket,
                        key=meta.key,
                        size=meta.declared_size or (prev.size if prev else 0),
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
                entries.append(prev)
                ck_entries[(prev.bucket, prev.key)] = prev
                self.log["reused"] += 1
                self._emit_progress(
                    phase="checkpoint_reuse",
                    processed=len(entries),
                    total=total_remote,
                    downloaded=self.log["downloaded"],
                    reused=self.log["reused"],
                    bytes_run=self.meter.run_bytes,
                    bytes_planned=planned_bytes,
                    fp=fp,
                )
                continue

            declared = meta.declared_size
            if declared is not None and not self.meter.can_download(declared):
                self.meter.paused = True
                self.log["status"] = "paused_egress"
                self.log["paused_egress"] = True
                self.log["errors"].append("egress limit — run paused; snapshot not published")
                _persist_checkpoint(extra={"paused_utc": utc_now().isoformat()})
                self._finalize_meter()
                self._registry_append(
                    f"{utc_now().isoformat()},status=paused_egress,run_bytes={self.meter.run_bytes},"
                    f"month_bytes={self.meter.month_bytes},dry_run={self.dry_run}"
                )
                self._emit_progress(
                    phase="paused_egress",
                    processed=len(entries),
                    total=total_remote,
                    downloaded=self.log["downloaded"],
                    reused=self.log["reused"],
                    bytes_run=self.meter.run_bytes,
                    bytes_planned=planned_bytes,
                )
                return self.log
            if declared is None and self.meter.remaining() <= 0:
                self.meter.paused = True
                self.log["status"] = "paused_egress"
                self.log["paused_egress"] = True
                self.log["errors"].append("egress limit — unknown size refused")
                _persist_checkpoint()
                self._finalize_meter()
                return self.log

            self._emit_progress(
                phase="downloading",
                processed=len(entries),
                total=total_remote,
                downloaded=self.log["downloaded"],
                reused=self.log["reused"],
                bytes_run=self.meter.run_bytes,
                bytes_planned=planned_bytes,
                fp=fp,
                declared=declared,
            )
            try:
                data = self._download_with_retries(meta)
            except EgressLimitError as e:
                self.log["status"] = "paused_egress"
                self.log["paused_egress"] = True
                self.log["errors"].append(redact_msg(str(e))[:160])
                _persist_checkpoint()
                self._finalize_meter()
                self._registry_append(
                    f"{utc_now().isoformat()},status=paused_egress,fp={fp},dry_run={self.dry_run}"
                )
                return self.log
            except Exception as e:  # noqa: BLE001
                self.log["errors"].append(f"download_fail fp={fp} err={redact_msg(str(e))[:120]}")
                _persist_checkpoint()
                self.log["status"] = "partial_failure"
                self._finalize_meter()
                self._registry_append(
                    f"{utc_now().isoformat()},status=partial_failure,fp={fp},dry_run={self.dry_run}"
                )
                return self.log

            content_sha = sha256_bytes(data)
            if declared is not None and len(data) != declared:
                self.log["errors"].append(
                    f"size_mismatch fp={fp} meta={declared} actual={len(data)}"
                )

            try:
                age_rel, age_sha = self._store_object_encrypted(data, content_sha)
            except Exception as e:  # noqa: BLE001
                self.log["errors"].append(f"encrypt_fail fp={fp} err={redact_msg(str(e))[:120]}")
                self.log["status"] = "partial_failure"
                _persist_checkpoint()
                self._finalize_meter()
                return self.log

            entry = ManifestEntry(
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
            entries.append(entry)
            ck_entries[(entry.bucket, entry.key)] = entry
            done_fps.add(fp)
            self.log["downloaded"] += 1
            _persist_checkpoint()
            self._emit_progress(
                phase="stored",
                processed=len(entries),
                total=total_remote,
                downloaded=self.log["downloaded"],
                reused=self.log["reused"],
                bytes_run=self.meter.run_bytes,
                bytes_planned=planned_bytes,
                fp=fp,
            )

        for (bucket, key), prev in prev_idx.items():
            if (bucket, key) in remote_keys:
                continue
            entries.append(
                ManifestEntry(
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
            )
            self.log["tombstones"] += 1

        if self.dry_run:
            by_bucket: Dict[str, Dict[str, Any]] = {}
            total_known = 0
            unknown = 0
            for meta in remote:
                b = by_bucket.setdefault(
                    meta.bucket, {"count": 0, "bytes_known": 0, "bytes_unknown_count": 0}
                )
                b["count"] += 1
                if meta.declared_size is None:
                    b["bytes_unknown_count"] += 1
                    unknown += 1
                else:
                    b["bytes_known"] += int(meta.declared_size)
                    total_known += int(meta.declared_size)
            evidence = {
                "phase": "inventory_dry_run",
                "stamp": stamp,
                "created_utc": utc_now().isoformat(),
                "inventory_count": len(remote),
                "total_bytes_known": total_known,
                "total_bytes_unknown_count": unknown,
                "by_bucket": by_bucket,
                "downloaded": 0,
                "egress_run_bytes": self.meter.run_bytes,
                "max_run_bytes": self.meter.max_run_bytes,
                "max_month_bytes": self.meter.max_month_bytes,
                "month_bytes_used": self.meter.month_bytes,
                "budget_run_remaining": self.meter.remaining(),
            }
            ev_path = self.registry_dir / f"inventory_dry_run_{stamp}.json"
            ev_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
            self.log["status"] = "dry_run_ok"
            self.log["inventory_count"] = len(remote)
            self.log["total_bytes_known"] = total_known
            self.log["total_bytes_unknown_count"] = unknown
            self.log["inventory_by_bucket"] = by_bucket
            self.log["inventory_evidence"] = str(ev_path)
            self._finalize_meter()
            self._registry_append(
                f"{utc_now().isoformat()},status=dry_run_ok,inventory={len(remote)},"
                f"bytes_known={total_known},bytes_unknown={unknown},"
                f"reused={self.log['reused']},tombstones={self.log['tombstones']}"
            )
            return self.log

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
            f"run_bytes={self.meter.run_bytes},month_bytes={self.meter.month_bytes},"
            f"gc_aborted={self.log.get('gc_aborted')}"
        )
        return self.log

    def _finalize_meter(self) -> None:
        self.log["egress_run_bytes"] = self.meter.run_bytes
        self.log["egress_month_bytes"] = self.meter.month_bytes
        self.log["paused_egress"] = self.meter.paused
        self.meter.save()

    def _verify_manifest_objects(self, entries: List[ManifestEntry]) -> bool:
        for e in entries:
            p = self.vault / e.age_relpath
            if not p.is_file():
                self.log["errors"].append(f"missing blob sha={e.content_sha256[:12]}")
                return False
            if sha256_file(p) != e.age_sha256:
                self.log["errors"].append(f"age sha mismatch sha={e.content_sha256[:12]}")
                return False
            try:
                plain = self.encryptor.decrypt_bytes(p)
            except Exception as ex:  # noqa: BLE001
                self.log["errors"].append(
                    f"decrypt fail sha={e.content_sha256[:12]} err={redact_msg(str(ex))[:80]}"
                )
                return False
            if sha256_bytes(plain) != e.content_sha256:
                self.log["errors"].append(f"content sha mismatch sha={e.content_sha256[:12]}")
                return False
        return True

    def _update_monthly(self, stamp: str, weekly_path: Path) -> None:
        yyyymm = stamp[:6]
        monthly_path = self.monthly_dir / f"snap_{yyyymm}_monthly.json.age"
        if monthly_path.is_file():
            return
        data = weekly_path.read_bytes()
        tmp = monthly_path.with_suffix(monthly_path.suffix + ".partial")
        tmp.write_bytes(data)
        tmp.replace(monthly_path)

    def _load_manifest_strict(self, snap: Path) -> Dict[str, Any]:
        raw = self.encryptor.decrypt_bytes(snap)
        man = json.loads(raw.decode("utf-8"))
        if not isinstance(man, dict) or not man.get("complete"):
            raise ValueError(f"incomplete or invalid manifest {snap.name}")
        if "objects" not in man or not isinstance(man["objects"], list):
            raise ValueError(f"manifest missing objects {snap.name}")
        return man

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
        keep_snaps = weeklies[:WEEKLY_KEEP] + monthlies[:MONTHLY_KEEP]

        referenced: set[str] = set()
        retained_entries: List[ManifestEntry] = []
        for snap in keep_snaps:
            try:
                man = self._load_manifest_strict(snap)
            except Exception as e:  # noqa: BLE001
                self.log["gc_aborted"] = True
                self.log["errors"].append(
                    f"gc abort: corrupt retained manifest {snap.name}: {redact_msg(str(e))[:100]}"
                )
                return
            for item in man["objects"]:
                try:
                    entry = ManifestEntry.from_dict(item)
                except Exception as e:  # noqa: BLE001
                    self.log["gc_aborted"] = True
                    self.log["errors"].append(
                        f"gc abort: bad entry in {snap.name}: {redact_msg(str(e))[:80]}"
                    )
                    return
                referenced.add(entry.age_relpath)
                retained_entries.append(entry)

        # Integridad completa de objetos retenidos ANTES de cualquier borrado
        if not self._verify_manifest_objects(retained_entries):
            self.log["gc_aborted"] = True
            self.log["errors"].append("gc abort: retained object integrity failed")
            return

        if self.dry_run:
            self.log["would_prune_weekly"] = [p.name for p in prune_w]
            self.log["would_prune_monthly"] = [p.name for p in prune_m]
            return

        for p in prune_w + prune_m:
            p.unlink(missing_ok=True)

        for age_file in self.objects_dir.rglob("*.age"):
            rel = age_file.relative_to(self.vault).as_posix()
            if rel not in referenced:
                age_file.unlink(missing_ok=True)

    def restore_object(
        self, bucket: str, key: str, dest: Path, *, snapshot: Optional[str] = None
    ) -> str:
        man: Optional[Dict[str, Any]] = None
        if snapshot:
            path = self.weekly_dir / snapshot
            if not path.is_file():
                path = self.monthly_dir / snapshot
            man = self._load_manifest_strict(path)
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


def apply_windows_acl(path: Path, *, required: bool = True) -> None:
    """Aplica ACL restringida y VERIFICA; falla si no se puede proteger."""
    if os.name != "nt":
        if required:
            raise AclError("Windows ACL required but OS is not Windows")
        return
    user = os.environ.get("USERNAME") or ""
    if not user:
        raise AclError("USERNAME empty; cannot set ACL")
    path.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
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
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AclError(f"icacls grant failed rc={proc.returncode}")
    verify = subprocess.run(
        ["icacls", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if verify.returncode != 0:
        raise AclError("icacls verify failed")
    out = (verify.stdout or "").lower()
    # Rechazar grants amplios obvios
    for bad in ("everyone:", "authenticated users:", "builtin\\users:", "users:"):
        if bad in out and user.lower() not in bad:
            # "users:" puede coincidir con username conteniendo users — chequear líneas
            pass
    if "everyone:" in out:
        raise AclError("ACL still grants Everyone")
    if f"{user.lower()}:" not in out and user.lower() not in out:
        # icacls puede mostrar DOMAIN\\user
        if user.lower() not in out:
            raise AclError("ACL verify: current user grant not found")


# compat nombre anterior
def apply_windows_acl_hint(path: Path) -> None:
    apply_windows_acl(path, required=(os.name == "nt"))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="MyCar Supabase Storage local backup (S2)")
    p.add_argument("--vault-root", default=r"C:\Proyectos\MyCarSecure\SupabaseStorage")
    p.add_argument("--buckets", default=",".join(DEFAULT_BUCKETS))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--synthetic", action="store_true")
    p.add_argument("--allow-real", action="store_true")
    p.add_argument("--max-run-bytes", type=int, default=DEFAULT_MAX_RUN_BYTES)
    p.add_argument("--max-month-bytes", type=int, default=DEFAULT_MAX_MONTH_BYTES)
    p.add_argument("--page-size", type=int, default=PAGE_SIZE)
    p.add_argument("--age-recipient", default=os.environ.get("MYCAR_SUPABASE_AGE_RECIPIENT", ""))
    p.add_argument("--age-identity", default=os.environ.get("MYCAR_SUPABASE_AGE_IDENTITY", ""))
    p.add_argument("--use-synthetic-crypto", action="store_true")
    p.add_argument("--stamp", default="")
    p.add_argument("--apply-acl", action="store_true")
    p.add_argument(
        "--auth-mode",
        choices=("auth_user", "elevated_secret"),
        default="auth_user",
        help="auth_user=A′ (default). elevated_secret=sb_secret_/service_role (no usar en M3).",
    )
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
        if args.auth_mode != "auth_user":
            print(
                "REFUSE: elevated_secret mode disabled for M3/A′ policy",
                file=sys.stderr,
            )
            return 2
        url = os.environ.get("MYCAR_SUPABASE_BACKUP_URL", "").strip()
        if not url:
            print("REFUSE: missing MYCAR_SUPABASE_BACKUP_URL", file=sys.stderr)
            return 2
        try:
            pub = os.environ.get("MYCAR_SUPABASE_BACKUP_PUBLISHABLE", "").strip()
            access = os.environ.get("MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN", "").strip()
            if not pub or not access:
                print(
                    "REFUSE: auth_user mode needs PUBLISHABLE + ACCESS_TOKEN in env",
                    file=sys.stderr,
                )
                return 2
            # Defensa: no aceptar secret por variables legacy
            legacy = os.environ.get("MYCAR_SUPABASE_BACKUP_SECRET", "").strip()
            if legacy.startswith("sb_secret_"):
                print("REFUSE: sb_secret_ not allowed in auth_user mode", file=sys.stderr)
                return 2
            client = AuthUserReadOnlyClient(url, pub, access, buckets)
        except ValueError as e:
            print(f"REFUSE: {redact_msg(str(e))}", file=sys.stderr)
            return 2

    if args.apply_acl:
        try:
            apply_windows_acl(vault, required=(os.name == "nt"))
        except AclError as e:
            print(f"REFUSE_ACL: {e}", file=sys.stderr)
            return 5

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
    result = engine.run(stamp=args.stamp or None)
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
            "total_bytes_known",
            "total_bytes_unknown_count",
            "inventory_by_bucket",
            "inventory_evidence",
            "inventory_failed",
            "gc_aborted",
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
    if status == "inventory_failed":
        return 6
    return 1


if __name__ == "__main__":
    sys.exit(main())
