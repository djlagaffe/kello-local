import hashlib
import json
import ipaddress
import re
from datetime import datetime
import time
import unicodedata
from urllib.parse import urlsplit

ALLOWED = frozenset("""
c00 g20 m20 g21 a20 p21 d20 g22 p22 g23 p23 d23
g01 p01 d01 g06 p06 d06 d24 g26 p26 d26 g27 p27 d27
g28 p28 d28 g29 p29 d29 g50 p10 p11
g24 p24 g25 p25 g07 p07 g40 p40 p41 d41
""".split())
ERRORS = dict(zip("12345", ("no data", "invalid", "no space", "busy", "not implemented")))
TONE = "local:///1"
SETTINGS = {"volume": ("40", 0, 100), "brightness": ("07", 1, 100),
            "snooze": ("25", 1, 65535), "autoOff": ("24", 60, 65535)}


class ClockError(Exception):
    pass


class Conflict(Exception):
    pass


def fingerprint(fields):
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def wire(s):
    check(isinstance(s, str) and not any(c in s for c in "\r\n\0"))
    return s


def check(ok):
    if not ok:
        raise ValueError("Invalid input")


def clean(s):
    check(isinstance(s, str) and all(unicodedata.category(c) not in ("Cc", "Cs", "Cf") for c in s))
    return s


def name(s):
    check(clean(s).strip() and len(s.encode()) <= 40)
    return s


def url(s):
    clean(s)
    if not s.startswith("http://"):
        raise ValueError("the clock is only proven with plain http")
    check(len(s.encode()) <= 200 and not any(c.isspace() or c in '\\<>"' for c in s))
    parts = urlsplit(s)
    check(parts.hostname and parts.username is None and (parts.port is None or parts.port > 0))
    check(not parts.path.lower().endswith((".m3u", ".m3u8", ".pls", ".asx")))
    host = parts.hostname
    if ":" in host:
        ipaddress.IPv6Address(host)
    else:
        labels = host.rstrip(".").encode("idna").decode().split(".")
        check(all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?", label)
                  for label in labels))
    return s


def escape(s):
    return "".join("\\" + c if c in "\\/:" else c for c in wire(s))


def split(s):
    fields = [""]
    escaped = False
    for c in s:
        if escaped:
            fields[-1] += c
            escaped = False
        elif c == "\\":
            escaped = True
        elif c == ":":
            fields.append("")
        else:
            fields[-1] += c
    if escaped:
        raise ClockError("Incomplete escape")
    return fields


def number(n, low, high):
    check(type(n) is int and low <= n <= high)
    return n


def boolean(b):
    check(type(b) is bool)
    return b


def hx(n):
    return format(n, "x")


def fields(data, *keys):
    check(type(data) is dict and set(data) == set(keys))


class Clock:
    def __init__(self, sock, connect=None):
        self.connect = connect
        self.sock = sock
        self.buffer = bytearray()

        self.deadline = float("inf")
        self.failures = {}

    def remaining(self):
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        return min(3, left)

    def ask(self, command, data=""):
        check(type(command) is str and command in ALLOWED)
        frame = ("\n0" + command + wire(data) + "\r").encode()
        self.remaining()
        if self.sock is None:
            self.sock = self.connect()
            if command != "c00":
                self.ask("c00")
        self.sock.settimeout(self.remaining())
        self.sock.sendall(frame)
        end = time.monotonic() + self.remaining()
        while True:
            if time.monotonic() >= end:
                raise TimeoutError
            if b"\r" not in self.buffer:
                if len(self.buffer) > 8192:
                    raise ClockError("Oversized reply")
                self.sock.settimeout(max(.001, end - time.monotonic()))
                chunk = self.sock.recv(4096)
                if not chunk:
                    raise ClockError("Clock disconnected")
                self.buffer.extend(chunk)
                continue
            raw, _, self.buffer = self.buffer.partition(b"\r")
            if raw[:2] != b"\n0" or raw[3:5] != command[1:].encode():
                continue
            status = chr(raw[2])
            if status == "1" and command.startswith("g"):
                return None
            if status != "0":
                raise ClockError("Clock error: " + ERRORS.get(status, "unknown status"))
            return raw[5:].decode("utf-8", errors="replace")

    def read_alarm(self, i):
        raw = self.ask("g21", hx(i))
        if raw is None:
            raise Conflict
        a = split(raw)
        if len(a) != 12 or int(a[0], 16) != i:
            raise ClockError("Invalid alarm reply")
        return a

    def alarm(self, i):
        a = self.read_alarm(i)
        flags, hour, minute, days, volume = (int(x, 16) for x in a[1:6])
        return dict(id=i, fingerprint=fingerprint(a), enabled=bool(flags & 1), hour=hour, minute=minute,
                    important=bool(flags & 4), gradual=bool(flags & 8),
                    targetHour=int(a[6] or "0", 16), targetMinute=int(a[7] or "0", 16),
                    targetDays=int(a[8] or "0", 16), targetStart=int(a[9] or "0", 16),
                    days=days if flags & 2 else 0, volume=volume, name=a[10], uri=a[11])

    def optional(self, read, key=None):
        count, retry = self.failures.get(key, (0, 0))
        if retry > time.monotonic() or self.deadline <= time.monotonic():
            return None
        try:
            value = read()
            self.failures.pop(key, None)
            return value
        except (Conflict, ClockError, OSError, ValueError, OverflowError):
            if key and time.monotonic() < self.deadline:
                self.failures[key] = (count + 1, time.monotonic() + 30 if count else 0)
            # A late or partial reply must never reach the next query.
            if self.sock is not None:
                self.sock.close()
            self.sock = None
            self.buffer.clear()
            return None

    def reading(self, resource):
        from .extras import parse

        raw = self.ask("g" + resource)
        if resource == "24" and raw is None:
            self.auto_disabled = True
        return parse(resource, raw) if raw else None

    def overview(self):
        from .extras import zone

        raw_mask = self.ask("g20")
        if not raw_mask:
            raise ClockError("Alarm list unavailable")
        mask = number(int(raw_mask, 16), 0, 255)
        alarms = []
        for i in range(8):
            if mask & (1 << i):
                alarm = self.optional(lambda: self.alarm(i), f"alarm{i}")
                alarms.append(alarm or dict(id=i, unreadable=True))

        def state_info():
            raw = self.ask("g22")
            if raw is None:
                return None
            state, current, epoch, next_id, *_ = split(raw)
            stamp = int(epoch, 16) if epoch else None
            return dict(state=state, currentId=int(current, 16) if current else None,
                        nextEpoch=stamp, nextId=int(next_id, 16) if next_id else None,
                        nextAlarm=datetime.fromtimestamp(stamp, zone()).isoformat() if stamp else None)

        result = dict(connected=True, alarms=alarms, state=None, currentId=None,
                      nextEpoch=None, nextId=None, nextAlarm=None)
        result.update(self.optional(state_info, "state") or {})
        resources = {key: spec[0] for key, spec in SETTINGS.items()}
        resources.update(muted="23", locale="01", screen="06", sleep="26",
                         alarmFlags="27", limit="28", bedtime="29", stats="50")
        for key, resource in resources.items():
            value = self.optional(lambda: self.reading(resource), key)
            result[key] = bool(value) if key == "muted" and value is not None else value
        result["autoOffEnabled"] = (False if getattr(self, "auto_disabled", False)
                                    else True if result["autoOff"] else None)
        return result

    def write_alarm(self, op, i, enabled, values=None, sound=None, important=None, target="keep", expected=None):
        old = self.read_alarm(i) if op != "add" else ["0"] * 10
        if op != "add" and fingerprint(old) != expected:
            raise Conflict
        if op == "delete":
            return self.ask("d20", hx(i))
        flags = (int(old[1], 16) & ~1) | enabled
        if values:
            flags = (flags & ~2) | (2 if values[2] else 0)
            old[2:6] = map(hx, values)
        if important is not None:
            flags = flags & ~4 | (4 if important else 0)
        if target != "keep":
            flags &= ~8
            old[6:10] = ["0"] * 4
            if target:
                flags |= 10
                old[6:10] = map(hx, [*target, int(time.time())])
        if flags & 8 and (values or enabled) and not (flags & 2 and int(old[4], 16)):
            raise ValueError("gradual")
        old[1] = hx(flags)
        if sound:
            old[10:] = sound
        body = ":".join(map(escape, old))
        if op == "add":
            return {"id": int(self.ask("a20", body.split(":", 1)[1]), 16)}
        self.ask("p21", body)


def prepare(op, d):
    if op == "status":
        fields(d)
        return Clock.overview
    if op in ("stop", "snooze", "stop-radio"):
        fields(d)
        return lambda c: c.ask("d41") if op == "stop-radio" else c.ask("p22", op)
    if op == "mute":
        fields(d, "muted")
        cmd = "p23" if boolean(d["muted"]) else "d23"
        return lambda c: c.ask(cmd, "1")
    if op == "play":
        fields(d, "url")
        body = "uri:" + escape(url(d["url"]))
        return lambda c: c.ask("p41", body)
    if op == "settings":
        fields(d, "key", "value")
        key = d["key"]
        check(isinstance(key, str) and key in SETTINGS)
        resource, low, high = SETTINGS[key]
        value = hx(number(d["value"], low, high))
        return lambda c: c.ask("p" + resource, value)

    if op not in ("add", "edit", "delete", "toggle"):
        from .extras import extra
        return extra(op, d)
    i = None if op == "add" else number(d.get("id"), 0, 7)
    expected = d.get("fingerprint")
    if i is not None:
        check(isinstance(expected, str) and re.fullmatch("[0-9a-f]{64}", expected))
    if op == "delete":
        fields(d, "id", "fingerprint")
        return lambda c: c.write_alarm(op, i, False, expected=expected)
    enabled = boolean(d.get("enabled"))
    if op == "toggle":
        fields(d, "id", "enabled", "fingerprint")
        return lambda c: c.write_alarm(op, i, enabled, expected=expected)
    keys = ["enabled", "hour", "minute", "days", "volume"]
    if op == "edit":
        keys.extend(["id", "fingerprint"])
    sound = None
    if op == "add" or "uri" in d:
        keys.extend(["name", "uri"])
        sound = [name(d.get("name")), TONE if d.get("uri") == TONE else url(d.get("uri"))]
    important = None
    target = "keep"
    if "important" in d:
        keys.append("important")
        important = boolean(d["important"])
    if "target" in d:
        keys.append("target")
        target = d["target"]
        if target is not None:
            fields(target, "hour", "minute", "days")
            target = [number(target["hour"], 0, 23), number(target["minute"], 0, 59),
                      number(target["days"], 1, 65535)]
    fields(d, *keys)
    values = [number(d[k], 0, limit) for k, limit in
              zip(keys[1:5], (23, 59, 127, 100))]
    if isinstance(target, list) and not values[2]:
        raise ValueError("gradual")
    return lambda c: c.write_alarm(op, i, enabled, values, sound, important, target, expected)
