import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from .clock import boolean, check, escape, fields, hx, name, number, split, url, TONE


def zone():
    return ZoneInfo(os.getenv("TZ") or "Europe/Zurich")


def offsets(now, tz):
    def offset(epoch):
        return int(datetime.fromtimestamp(epoch, tz).utcoffset().total_seconds())

    current = offset(now)
    low = now
    for _ in range(370):
        high = low + 86400
        if offset(high) != current:
            while high - low > 1:
                mid = (low + high) // 2
                if offset(mid) == current:
                    low = mid
                else:
                    high = mid
            return encode(current, high, offset(high))
        low = high
    return hx(current)


def encode(*values):
    return ":".join(map(hx, values))


def sync(clock):
    tz = zone()
    seconds, nanos = divmod(time.time_ns(), 10**9)
    clock.ask("p10", encode(seconds, nanos))
    clock.ask("p11", offsets(seconds, tz))


def parse(resource, raw):
    if resource == "50":
        entries = raw.split(":")
        check(len(entries) == 7)
        result = []
        for entry in entries:
            parts = entry.split(",") if entry else [""] * 4
            check(len(parts) == 4)
            result.append(dict(zip(("alarm", "snoozes", "wake", "off"),
                                   (int(x, 16) if x else None for x in parts))))
        return result
    keys = {"26": "remaining duration flags brightness volume",
            "28": "flags target days resetDay", "29": "flags hour minute"}
    if resource not in keys:
        return int(raw, 16)
    labels = keys[resource].split()
    values = split(raw)
    if resource == "26":
        labels.extend(["name", "uri"])
    check(len(values) == len(labels))
    return {k: v if k in ("name", "uri") else int(v, 16)
            for k, v in zip(labels, values)}


def extra(op, d):
    if op == "sync":
        fields(d)
        return sync
    deletes = {"disable-auto-off": "24", "stop-sleep": "26",
               "remove-limit": "28", "remove-bedtime": "29"}
    if op in deletes:
        fields(d)
        return lambda clock: clock.ask("d" + deletes[op])
    flags = {"display24": ("01", 1), "alwaysOn": ("06", 1),
             "sound": ("27", 1), "doubleTap": ("27", 2), "remoteOnly": ("27", 4)}
    if op in flags:
        fields(d, "enabled")
        resource, bit = flags[op]
        command = ("p" if boolean(d["enabled"]) else "d") + resource
        return lambda clock: clock.ask(command, hx(bit))
    if op == "sleep":
        fields(d, "duration", "flags", "brightness", "volume", "name", "uri")
        body = encode(number(d["duration"], 1, 65535), number(d["flags"], 0, 3),
                      number(d["brightness"], 0, 100), number(d["volume"], 0, 100))
        if d["flags"] & 2 or d["name"] or d["uri"]:
            name(d["name"])
            if d["uri"] != TONE:
                url(d["uri"])
        body += ":" + escape(d["name"]) + ":" + escape(d["uri"])
        return lambda clock: clock.ask("p26", body)
    if op == "limit":
        fields(d, "target", "days")
        target = number(d["target"], 0, 255)
        days = number(d["days"], 0, 127)

        def limit(clock):
            raw = clock.ask("g28")
            flags = 0 if raw is None else parse("28", raw)["flags"]
            return clock.ask("p28", encode(flags, target, days))

        return limit
    if op == "bedtime":
        fields(d, "star", "hour", "minute")
        star = boolean(d["star"])
        hour = number(d["hour"], 0, 23)
        minute = number(d["minute"], 0, 59)

        def bedtime(clock):
            raw = clock.ask("g29")
            flags = 0 if raw is None else parse("29", raw)["flags"]
            return clock.ask("p29", encode(flags & ~1 | star, hour, minute))

        return bedtime
    raise ValueError
