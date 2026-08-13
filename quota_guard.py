"""Service-aware Bloomberg quota/capacity hard-stop guard.

Bloomberg does not expose a reliable remaining-capacity endpoint for Desktop API
or BQL compute.  The first quota marker is therefore a circuit-breaker event:
persist the exact evidence, notify the operator, and prevent subsequent calls
to the affected service until the stop is deliberately cleared. Ordinary
daily/monthly hit limits remain terminal-wide; BQL compute capacity can be
isolated to ``//blp/bqlsvc`` while ``//blp/refdata`` remains usable.

This module is standard-library only so every Bloomberg consumer can import it
before importing or connecting through ``blpapi``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence


ROOT = Path(__file__).resolve().parent
DEFAULT_HARD_STOP_PATH = ROOT / "outputs" / "BLOOMBERG_HARD_STOP.json"
DEFAULT_INCIDENT_DIR = ROOT / "outputs" / "quota_incidents"

# Keep this list specific. Generic ``#N/A`` and authorization failures are not
# quota evidence and must not disable Bloomberg for every project.
QUOTA_MARKERS: tuple[str, ...] = (
    "daily capacity",
    "dly lmt",
    "mth lmt",
    "monthly limit",
    "bql compute capacity",
    "compute capacity",
    "request is blocked",
    "request blocked",
    "workflow review needed",
    "#n/a limit",
    "n/a limit",
    "reachmax",
)

QUOTA_ERROR_CODES = frozenset({-4001, -4002, -3001})

TERMINAL_WIDE_MARKERS: tuple[str, ...] = (
    "daily capacity",
    "dly lmt",
    "mth lmt",
    "monthly limit",
    "workflow review needed",
    "#n/a limit",
    "n/a limit",
    "code:-4001",
    "code:-4002",
    "code:-3001",
    "reachmax",
)
BQL_ONLY_MARKERS: tuple[str, ...] = (
    "bql compute capacity",
    "compute capacity",
)
VALID_SCOPES = frozenset({"terminal", "bql", "refdata"})


class BloombergHardStop(RuntimeError):
    """A Bloomberg circuit breaker affecting the requested service is active."""


def hard_stop_path() -> Path:
    override = os.environ.get("OPUSBLOOMBERG_HARD_STOP_PATH")
    return Path(override).expanduser() if override else DEFAULT_HARD_STOP_PATH


def incident_dir() -> Path:
    override = os.environ.get("OPUSBLOOMBERG_INCIDENT_DIR")
    return Path(override).expanduser() if override else DEFAULT_INCIDENT_DIR


def _jsonable(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)


def _search_text(value: Any) -> str:
    try:
        return json.dumps(value, default=str, sort_keys=True).lower()
    except (TypeError, ValueError):
        return str(value).lower()


def _structured_quota_codes(value: Any) -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized_key = str(key).lower().replace("_", "")
            if normalized_key in {"code", "errorcode"}:
                try:
                    code = int(child)
                except (TypeError, ValueError):
                    code = None
                if code in QUOTA_ERROR_CODES:
                    found.append(f"code:{code}")
            found.extend(_structured_quota_codes(child))
    elif isinstance(value, (list, tuple)):
        for child in value:
            found.extend(_structured_quota_codes(child))
    return found


def matched_quota_markers(value: Any) -> list[str]:
    """Return textual markers and structured Bloomberg error codes.

    Numeric codes are intentionally not substring-matched: a valid fundamental
    observation can equal -3001.000000.
    """
    text = _search_text(value)
    found = [marker for marker in QUOTA_MARKERS if marker in text]
    found.extend(_structured_quota_codes(value))
    return list(dict.fromkeys(found))


def is_quota_error(value: Any) -> bool:
    return bool(matched_quota_markers(value))


def _normalize_service(service: str | None) -> str | None:
    if service is None:
        return None
    normalized = service.strip().lower()
    aliases = {
        "//blp/bqlsvc": "bql",
        "bqlsvc": "bql",
        "//blp/refdata": "refdata",
        "historicaldatarequest": "refdata",
        "referencedatarequest": "refdata",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in {"bql", "refdata"}:
        raise ValueError(f"Unknown Bloomberg service: {service}")
    return normalized


def infer_stop_scope(payload: Any, service: str | None = None) -> str:
    """Choose the narrowest defensible scope; ambiguous limits fail terminal-wide."""
    normalized_service = _normalize_service(service)
    detected = matched_quota_markers(payload)
    if any(marker in TERMINAL_WIDE_MARKERS for marker in detected):
        return "terminal"
    if any(marker in BQL_ONLY_MARKERS for marker in detected):
        return "bql"
    if normalized_service == "bql":
        return "bql"
    return "terminal"


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, default=str, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _notify_macos(title: str, message: str) -> None:
    """Best-effort local alert; persistence never depends on Notification Center."""
    script = "display notification " + json.dumps(message) + " with title " + json.dumps(title)
    try:
        subprocess.run(
            ["osascript", "-e", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def record_quota_breach(
    *,
    source: str,
    operation: str,
    payload: Any,
    context: dict[str, Any] | None = None,
    notify: bool = True,
    markers: Sequence[str] | None = None,
    service: str | None = None,
    scope: str | None = None,
) -> Path:
    """Persist incident evidence, activate the scoped stop, and alert the user."""
    detected = list(markers) if markers is not None else matched_quota_markers(payload)
    normalized_service = _normalize_service(service)
    stop_scope = scope or infer_stop_scope(payload, normalized_service)
    if stop_scope not in VALID_SCOPES:
        raise ValueError(f"Invalid Bloomberg hard-stop scope: {stop_scope}")
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%dT%H%M%S.%fZ")
    incident_id = f"bloomberg-quota-{timestamp}"
    evidence = {
        "schema_version": 2,
        "incident_id": incident_id,
        "detected_at_utc": now.isoformat(),
        "source": source,
        "operation": operation,
        "matched_markers": detected,
        "service": normalized_service,
        "scope": stop_scope,
        "context": {key: _jsonable(value) for key, value in (context or {}).items()},
        "payload": _jsonable(payload),
        "payload_sha256": hashlib.sha256(
            _search_text(payload).encode("utf-8")
        ).hexdigest(),
    }
    evidence_path = incident_dir() / f"{incident_id}.json"
    _atomic_write_json(evidence_path, evidence)

    sentinel = {
        "schema_version": 2,
        "active": True,
        "activated_at_utc": evidence["detected_at_utc"],
        "incident_id": incident_id,
        "incident_path": str(evidence_path),
        "source": source,
        "operation": operation,
        "matched_markers": detected,
        "service": normalized_service,
        "scope": stop_scope,
        "clearance_policy": (
            "Do not clear until the applicable Bloomberg reset has occurred or "
            "Bloomberg support confirms access is safe. Clear with quota_guard.py "
            "clear --confirm CLEAR --reason '...'."
        ),
    }
    _atomic_write_json(hard_stop_path(), sentinel)

    warning = (
        f"Bloomberg {stop_scope} hard stop activated: {operation}; "
        f"markers={detected or ['unclassified quota marker']}"
    )
    print(f"BLOOMBERG HARD STOP: {warning}", file=sys.stderr)
    print(f"Incident: {evidence_path}", file=sys.stderr)
    if notify:
        _notify_macos("Bloomberg hard stop", warning[:240])
    return evidence_path


def read_hard_stop() -> dict[str, Any] | None:
    path = hard_stop_path()
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BloombergHardStop(
            f"Bloomberg hard-stop file is unreadable; failing closed: {path} ({exc})"
        ) from exc
    if not isinstance(payload, dict):
        raise BloombergHardStop(
            f"Bloomberg hard-stop file is invalid; failing closed: {path}"
        )
    return payload


def assert_bloomberg_calls_allowed(service: str | None = None) -> None:
    """Fail closed if the active stop applies to the requested service.

    Callers that omit ``service`` retain the conservative legacy behavior and
    are blocked by any active stop.
    """
    stop = read_hard_stop()
    if not stop or stop.get("active") is False:
        return
    requested = _normalize_service(service)
    scope = str(stop.get("scope") or "terminal")
    if requested is not None and scope != "terminal" and requested != scope:
        return
    raise BloombergHardStop(
        f"Bloomberg {requested or 'unspecified'} calls are disabled by the "
        f"{scope} hard stop. "
        f"Incident={stop.get('incident_id', 'unknown')} "
        f"operation={stop.get('operation', 'unknown')} "
        f"sentinel={hard_stop_path()}"
    )


def status() -> dict[str, Any]:
    stop = read_hard_stop()
    active = bool(stop and stop.get("active", True))
    return {
        "hard_stop_active": active,
        "scope": (stop or {}).get("scope", "terminal") if active else None,
        "bql_allowed": not active
        or (stop or {}).get("scope", "terminal") not in {"terminal", "bql"},
        "refdata_allowed": not active
        or (stop or {}).get("scope", "terminal") not in {"terminal", "refdata"},
        "sentinel_path": str(hard_stop_path()),
        "incident_directory": str(incident_dir()),
        "incident": stop,
    }


def clear_hard_stop(*, reason: str, confirm: str) -> Path:
    """Archive rather than delete the sentinel; require an explicit confirmation."""
    if confirm != "CLEAR":
        raise ValueError("Refusing to clear Bloomberg hard stop without --confirm CLEAR")
    if not reason.strip():
        raise ValueError("A non-empty clearance reason is required")
    path = hard_stop_path()
    stop = read_hard_stop()
    if stop is None:
        raise FileNotFoundError(f"No Bloomberg hard stop exists at {path}")
    now = datetime.now(timezone.utc)
    archive = incident_dir() / f"cleared-{now.strftime('%Y%m%dT%H%M%S.%fZ')}.json"
    cleared = dict(stop)
    cleared.update(
        {
            "active": False,
            "cleared_at_utc": now.isoformat(),
            "clearance_reason": reason.strip(),
        }
    )
    _atomic_write_json(archive, cleared)
    path.unlink()
    return archive


def reclassify_hard_stop(*, scope: str, reason: str, confirm: str) -> Path:
    """Archive the prior sentinel and atomically replace it with a new scope."""
    if confirm != "RECLASSIFY":
        raise ValueError(
            "Refusing to reclassify Bloomberg hard stop without --confirm RECLASSIFY"
        )
    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid Bloomberg hard-stop scope: {scope}")
    if not reason.strip():
        raise ValueError("A non-empty reclassification reason is required")
    path = hard_stop_path()
    stop = read_hard_stop()
    if stop is None:
        raise FileNotFoundError(f"No Bloomberg hard stop exists at {path}")
    now = datetime.now(timezone.utc)
    archive = incident_dir() / (
        f"reclassified-{now.strftime('%Y%m%dT%H%M%S.%fZ')}.json"
    )
    archived = dict(stop)
    archived.update(
        {
            "active": False,
            "reclassified_at_utc": now.isoformat(),
            "reclassification_reason": reason.strip(),
            "replacement_scope": scope,
        }
    )
    _atomic_write_json(archive, archived)
    replacement = dict(stop)
    replacement.update(
        {
            "schema_version": 2,
            "active": True,
            "scope": scope,
            "reclassified_at_utc": now.isoformat(),
            "reclassification_reason": reason.strip(),
            "prior_sentinel_archive": str(archive),
        }
    )
    _atomic_write_json(path, replacement)
    return archive


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="show the terminal-wide Bloomberg stop")
    clear = subparsers.add_parser("clear", help="archive and clear the active stop")
    clear.add_argument("--reason", required=True)
    clear.add_argument("--confirm", required=True)
    reclassify = subparsers.add_parser(
        "reclassify", help="archive and narrow/widen the active stop scope"
    )
    reclassify.add_argument("--scope", choices=sorted(VALID_SCOPES), required=True)
    reclassify.add_argument("--reason", required=True)
    reclassify.add_argument("--confirm", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.command == "status":
        payload = status()
        print(json.dumps(payload, indent=2, default=str))
        return 2 if payload["hard_stop_active"] else 0
    if args.command == "clear":
        archive = clear_hard_stop(reason=args.reason, confirm=args.confirm)
        print(f"Bloomberg hard stop cleared and archived at {archive}")
        return 0
    archive = reclassify_hard_stop(
        scope=args.scope, reason=args.reason, confirm=args.confirm
    )
    print(f"Bloomberg hard stop reclassified to {args.scope}; prior state at {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
