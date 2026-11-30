#!/usr/bin/env python3
"""
Evalúa si el backup semanal *programado* (schedule) de MyCar ocurrió en la ventana esperada.

Cron productivo: domingo 06:17 UTC (= 01:17 America/Lima).
No imprime secretos. Sin escritura ni acceso a Neon.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional


# Domingo 06:17 UTC — debe coincidir con cron "17 6 * * 0" del workflow Neon.
SCHEDULE_HOUR_UTC = 6
SCHEDULE_MINUTE_UTC = 17
# Slack para retrasos normales de GitHub Actions (cola / runners).
WINDOW_BEFORE = timedelta(minutes=30)
WINDOW_AFTER = timedelta(hours=12)


@dataclass(frozen=True)
class WatchdogResult:
    ok: bool
    status: str
    expected_sunday_utc: str
    window_start_utc: str
    window_end_utc: str
    schedule_success_url: Optional[str]
    schedule_failed_url: Optional[str]
    manual_success_url: Optional[str]
    detail: str

    def as_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "status": self.status,
            "expected_sunday_utc": self.expected_sunday_utc,
            "window_start_utc": self.window_start_utc,
            "window_end_utc": self.window_end_utc,
            "schedule_success_url": self.schedule_success_url,
            "schedule_failed_url": self.schedule_failed_url,
            "manual_success_url": self.manual_success_url,
            "detail": self.detail,
        }


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def expected_sunday_slot(now: datetime) -> datetime:
    """
    Último domingo 06:17 UTC cuya ventana de aceptación ya debería haberse cerrado
    lo suficiente para evaluar, o el más reciente domingo 06:17 si ya pasó el inicio.

    Si `now` es antes del domingo 06:17 de esta semana, usa el domingo anterior.
    """
    now = now.astimezone(timezone.utc)
    # weekday: Monday=0 ... Sunday=6
    days_since_sunday = (now.weekday() + 1) % 7
    sunday_date = (now - timedelta(days=days_since_sunday)).date()
    slot = datetime(
        sunday_date.year,
        sunday_date.month,
        sunday_date.day,
        SCHEDULE_HOUR_UTC,
        SCHEDULE_MINUTE_UTC,
        tzinfo=timezone.utc,
    )
    if now < slot - WINDOW_BEFORE:
        slot = slot - timedelta(days=7)
    return slot


def window_for(slot: datetime) -> tuple[datetime, datetime]:
    return slot - WINDOW_BEFORE, slot + WINDOW_AFTER


def evaluate_runs(
    runs: List[Dict[str, Any]],
    *,
    now: Optional[datetime] = None,
) -> WatchdogResult:
    """
    runs: lista de dicts con keys event, status, conclusion, created_at, html_url
    (metadatos públicos de Actions; sin secretos).
    """
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    slot = expected_sunday_slot(now)
    w_start, w_end = window_for(slot)

    schedule_success = None
    schedule_failed = None
    manual_success = None

    for r in runs:
        try:
            created = _parse_dt(r["created_at"])
        except Exception:
            continue
        event = r.get("event")
        conclusion = r.get("conclusion")
        status = r.get("status")
        url = r.get("html_url")

        in_window = w_start <= created <= w_end

        if event == "workflow_dispatch" and conclusion == "success":
            # Manual puede estar dentro o cerca; lo registramos si es reciente (±8 días del slot)
            if abs((created - slot).total_seconds()) <= 8 * 86400:
                if manual_success is None or created > _parse_dt(manual_success["created_at"]):
                    manual_success = r

        if not in_window:
            continue

        if event != "schedule":
            continue

        if conclusion == "success":
            if schedule_success is None or created > _parse_dt(schedule_success["created_at"]):
                schedule_success = r
        elif conclusion in ("failure", "cancelled", "timed_out") or (
            status == "completed" and conclusion not in (None, "success", "skipped")
        ):
            if schedule_failed is None or created > _parse_dt(schedule_failed["created_at"]):
                schedule_failed = r
        elif status in ("queued", "in_progress", "waiting", "requested", "pending"):
            # Todavía corriendo dentro de ventana → no fallar aún como missing
            if schedule_success is None:
                schedule_success = {
                    **r,
                    "conclusion": "success",
                    "html_url": url,
                    "_in_progress": True,
                }

    base = dict(
        expected_sunday_utc=slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        window_start_utc=w_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        window_end_utc=w_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        schedule_success_url=(schedule_success or {}).get("html_url"),
        schedule_failed_url=(schedule_failed or {}).get("html_url"),
        manual_success_url=(manual_success or {}).get("html_url"),
    )

    if schedule_success and not schedule_success.get("_in_progress"):
        return WatchdogResult(
            ok=True,
            status="schedule_ok",
            detail="Ejecución schedule exitosa en la ventana del domingo 06:17 UTC.",
            **base,
        )

    if schedule_success and schedule_success.get("_in_progress"):
        return WatchdogResult(
            ok=True,
            status="schedule_in_progress",
            detail="Schedule aún en curso dentro de la ventana (retraso GH tolerado).",
            **base,
        )

    if schedule_failed:
        manual_note = ""
        if manual_success:
            manual_note = (
                f" Existe un workflow_dispatch exitoso ({manual_success.get('html_url')}) "
                "que NO sustituye al cron: documentar recuperación manual, cron sigue fallido."
            )
        return WatchdogResult(
            ok=False,
            status="schedule_failed",
            detail=f"Schedule en ventana concluyó con fallo.{manual_note}",
            **base,
        )

    manual_note = ""
    if manual_success:
        manual_note = (
            f" Hay backup manual exitoso ({manual_success.get('html_url')}); "
            "no oculta la ausencia del schedule dominical."
        )
    return WatchdogResult(
        ok=False,
        status="schedule_missing",
        detail=f"No hay ejecución schedule en la ventana esperada.{manual_note}",
        **base,
    )


def main() -> int:
    import json
    import sys

    raw = sys.stdin.read()
    runs = json.loads(raw)
    now = None
    if len(sys.argv) > 1:
        now = _parse_dt(sys.argv[1])
    result = evaluate_runs(runs, now=now)
    print(json.dumps(result.as_dict(), indent=2, sort_keys=True))
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
