import base64
import select
import time
import ipaddress
import json
import logging
import os
import socket
import signal
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import extras, library
from .sessions import Sessions
from .clock import Clock, ClockError, Conflict, check, fields, name, prepare, url

ROOT = Path(__file__).resolve().parent.parent
STATIC = {"/favicon.svg": ("favicon.svg", "image/svg+xml"),
          "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
REGIONS = ("Switzerland", "UK", "Recife (Brazil)", "Other")
REQUEST_SECONDS = 5
STATUS_SECONDS = 8


def timezone_delay(payload, now):
    parts = payload.split(":")
    if len(parts) == 1:
        return 21600
    return min(21600, max(0, int(parts[1], 16) + 60 - now))


def send_timezone(srv):
    if not srv.lock.acquire(timeout=0.5):
        raise TimeoutError
    try:
        clock = Clock(None, lambda: socket.create_connection(srv.clock, clock.remaining()))
        clock.deadline = time.monotonic() + 2
        try:
            clock.ask("c00")
            payload = extras.offsets(int(time.time()), extras.zone())
            clock.ask("p11", payload)
            return payload
        finally:
            if clock.sock is not None:
                clock.sock.close()
    finally:
        srv.lock.release()


def timezone_loop(srv, stop):
    delay = 5
    while not stop.wait(delay):
        try:
            payload = send_timezone(srv)
            delay = timezone_delay(payload, time.time())
            result = "sent"
            logging.info("Automatic time zone sent")
        except Exception as exc:
            delay = 300
            result = "failed"
            logging.warning("Automatic time zone failed (%s)", type(exc).__name__)
        srv.auto_timezone = dict(result=result, time=int(time.time()))


def start_timezone(srv, stop):
    if srv.auto_timezone["result"] == "off":
        logging.info("Automatic time zone off")
        return None
    worker = threading.Thread(target=timezone_loop, args=(srv, stop), daemon=True)
    worker.start()
    return worker


class DamagedStations(Exception):
    pass


def load_stations(path, strict=False):
    try:
        rows = json.loads(path.read_text())
        check(isinstance(rows, list))
        for row in rows:
            fields(row, "name", "url", "region")
            check(all(isinstance(v, str) for v in row.values()))
        return rows
    except FileNotFoundError:
        return []
    except (ValueError, OSError, RecursionError):
        if strict:
            raise DamagedStations from None
        return []


def valid_host(host, allowed):
    if not host.isascii() or any(c in host for c in " /?#@\\%\t\r\n"):
        return False
    try:
        parsed = urlsplit("//" + host)
        h = parsed.hostname
        if not h or parsed.port == 0:
            return False
        canonical = f"[{h}]" if ":" in h else h
        if parsed.port is not None:
            canonical += f":{parsed.port}"
        if canonical != host:
            return False
        if h == "localhost" or h in allowed or host in allowed:
            return True
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def stations(path, op, d):
    if op == "stations":
        saved = load_stations(path)
        defaults = load_stations(ROOT / "stations.json")
        return defaults + [dict(s, custom=True) for s in saved]
    # Never overwrite a damaged file with the fallback list.
    saved = load_stations(path, strict=True)
    if op == "station-add":
        fields(d, "region", "name", "url")
        check(d["region"] in REGIONS)
        for key, validate in (("name", name), ("url", url)):
            try:
                validate(d[key])
            except ValueError:
                raise ValueError(key + "Hint") from None
        if any(s["url"] == d["url"] for s in saved):
            raise ValueError("duplicate")
        if len(saved) >= 200:
            raise ValueError("full")
        saved.append(d)
    else:
        fields(d, "url")
        check(isinstance(d["url"], str))
        saved = [s for s in saved if s["url"] != d["url"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(saved, f)
    os.replace(f.name, path)
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(REQUEST_SECONDS)
        self.timer = threading.Timer(REQUEST_SECONDS, self.expire)
        self.timer.start()

    def expire(self):
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def finish(self):
        self.timer.cancel()
        super().finish()

    def end_headers(self):
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'self'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def reply(self, data, status=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        if getattr(self, "cookie", None):
            self.send_header("Set-Cookie", self.cookie)
        if getattr(self, "session", None):
            self.send_header("X-Kello-Session", "1")
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def error(self, code, message):
        self.reply({"error": message}, code)

    def do_GET(self):
        try:
            self.route()
        except DamagedStations:
            self.error(500, "Stations file damaged")
        except ConnectionError:
            return
        except (ValueError, RecursionError) as exc:
            message = "the clock is only proven with plain http"
            known = (message, "nameHint", "urlHint", "duplicate", "full", "gradual")
            self.error(400, str(exc) if str(exc) in known else "Invalid input")
        except Exception:
            self.error(500, "Server error")

    do_POST = do_GET

    def parse_request(self):
        if not super().parse_request():
            return False
        if self.request_version == "HTTP/0.9" or not hasattr(self, "headers"):
            return False
        host = self.headers.get("Host", "").lower()
        if len(self.headers.get_all("Host", [])) != 1 or not valid_host(host, self.server.allowed):
            self.error(403, "Host denied")
            return False
        self.host = host
        return True

    def route(self):
        host = self.host
        post = self.command == "POST"
        d = {}
        if self.path.startswith("/api/") and any(
                v.lower() == "cross-site" for v in self.headers.get_all("Sec-Fetch-Site", [])):
            return self.error(403, "Cross-site request denied")
        auth = self.server.auth
        self.session = auth and auth.lookup(self.headers.get("Cookie", ""))
        login = post and self.path == "/api/login"
        if self.path.startswith("/api/"):
            authorization = self.headers.get("Authorization")
            if not post and not authorization and self.headers.get("X-Kello") != "1":
                return self.error(403, "X-Kello required")
            if auth and not login and not self.session:
                scheme, _, token = (authorization or "").partition(" ")
                if scheme.lower() != "basic":
                    return self.error(401, "Sign in required")
                code = auth.check(self.client_address[0], token.encode("latin1"), basic=True)
                if code != 200:
                    return self.error(code, "Sign in required")
        if post:
            origins = self.headers.get_all("Origin", [])
            if origins and (len(origins) != 1 or origins[0].lower() not in
                            ("http://" + host, "https://" + host)):
                return self.error(403, "Origin denied")
            if len(self.headers.get_all("Content-Type", [])) != 1 or self.headers.get_content_type() != "application/json":
                return self.error(415, "JSON required")
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096 or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length")) != 1:
                return self.error(413, "Invalid body size")
            body = self.rfile.read(size)
            check(len(body) == size)
            d = json.loads(body.decode())
            check(type(d) is dict)
        elif self.path in STATIC:
            file, mime = STATIC[self.path]
            if self.path == "/" and auth and not self.session:
                file = "login.html"
            return self.reply((ROOT / "static" / file).read_bytes(), mime=mime)
        elif self.path == "/health":
            return self.reply({"ok": True})

        self.timer.cancel()
        op = self.path.removeprefix("/api/")
        if not self.path.startswith("/api/") or post == (op in ("status", "stations")):
            return self.error(404, "Unknown endpoint")
        if op in ("login", "logout"):
            if not auth:
                return self.error(404, "Authentication disabled")
            if login:
                fields(d, "username", "password")
                user, password = d["username"], d["password"]
                check(type(user) is str and type(password) is str and ":" not in user)
                code = auth.check(self.client_address[0], base64.b64encode(f"{user}:{password}".encode()))
                if code != 200:
                    return self.error(code, "Sign in required")
            self.cookie = auth.update(self.session, login)
            return self.reply({"ok": True})
        if op == "search":
            try:
                return self.reply(library.search(d))
            except PermissionError:
                return self.error(403, "Search disabled")
            except OSError:
                return self.error(502, "Search unavailable")
        if op in ("stations", "station-add", "station-delete"):
            with self.server.station_lock:
                result = stations(self.server.data, op, d)
        else:
            action = prepare(op, d)
            try:
                srv = self.server
                cold = op == "status" and srv.cached is None
                if not srv.lock.acquire(timeout=STATUS_SECONDS * (2 if cold else 1)):
                    cached = srv.cached
                    if op == "status" and cached is not None:
                        return self.reply(dict(cached, stale=True, autoTimezone=srv.auto_timezone))
                    raise TimeoutError
                try:
                    if op == "status" and time.monotonic() < srv.cache_until:
                        result = srv.cached
                    else:
                        srv.cache_until = 0
                        clock = Clock(None, lambda: socket.create_connection(srv.clock, clock.remaining()))
                        if op == "status":
                            clock.deadline = time.monotonic() + STATUS_SECONDS
                            clock.failures = srv.failures
                        else:
                            srv.cached = None
                            srv.failures.clear()
                        try:
                            clock.ask("c00")
                            result = action(clock)
                            if op == "status":
                                srv.cached = result
                                srv.cache_until = time.monotonic() + 2
                        finally:
                            if clock.sock is not None:
                                clock.sock.close()
                finally:
                    srv.lock.release()
            except Conflict:
                return self.error(409, "Alarm changed")
            except ClockError as exc:
                return self.error(502, str(exc))
            except OSError:
                return self.error(502, "Clock unreachable or timed out")
            except ValueError as exc:
                if str(exc) == "gradual":
                    return self.error(400, "gradual")
                return self.error(502, "Invalid clock reply")
        if op == "status":
            result = dict(result, autoTimezone=srv.auto_timezone)
        self.reply(result if type(result) in (dict, list) else {"ok": True})


class LimitedServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        import sys
        if not isinstance(sys.exception(), (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)

    def release(self, ip):
        with self.guard:
            self.clients[ip] -= 1
            if not self.clients[ip]:
                del self.clients[ip]
            self.slots.release()

    def process_request(self, request, client_address):
        ip = client_address[0]
        with self.guard:
            # Reserve the last four workers for clients with headers ready.
            if sum(self.clients.values()) >= 12:
                try:
                    ready = select.select([request], [], [], 0)[0]
                    if not ready or b"\r\n\r\n" not in request.recv(16384, socket.MSG_PEEK):
                        self.shutdown_request(request)
                        return
                except OSError:
                    request.close()
                    return
            if self.clients.get(ip, 0) >= 10 or not self.slots.acquire(blocking=False):
                self.shutdown_request(request)
                return
            self.clients[ip] = self.clients.get(ip, 0) + 1
        try:
            super().process_request(request, client_address)
        except Exception:
            self.release(ip)
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.release(client_address[0])


def server(address, clock, directory, allowed=""):
    password = os.getenv("APP_PASSWORD")
    if not password and os.getenv("APP_NO_PASSWORD") != "yes":
        raise SystemExit("Set APP_PASSWORD or explicitly set APP_NO_PASSWORD=yes")
    try:
        extras.zone()
    except (ValueError, KeyError):
        raise SystemExit("Invalid TZ. Use an IANA zone such as Europe/Zurich") from None
    http = LimitedServer(address, Handler)
    disabled = os.getenv("AUTO_TIMEZONE", "").strip().lower() == "off"
    http.auto_timezone = dict(result="off" if disabled else "pending", time=None)
    http.lock = threading.Lock()
    http.station_lock = threading.Lock()
    http.guard = threading.Lock()
    http.clients = {}
    http.failures = {}
    http.cached = None
    http.cache_until = 0
    http.slots = threading.BoundedSemaphore(16)
    user = os.getenv("APP_USER", "kello")
    http.auth = Sessions(Path(directory), user, password) if password else None
    http.clock = clock
    http.data = Path(directory) / "stations.json"
    http.allowed = {s.strip().lower() for s in allowed.split(",")}
    return http


if __name__ == "__main__":
    env = os.environ
    with server(("", int(env.get("PORT", 8080))),
           (env["KELLO_HOST"], int(env.get("KELLO_PORT", 4444))),
           env.get("DATA_DIR", "/data"), env.get("ALLOWED_HOSTS", "")) as http:
        signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=http.shutdown).start())
        logging.basicConfig(level=logging.INFO)
        stop = threading.Event()
        worker = start_timezone(http, stop)
        try:
            http.serve_forever()
        finally:
            stop.set()
            if worker:
                worker.join(timeout=3)
