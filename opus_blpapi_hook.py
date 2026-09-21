"""
=============================================================================
SCRIPT NAME: opus_blpapi_hook.py
=============================================================================

DESCRIPTION:
    Puts every direct `import blpapi` user behind the same budget gate and
    hard stop as bbg.py, without editing those scripts.

    81 Python files under AAA Backup import blpapi directly (2026-09-21 count)
    instead of going through bbg.py's BBG class, so they bypassed the master
    ledger entirely. Every Bloomberg script must already run under the
    OpusBloomberg virtual environment, so this module is loaded at interpreter
    start-up by a .pth file in that environment's site-packages
    (opusbloomberg_gate.pth, written by `python opus_blpapi_hook.py install`).
    When blpapi is imported it patches blpapi.Session:

      - sendRequest -> budget_gate.gated_send (hard stop, daily and monthly
        ceilings, per-caller allowance, master ledger), then the real send;
      - subscribe   -> the same gate, counting each subscribed topic's security;
      - nextEvent / tryNextEvent -> scan RESPONSE/PARTIAL_RESPONSE messages for
        Bloomberg quota errors and record a hard stop (quota_guard) when one
        arrives, so a rogue script's -4001/-4002 stops every other script too.
        Sessions owned by bbg.py are skipped here because bbg.py already does
        this itself.

    Requests sent by bbg.py are already inside the gate; a thread-local flag
    in budget_gate makes the patched sendRequest pass them straight through,
    so nothing is charged twice.

INPUT FILES: none directly (budget_gate.py and quota_guard.py read theirs).

OUTPUT FILES:
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv/lib/python3.12/site-packages/opusbloomberg_gate.pth
        written by `install`, removed by nothing -- delete by hand to uninstall
    (plus budget_gate.py / master_ledger.py / quota_guard.py outputs)

VERSION: 1.0
LAST UPDATED: 2026-09-21
AUTHOR: Claude (for Arjun Divecha)

DEPENDENCIES: standard library; blpapi is patched only if and when imported.

USAGE:
    python opus_blpapi_hook.py install   # write the .pth into this interpreter
    python opus_blpapi_hook.py check     # confirm blpapi comes up patched

NOTES:
    - Any failure while *installing* the patch is printed to stderr and the
      interpreter carries on; a failure while *checking a request* refuses the
      request (fail closed), because an unchecked send is exactly the bug.
=============================================================================
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PATCHED_FLAG = "_opus_gate_patched"
_MANAGED_ATTR = "_opus_bbg_managed"


def _topic_security(topic: str) -> str:
    """'//blp/mktdata/ticker/IBM US Equity?fields=..' -> 'IBM US Equity'."""
    t = topic.split("?", 1)[0]
    for prefix in ("//blp/mktdata/ticker/", "//blp/mktdata/", "/ticker/"):
        if t.startswith(prefix):
            t = t[len(prefix):]
            break
    return t.strip()


def _subscription_securities(subscription_list) -> list[str]:
    out = []
    for i in range(subscription_list.size()):
        out.append(_topic_security(str(subscription_list.topicStringAt(i))))
    return out


def _scan_event_for_quota(session, event, blpapi) -> None:
    if event is None or getattr(session, _MANAGED_ATTR, False):
        return
    try:
        if event.eventType() not in (blpapi.Event.RESPONSE, blpapi.Event.PARTIAL_RESPONSE):
            return
        import quota_guard
        for msg in event:
            try:
                payload = msg.toPy()
            except Exception:  # noqa: BLE001
                payload = str(msg)
            if quota_guard.is_quota_error(payload):
                quota_guard.record_quota_breach(
                    source="OpusBloomberg/opus_blpapi_hook.py (direct blpapi caller)",
                    operation="direct blpapi response",
                    payload=payload,
                    context={"argv": sys.argv[:3]},
                    service="refdata",
                )
                return
    except Exception as exc:  # noqa: BLE001 - never break the caller's event loop
        print(f"[opus_blpapi_hook] quota scan failed: {exc}", file=sys.stderr)


def patch(blpapi) -> None:
    Session = blpapi.Session
    if getattr(Session, _PATCHED_FLAG, False):
        return
    if str(_HERE) not in sys.path:
        sys.path.append(str(_HERE))
    import budget_gate

    orig_send = Session.sendRequest
    orig_sub = Session.subscribe
    orig_next = Session.nextEvent
    orig_try = Session.tryNextEvent

    def sendRequest(self, request, *args, **kwargs):
        return budget_gate.gated_send(request, lambda: orig_send(self, request, *args, **kwargs))

    def subscribe(self, subscriptionList, *args, **kwargs):
        secs = _subscription_securities(subscriptionList)
        return budget_gate.gated_send(
            None, lambda: orig_sub(self, subscriptionList, *args, **kwargs),
            securities=secs, n_fields=1)

    def nextEvent(self, *args, **kwargs):
        ev = orig_next(self, *args, **kwargs)
        _scan_event_for_quota(self, ev, blpapi)
        return ev

    def tryNextEvent(self, *args, **kwargs):
        ev = orig_try(self, *args, **kwargs)
        _scan_event_for_quota(self, ev, blpapi)
        return ev

    Session.sendRequest = sendRequest
    Session.subscribe = subscribe
    Session.nextEvent = nextEvent
    Session.tryNextEvent = tryNextEvent
    setattr(Session, _PATCHED_FLAG, True)


class _PatchOnImport(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Import hook: let blpapi load normally, then patch it."""

    def find_spec(self, fullname, path, target=None):
        if fullname != "blpapi":
            return None
        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec("blpapi")
        finally:
            sys.meta_path.insert(0, self)
        if spec is None or spec.loader is None:
            return None
        real_exec = spec.loader.exec_module

        def exec_module(module):
            real_exec(module)
            try:
                patch(module)
            except Exception as exc:  # noqa: BLE001
                print(f"[opus_blpapi_hook] FAILED to patch blpapi: {exc}", file=sys.stderr)
                raise

        spec.loader.exec_module = exec_module
        return spec


def install_hook() -> None:
    """Called from the .pth at start-up."""
    if "blpapi" in sys.modules:
        patch(sys.modules["blpapi"])
        return
    if not any(isinstance(f, _PatchOnImport) for f in sys.meta_path):
        sys.meta_path.insert(0, _PatchOnImport())


PTH_NAME = "opusbloomberg_gate.pth"
PTH_LINE = (
    "import sys; p = {here!r}; p in sys.path or sys.path.append(p); "
    "import opus_blpapi_hook; opus_blpapi_hook.install_hook()\n"
)


def _install() -> int:
    import site
    target = Path(site.getsitepackages()[0]) / PTH_NAME
    target.write_text(PTH_LINE.format(here=str(_HERE)))
    print(f"wrote {target}")
    return 0


def _check() -> int:
    import blpapi
    ok = getattr(blpapi.Session, _PATCHED_FLAG, False)
    print(f"interpreter {sys.executable}: blpapi {blpapi.__version__} "
          f"{'PATCHED -- gated' if ok else 'NOT PATCHED -- ungated'}")
    return 0 if ok else 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "install":
        sys.exit(_install())
    if cmd == "check":
        sys.exit(_check())
    print("usage: python opus_blpapi_hook.py install|check")
    sys.exit(2)
