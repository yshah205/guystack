"""Report subscription usage for each provider without calling a model.

Claude: `claude auth status` for the billing route and the local `/usage`
screen for each window. Codex: the newest rate-limit event in its session logs.
Gemini (Antigravity) keeps no local usage data, so it always reports
unverified. Every reading goes through quota.assess: 80% warns, 95% stops, and
missing, stale or expired readings block until refreshed.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import select
import subprocess
import time
from zoneinfo import ZoneInfo

from quota import Reading, assess

API_KEY_VARS = {
    "claude": ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
               "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"),
    "codex": ("OPENAI_API_KEY", "CODEX_API_KEY"),
}
CLAUDE_REQUIRED = ("session", "week:allmodels")
CODEX_REQUIRED = ("5h", "week")
PROBE_DIR = Path.home() / ".guystack/usage-probe"
MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
# Stay inside one "Current ..." section so a missing value cannot borrow the next one's.
WITHIN = r"(?:(?!Current).)*?"


def _clock(text):
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?([ap]m)", text)
    hour = int(match[1]) % 12 + (12 if match[3] == "pm" else 0)
    return hour, int(match[2] or 0)


def parse_claude_screen(text, now):
    """Parse the /usage screen. Whitespace is dropped because the TUI places
    characters with cursor moves, so spacing in a capture is unreliable."""
    flat = re.sub(r"\s+", "", text)
    readings = {}
    for match in re.finditer(
        rf"Currentsession{WITHIN}(\d+(?:\.\d+)?)%used{WITHIN}"
        rf"Resets(\d{{1,2}}(?::\d{{2}})?[ap]m)\(([\w/+-]+)\)", flat,
    ):
        local = now.astimezone(ZoneInfo(match[3]))
        hour, minute = _clock(match[2])
        reset = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if reset <= local:
            reset += timedelta(days=1)
        readings["session"] = Reading(float(match[1]), now, reset)
    for match in re.finditer(
        rf"Currentweek\(([^)]*)\){WITHIN}(\d+(?:\.\d+)?)%used{WITHIN}"
        rf"Resets([A-Z][a-z]{{2}})(\d{{1,2}})(?:,(\d{{4}}))?at"
        rf"(\d{{1,2}}(?::\d{{2}})?[ap]m)\(([\w/+-]+)\)", flat,
    ):
        tz = ZoneInfo(match[7])
        hour, minute = _clock(match[6])
        local = now.astimezone(tz)
        year = int(match[5]) if match[5] else local.year
        reset = datetime(year, MONTHS[match[3]], int(match[4]), hour, minute, tzinfo=tz)
        if not match[5] and reset <= local:
            reset = reset.replace(year=year + 1)
        readings["week:" + match[1].lower()] = Reading(float(match[2]), now, reset)
    return readings


def strip_terminal(raw):
    text = re.sub(rb"\x1b\[(\d*)C", lambda m: b" " * int(m[1] or 1), raw)
    text = re.sub(rb"\x1b\[[0-9;?<>]*[A-Za-z~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
                  rb"|\x1b[=>()][A-Z0-9]?", b"", text)
    return text.decode("utf-8", "replace")


def capture_claude_screen(timeout=25):
    """Open Claude Code in an empty probe folder, type /usage and read the screen.
    No prompt is sent, so no model tokens are used."""
    import pty
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(PROBE_DIR)
        os.environ.update(COLUMNS="120", LINES="45")
        os.execvp("claude", ["claude", "--setting-sources", "project", "--strict-mcp-config"])
    buffer = b""

    def pump(seconds, until=None):
        nonlocal buffer
        end = time.monotonic() + seconds
        while time.monotonic() < end and not (until and until()):
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    buffer += os.read(fd, 65536)
                except OSError:
                    return

    def send(data):
        try:
            os.write(fd, data)
        except OSError:
            pass

    try:
        pump(10, lambda: re.search(rb"shortcuts|[Tt]rust", buffer))
        if re.search(rb"[Tt]rust", buffer):
            # Only the dedicated empty probe folder is ever trusted.
            send(b"\x1b[B")
            pump(0.5)
            send(b"\r")
            pump(8, lambda: b"shortcuts" in buffer)
        start = len(buffer)
        send(b"/usage")
        pump(1)
        send(b"\r")
        pump(timeout, lambda: len(re.findall(
            r"Resets[^()]*\([\w/+-]+\)",
            re.sub(r"\s+", "", strip_terminal(buffer[start:])))) >= 2)
        pump(0.5)
        return strip_terminal(buffer[start:])
    finally:
        try:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
        except OSError:
            pass


def claude_route():
    try:
        status = json.loads(subprocess.run(
            ["claude", "auth", "status"], capture_output=True, text=True, timeout=20,
        ).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False, "auth status unavailable"
    plan = status.get("subscriptionType")
    ok = (status.get("loggedIn") and status.get("authMethod") == "claude.ai"
          and status.get("apiProvider") == "firstParty" and bool(plan))
    return bool(ok), f"{plan or 'no'} plan via {status.get('authMethod')}"


def read_codex(sessions=Path.home() / ".codex/sessions"):
    """Return (readings, plan, credits) from the newest populated rate-limit event."""
    for path in sorted(sessions.glob("*/*/*/*.jsonl"), key=os.path.getmtime, reverse=True)[:20]:
        latest = None
        with path.open() as handle:
            for line in handle:
                if '"rate_limits"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                limits = _find(event, "rate_limits")
                if limits and limits.get("limit_id") == "codex" and limits.get("primary"):
                    latest = (event.get("timestamp"), limits)
        if latest:
            stamp, limits = latest
            observed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            readings = {}
            for key in ("primary", "secondary"):
                window = limits.get(key)
                if window:
                    minutes = window["window_minutes"]
                    name = {300: "5h", 10080: "week"}.get(minutes, f"{minutes}m")
                    readings[name] = Reading(
                        float(window["used_percent"]), observed,
                        datetime.fromtimestamp(window["resets_at"], timezone.utc))
            return readings, limits.get("plan_type"), limits.get("credits") or {}
    return {}, None, {}


def _find(value, key):
    if isinstance(value, dict):
        if key in value:
            return value[key]
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            found = _find(item, key)
            if found is not None:
                return found
    return None


def codex_route(plan):
    try:
        status = subprocess.run(["codex", "login", "status"], capture_output=True,
                                text=True, timeout=20)
        text = status.stdout + status.stderr
    except (OSError, subprocess.SubprocessError):
        return False, "login status unavailable"
    ok = "ChatGPT" in text and plan not in (None, "free")
    return ok, f"{plan or 'unknown'} plan via {'ChatGPT' if 'ChatGPT' in text else 'unknown login'}"


def api_key_overrides(provider, environ=os.environ):
    return [name for name in API_KEY_VARS.get(provider, ()) if environ.get(name)]


def check(provider, now, max_age):
    """Return a report dict for one provider."""
    notes = []
    if provider == "claude":
        verified, route = claude_route()
        try:
            readings = parse_claude_screen(capture_claude_screen(), now)
        except OSError as error:
            readings, notes = {}, [f"usage screen unavailable: {error}"]
        required = tuple(dict.fromkeys(CLAUDE_REQUIRED + tuple(readings)))
    elif provider == "codex":
        readings, plan, credits = read_codex()
        verified, route = codex_route(plan)
        if credits.get("has_credits"):
            notes.append("credits available: usage past 100% could bill them")
        required = tuple(dict.fromkeys(CODEX_REQUIRED + tuple(readings)))
        if readings:
            age = now - next(iter(readings.values())).observed_at
            notes.append(f"last Codex reading {int(age.total_seconds() // 60)} min old; "
                         "any Codex turn refreshes it")
    elif provider == "gemini":
        verified, route, readings, required = False, "unknown", {}, ("daily",)
        notes.append("Antigravity keeps no local usage data")
    else:
        raise ValueError(f"Unknown provider {provider}")
    overrides = api_key_overrides(provider)
    if overrides:
        verified = False
        notes.append("API billing override set: " + ", ".join(overrides))
    decision = assess(required, readings, subscription_verified=verified,
                      now=now, max_age=max_age)
    return {"provider": provider, "route": route, "subscription_verified": verified,
            "readings": readings, "decision": decision, "notes": notes}


def status_word(decision):
    if decision.eligible:
        return "WARN" if decision.warnings else "OK"
    return "STOP" if decision.stopped else "BLOCKED"


def render(report):
    decision = report["decision"]
    lines = [f"{report['provider']}: {status_word(decision)}  ({report['route']})"]
    for name, reading in report["readings"].items():
        flag = ("  stop" if name in decision.stopped else "  warn" if name in decision.warnings
                else "  unverified" if name in decision.unverified else "")
        reset = reading.resets_at.astimezone().strftime("%b %d %H:%M %Z")
        lines.append(f"  {name:<16}{reading.used_percent:>5.0f}%  resets {reset}{flag}")
    for name in decision.unverified:
        if name not in report["readings"]:
            lines.append(f"  {name:<16}  no reading")
    if not report["subscription_verified"]:
        lines.append("  subscription route not verified")
    lines += [f"  note: {note}" for note in report["notes"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("providers", nargs="*", default=["claude", "codex", "gemini"],
                        choices=["claude", "codex", "gemini"])
    parser.add_argument("--max-age", type=float, default=15,
                        help="Oldest acceptable reading in minutes (default 15)")
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    reports = [check(p, now, timedelta(minutes=args.max_age)) for p in args.providers]
    print("\n".join(render(report) for report in reports))
    return 0 if all(report["decision"].eligible for report in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
