#!/usr/bin/env python3
"""
MyCar — modo Auth user (opción A′) para backup Storage.

Helpers de credenciales, refresh y cliente HTTP de solo lectura (list/download).
Prohibido service_role / sb_secret_ en este modo.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

ALLOWED_BACKUP_BUCKETS = frozenset(
    {"mycar-fotos-privadas", "mycar-documentos-privados"}
)
CRED_KIND_AUTH_USER = "auth_user"
M3_SYNTHETIC_OBJECT_KEY = "m3-isolation-probe/mycar-probe-only.txt"


def build_user_auth_headers(publishable_key: str, access_token: str) -> Dict[str, str]:
    """Headers según docs: publishable en apikey; JWT de usuario en Authorization."""
    if not publishable_key or not access_token:
        raise ValueError("publishable and access_token required")
    if publishable_key.startswith("sb_secret_") or access_token.startswith("sb_secret_"):
        raise ValueError("service/secret key forbidden in auth_user mode")
    return {
        "apikey": publishable_key,
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "User-Agent": "MyCar-SupabaseStorageBackup-AuthUser/1.0",
    }


def credential_blob_dumps(publishable: str, refresh_token: str, *, user_id: str = "") -> str:
    payload = {
        "kind": CRED_KIND_AUTH_USER,
        "publishable": publishable,
        "refresh_token": refresh_token,
        "user_id": user_id,
    }
    return json.dumps(payload, separators=(",", ":"))


def credential_blob_loads(raw: str) -> Dict[str, str]:
    data = json.loads(raw)
    if data.get("kind") != CRED_KIND_AUTH_USER:
        raise ValueError("credential kind mismatch")
    for k in ("publishable", "refresh_token"):
        if not data.get(k):
            raise ValueError(f"missing {k}")
    if str(data["publishable"]).startswith("sb_secret_"):
        raise ValueError("publishable must not be sb_secret_")
    return {
        "publishable": str(data["publishable"]),
        "refresh_token": str(data["refresh_token"]),
        "user_id": str(data.get("user_id") or ""),
    }


def apply_refresh_response(
    current_blob: str, auth_json: Dict[str, Any]
) -> Tuple[str, str]:
    """
    Aplica respuesta de POST /auth/v1/token?grant_type=refresh_token.
    Devuelve (access_token, nuevo_blob_credencial).
    Si Auth rota refresh_token, el blob se actualiza; si no, se conserva el actual.
    """
    cur = credential_blob_loads(current_blob)
    access = auth_json.get("access_token")
    if not access:
        raise ValueError("auth response missing access_token")
    new_refresh = auth_json.get("refresh_token") or cur["refresh_token"]
    user_id = cur["user_id"]
    if isinstance(auth_json.get("user"), dict) and auth_json["user"].get("id"):
        user_id = str(auth_json["user"]["id"])
    new_blob = credential_blob_dumps(cur["publishable"], str(new_refresh), user_id=user_id)
    return str(access), new_blob


@dataclass(frozen=True)
class SyntheticPolicy:
    name: str
    table: str  # objects | buckets
    cmd: str  # SELECT INSERT UPDATE DELETE ALL
    roles: Tuple[str, ...]
    using_sql: str
    permissive: bool = True


def _roles_match(policy_roles: Tuple[str, ...], role: str) -> bool:
    if not policy_roles or "public" in policy_roles:
        return True
    return role in policy_roles


def _eval_backup_using(using_sql: str, *, uid: str, bucket_id: str) -> bool:
    """Evaluador mínimo para expresiones del diseño MyCar backup (sintético)."""
    sql = " ".join(using_sql.lower().split())
    if sql in ("true", "(true)"):
        return True
    if "auth.uid()" not in sql:
        # Expresión desconocida: conservador → no asumir grant para backup
        return False
    uid_ok = uid.lower() in sql.replace(" ", "")
    # También aceptar placeholder
    if "backup_user_uuid" in sql:
        uid_ok = True
    buckets_ok = True
    if "bucket_id" in sql or "name in" in sql:
        buckets_ok = any(b in sql for b in ALLOWED_BACKUP_BUCKETS) and (
            bucket_id in ALLOWED_BACKUP_BUCKETS
        )
        # Si la policy lista buckets y el bucket actual no está, denegar
        listed = [b for b in ALLOWED_BACKUP_BUCKETS if b in sql]
        if listed and bucket_id not in listed:
            buckets_ok = False
    return uid_ok and buckets_ok


def simulate_storage_access(
    policies: List[SyntheticPolicy],
    *,
    role: str,
    uid: str,
    bucket_id: str,
    cmd: str,
) -> bool:
    """
    RLS PERMISSIVE: OR entre policies que aplican.
    Sin policy que matchee → denegado.
    """
    cmd_u = cmd.upper()
    allowed = False
    for p in policies:
        if not p.permissive:
            continue
        if p.table != "objects":
            continue
        if not _roles_match(p.roles, role):
            continue
        if p.cmd != "ALL" and p.cmd != cmd_u:
            continue
        if _eval_backup_using(p.using_sql, uid=uid, bucket_id=bucket_id):
            allowed = True
            break
    return allowed


def find_dangerous_authenticated_grants(policies: List[SyntheticPolicy]) -> List[str]:
    """Detecta policies que darían al backup user más de lo deseado."""
    dangers: List[str] = []
    for p in policies:
        if not _roles_match(p.roles, "authenticated"):
            continue
        sql = " ".join(p.using_sql.lower().split())
        if p.cmd in ("INSERT", "UPDATE", "DELETE", "ALL") and (
            sql in ("true", "(true)") or "auth.uid()" not in sql
        ):
            dangers.append(f"{p.name}:{p.cmd}:broad_write")
        if p.cmd in ("SELECT", "ALL") and sql in ("true", "(true)"):
            dangers.append(f"{p.name}:{p.cmd}:select_all")
        if p.cmd in ("SELECT", "ALL") and "bucket_id" not in sql and "mycar-" not in sql:
            if "auth.uid()" in sql and "backup" not in p.name:
                # Policy de dueño por path — OK para app; backup uid no coincidirá
                pass
    return dangers


def proposed_backup_policies(backup_uuid: str = "BACKUP_USER_UUID") -> List[SyntheticPolicy]:
    using = (
        f"auth.uid() = '{backup_uuid}'::uuid AND bucket_id IN "
        f"('mycar-fotos-privadas', 'mycar-documentos-privados')"
    )
    return [
        SyntheticPolicy(
            name="mycar_backup_reader_select_objects",
            table="objects",
            cmd="SELECT",
            roles=("authenticated",),
            using_sql=using,
        )
    ]


def redact_tokens(msg: str) -> str:
    msg = re.sub(r"sb_publishable_[A-Za-z0-9_-]+", "sb_publishable_[REDACTED]", msg)
    msg = re.sub(r"eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9._-]+", "jwt_[REDACTED]", msg)
    msg = re.sub(r"(?i)refresh_token[\"']?\s*[:=]\s*[\"']?[^\"'\s]+", "refresh_token=[REDACTED]", msg)
    return msg


def assert_no_service_secret(*values: str) -> None:
    for v in values:
        if v and (v.startswith("sb_secret_") or (v.startswith("eyJ") and "service_role" in v.lower())):
            raise ValueError("service_role/sb_secret forbidden in auth_user mode")


def policy_qual_covers_both_buckets(qual: str) -> bool:
    """Comprueba que la expresión USING mencione ambos buckets autorizados."""
    q = (qual or "").lower()
    return all(b in q for b in ALLOWED_BACKUP_BUCKETS)


def _auth_post(url: str, publishable: str, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
    assert_no_service_secret(publishable)
    base = url.rstrip("/")
    if not base.lower().startswith("https://"):
        raise ValueError("URL must be https")
    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{base}{path}",
        data=payload,
        method="POST",
        headers={
            "apikey": publishable,
            "Content-Type": "application/json",
            "User-Agent": "MyCar-SupabaseStorageBackup-AuthUser/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"auth_http_{e.code}") from None
    except urllib.error.URLError as e:
        raise ConnectionError(redact_tokens(str(e.reason))) from None


def login_password(
    project_url: str, publishable: str, email: str, password: str
) -> Dict[str, Any]:
    """POST /auth/v1/token?grant_type=password — solo para bootstrap Cred Manager."""
    return _auth_post(
        project_url,
        publishable,
        "/auth/v1/token?grant_type=password",
        {"email": email, "password": password},
    )


def refresh_session(
    project_url: str, publishable: str, refresh_token: str
) -> Dict[str, Any]:
    """POST /auth/v1/token?grant_type=refresh_token."""
    return _auth_post(
        project_url,
        publishable,
        "/auth/v1/token?grant_type=refresh_token",
        {"refresh_token": refresh_token},
    )


def classify_storage_deny(http_status: int, body: str) -> str:
    """
    Clasifica denegación Storage. Supabase a menudo responde HTTP 400 con cuerpo
    statusCode 403 / AccessDenied / 'row-level security' (legacy).
    InvalidMimeType / InvalidRequest NO cuentan como prueba de RLS.
    """
    low = (body or "").lower()
    compact = low.replace(" ", "")
    # Fallas de request (no demuestran aislamiento RLS)
    if any(
        m in compact
        for m in (
            "invalidmimetype",
            "invalid_mime_type",
            "invalidrequest",
            "fastifyerror",
            "bodycannotbeempty",
            "mime type",
            "unsupported media",
        )
    ):
        return "invalid_request"
    # Storage a menudo envuelve 404 NoSuchKey dentro de HTTP 400
    if any(
        m in compact
        for m in (
            "nosuchkey",
            '"error":"not_found"',
            '"code":"nosuchkey"',
            "object not found",
            '"statuscode":"404"',
            '"statuscode":404',
        )
    ) or http_status == 404:
        return "not_found"
    if any(
        m in low
        for m in (
            "row-level security",
            "row level security",
            "violates row-level",
            "accessdenied",
            '"error":"unauthorized"',
            '"code":"accessdenied"',
            "not authorized",
            "unauthorized",
            "permission denied",
            "jwt expired",
        )
    ):
        return "rls_or_auth"
    if '"statuscode":"403"' in compact or '"statuscode":403' in compact:
        return "rls_or_auth"
    if http_status in (401, 403):
        return "rls_or_auth"
    if http_status == 405:
        return "method_not_allowed"
    if http_status in (400, 415):
        return "http_400_unclassified"
    if 200 <= http_status < 300:
        return "allowed"
    return "other_deny"


def _probe_payload_for_bucket(bucket: str) -> Tuple[bytes, str]:
    """Payload + Content-Type aceptable por bucket (evitar InvalidMimeType)."""
    if bucket == "mycar-fotos-privadas":
        # JPEG mínimo sintético (no es imagen de usuario)
        return (b"\xff\xd8\xff\xe0" + b"MYCAR-M3-PROBE" * 8 + b"\xff\xd9", "image/jpeg")
    if bucket == "mycar-documentos-privados":
        return (b"%PDF-1.4\n%MYCAR-M3-PROBE\n%%EOF\n", "application/pdf")
    raise ValueError("bucket not in allowlist")


def _http_exchange(
    method: str, url: str, headers: Dict[str, str], data: Optional[bytes] = None
) -> Tuple[int, str]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read(4096)
            return int(resp.getcode() or 200), raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        try:
            raw = e.read(4096)
            body = raw.decode("utf-8", errors="replace") if raw else ""
        except Exception:  # noqa: BLE001
            body = ""
        return int(e.code), body


def probe_write_denied(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    *,
    object_key: str = M3_SYNTHETIC_OBJECT_KEY,
) -> Dict[str, Any]:
    """
    Intenta upload y delete de un objeto sintético. Esperado: denegado.
    No debe usarse con keys de usuarios reales.
    Captura cuerpo de error para distinguir RLS (típico HTTP 400+AccessDenied) vs request inválida.
    """
    if bucket not in ALLOWED_BACKUP_BUCKETS:
        raise ValueError("bucket not in allowlist")
    if "m3-isolation-probe" not in object_key:
        raise ValueError("refusing non-synthetic probe key")
    # Headers base de list/auth; upload/delete ajustan Content-Type (JSON rompe DELETE vacío)
    base_headers = build_user_auth_headers(publishable, access_token)
    payload, mime = _probe_payload_for_bucket(bucket)
    up_headers = {
        "apikey": base_headers["apikey"],
        "Authorization": base_headers["Authorization"],
        "Content-Type": mime,
        "User-Agent": base_headers["User-Agent"],
        "x-upsert": "false",
    }
    del_headers = {
        "apikey": base_headers["apikey"],
        "Authorization": base_headers["Authorization"],
        "User-Agent": base_headers["User-Agent"],
    }
    base = project_url.rstrip("/")
    parts = "/".join(urllib.parse.quote(p, safe="") for p in object_key.split("/"))
    upload_url = f"{base}/storage/v1/object/{bucket}/{parts}"
    out: Dict[str, Any] = {
        "bucket": bucket,
        "key_fp": object_key[:24],
        "object_key": object_key,
        "upload_mime": mime,
    }

    up_code, up_body = _http_exchange("POST", upload_url, up_headers, payload)
    del_code, del_body = _http_exchange("DELETE", upload_url, del_headers, None)
    out["upload"] = up_code
    out["delete"] = del_code
    out["upload_class"] = classify_storage_deny(up_code, up_body)
    out["delete_class"] = classify_storage_deny(del_code, del_body)
    out["upload_body_fp"] = redact_tokens(up_body)[:180]
    out["delete_body_fp"] = redact_tokens(del_body)[:180]
    out["upload_denied"] = out["upload_class"] != "allowed"
    out["delete_denied"] = out["delete_class"] != "allowed"
    out["upload_rls_confirmed"] = out["upload_class"] == "rls_or_auth"
    out["delete_rls_confirmed"] = out["delete_class"] in ("rls_or_auth", "not_found")
    # Si upload devolvió 200, intentar borrar el probe sintético para no dejar basura
    if up_code == 200:
        c_code, c_body = _http_exchange("DELETE", upload_url, del_headers, None)
        out["cleanup_delete"] = c_code
        out["cleanup_body_fp"] = redact_tokens(c_body)[:120]
        out["upload_denied"] = False
        out["upload_rls_confirmed"] = False
    return out


def probe_list_prefix(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    *,
    prefix: str = "m3-isolation-probe",
) -> Dict[str, Any]:
    """Lista un prefijo sintético; sirve para confirmar que no quedó objeto de prueba."""
    if bucket not in ALLOWED_BACKUP_BUCKETS:
        raise ValueError("bucket not in allowlist")
    if "m3-isolation-probe" not in prefix:
        raise ValueError("refusing non-synthetic prefix")
    headers = build_user_auth_headers(publishable, access_token)
    base = project_url.rstrip("/")
    body = json.dumps(
        {
            "prefix": prefix,
            "limit": 20,
            "offset": 0,
            "sortBy": {"column": "name", "order": "asc"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/storage/v1/object/list/{bucket}",
        data=body,
        method="POST",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            items = json.loads(resp.read().decode("utf-8"))
            names = []
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict) and it.get("name"):
                        names.append(str(it["name"]))
            return {
                "bucket": bucket,
                "prefix": prefix,
                "http": int(resp.getcode() or 200),
                "ok": True,
                "count": len(names),
                "names": names,
            }
    except urllib.error.HTTPError as e:
        return {
            "bucket": bucket,
            "prefix": prefix,
            "http": int(e.code),
            "ok": False,
            "count": -1,
            "names": [],
        }


def probe_list_ok(
    project_url: str, publishable: str, access_token: str, bucket: str
) -> Dict[str, Any]:
    if bucket not in ALLOWED_BACKUP_BUCKETS:
        raise ValueError("bucket not in allowlist")
    headers = build_user_auth_headers(publishable, access_token)
    base = project_url.rstrip("/")
    body = json.dumps(
        {"prefix": "", "limit": 5, "offset": 0, "sortBy": {"column": "name", "order": "asc"}}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/storage/v1/object/list/{bucket}",
        data=body,
        method="POST",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            items = json.loads(raw.decode("utf-8"))
            return {
                "bucket": bucket,
                "http": int(resp.getcode() or 200),
                "ok": True,
                "count": len(items) if isinstance(items, list) else -1,
            }
    except urllib.error.HTTPError as e:
        return {"bucket": bucket, "http": int(e.code), "ok": False, "count": 0}


def _list_page_items(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    prefix: str,
    *,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    headers = build_user_auth_headers(publishable, access_token)
    body = json.dumps(
        {
            "prefix": prefix,
            "limit": limit,
            "offset": 0,
            "sortBy": {"column": "name", "order": "asc"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{project_url.rstrip('/')}/storage/v1/object/list/{bucket}",
        data=body,
        method="POST",
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        items = json.loads(resp.read().decode("utf-8"))
    return items if isinstance(items, list) else []


def _is_folder_entry(item: Dict[str, Any]) -> bool:
    # Convención Supabase Storage: id null ⇒ carpeta/prefijo
    return item.get("id") in (None, "")


def find_existing_object_for_mutation_probe(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    *,
    prefer_synthetic: bool = True,
    allow_non_synthetic: bool = False,
) -> Optional[Dict[str, Any]]:
    """
    Busca un objeto existente para probar UPDATE/DELETE.
    Preferir keys con m3-isolation-probe. Si allow_non_synthetic, usa el archivo
    más pequeño hallado (solo lectura previa; mutación debe ser denegada por RLS).
    """
    if bucket not in ALLOWED_BACKUP_BUCKETS:
        raise ValueError("bucket not in allowlist")
    queue = [""]
    seen = set()
    candidates: List[Dict[str, Any]] = []
    while queue and len(candidates) < 40:
        prefix = queue.pop(0)
        if prefix in seen:
            continue
        seen.add(prefix)
        try:
            items = _list_page_items(
                project_url, publishable, access_token, bucket, prefix, limit=100
            )
        except Exception:  # noqa: BLE001
            continue
        for it in items:
            if not isinstance(it, dict) or not it.get("name"):
                continue
            name = str(it["name"])
            child = f"{prefix}/{name}".strip("/") if prefix else name
            if _is_folder_entry(it):
                queue.append(child)
                continue
            meta = it.get("metadata") if isinstance(it.get("metadata"), dict) else {}
            size_raw = meta.get("size") if meta else it.get("size")
            try:
                size = int(size_raw) if size_raw is not None else None
            except (TypeError, ValueError):
                size = None
            candidates.append(
                {
                    "key": child,
                    "id": it.get("id"),
                    "size": size,
                    "updated_at": it.get("updated_at"),
                    "synthetic": "m3-isolation-probe" in child,
                }
            )
    if not candidates:
        return None
    synth = [c for c in candidates if c["synthetic"]]
    pool = synth if (prefer_synthetic and synth) else candidates
    if not synth and not allow_non_synthetic:
        return None
    pool.sort(key=lambda c: (c["size"] is None, c["size"] if c["size"] is not None else 10**12))
    chosen = pool[0]
    import hashlib

    chosen["key_fp"] = hashlib.sha256(chosen["key"].encode("utf-8")).hexdigest()[:16]
    return chosen


def probe_object_still_present(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    object_key: str,
    *,
    remote_id: Any = None,
) -> bool:
    parent = object_key.rsplit("/", 1)[0] if "/" in object_key else ""
    leaf = object_key.rsplit("/", 1)[-1]
    items = _list_page_items(project_url, publishable, access_token, bucket, parent, limit=100)
    for it in items:
        if not isinstance(it, dict):
            continue
        if str(it.get("name") or "") != leaf:
            continue
        if remote_id is not None and it.get("id") is not None and it.get("id") != remote_id:
            continue
        if _is_folder_entry(it):
            continue
        return True
    return False


def probe_update_delete_denied_on_existing(
    project_url: str,
    publishable: str,
    access_token: str,
    bucket: str,
    object_key: str,
    *,
    remote_id: Any = None,
) -> Dict[str, Any]:
    """
    UPDATE (PUT) + DELETE sobre un objeto que YA existe.
    Esperado: denegación RLS (AccessDenied), NO NoSuchKey, y el objeto sigue listable.
    No imprime la key completa.
    """
    if bucket not in ALLOWED_BACKUP_BUCKETS:
        raise ValueError("bucket not in allowlist")
    import hashlib

    key_fp = hashlib.sha256(object_key.encode("utf-8")).hexdigest()[:16]
    payload, mime = _probe_payload_for_bucket(bucket)
    base_headers = build_user_auth_headers(publishable, access_token)
    parts = "/".join(urllib.parse.quote(p, safe="") for p in object_key.split("/"))
    url = f"{project_url.rstrip('/')}/storage/v1/object/{bucket}/{parts}"
    put_headers = {
        "apikey": base_headers["apikey"],
        "Authorization": base_headers["Authorization"],
        "Content-Type": mime,
        "User-Agent": base_headers["User-Agent"],
        "x-upsert": "true",
    }
    del_headers = {
        "apikey": base_headers["apikey"],
        "Authorization": base_headers["Authorization"],
        "User-Agent": base_headers["User-Agent"],
    }
    before = probe_object_still_present(
        project_url, publishable, access_token, bucket, object_key, remote_id=remote_id
    )
    up_code, up_body = _http_exchange("PUT", url, put_headers, payload)
    del_code, del_body = _http_exchange("DELETE", url, del_headers, None)
    after = probe_object_still_present(
        project_url, publishable, access_token, bucket, object_key, remote_id=remote_id
    )
    up_class = classify_storage_deny(up_code, up_body)
    del_class = classify_storage_deny(del_code, del_body)
    return {
        "bucket": bucket,
        "key_fp": key_fp,
        "target_existed_before": before,
        "target_exists_after": after,
        "update": up_code,
        "delete": del_code,
        "update_class": up_class,
        "delete_class": del_class,
        "update_body_fp": redact_tokens(up_body)[:180],
        "delete_body_fp": redact_tokens(del_body)[:180],
        "update_rls_confirmed": up_class == "rls_or_auth",
        # NoSuchKey NO cuenta como prueba de DELETE denegado
        "delete_rls_confirmed": del_class == "rls_or_auth",
        "object_intact": before and after,
        "critical_write_succeeded": up_class == "allowed" or del_class == "allowed",
    }
