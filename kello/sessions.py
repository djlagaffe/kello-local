import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import tempfile
import threading
import time

LIFETIME = 180 * 86400


class Sessions:
    def __init__(self, directory, user, password):
        self.path = directory / "sessions.json"
        self.lock = threading.Lock()
        self.attempts = {}
        pair = f"{user}:{password}"
        self.credentials = base64.b64encode(pair.encode())
        self.basic = [self.credentials]
        if not pair.isascii() and all(ord(c) <= 255 for c in pair):
            self.basic.append(base64.b64encode(pair.encode("latin1")))
        self.tokens = {}
        self.salt = secrets.token_hex(16)
        data = {}
        try:
            data = json.loads(self.path.read_text())
            if isinstance(data.get("salt"), str):
                self.salt = data["salt"]
        except (FileNotFoundError, ValueError, AttributeError, RecursionError):
            data = {}
        except OSError:
            self.memory_only()
        self.binding = hashlib.pbkdf2_hmac("sha256", self.credentials, self.salt.encode(), 600000).hex()
        if data.get("binding") == self.binding and isinstance(data.get("tokens"), dict):
            self.tokens = {k: v for k, v in data["tokens"].items()
                           if type(v) is int and time.time() < v <= time.time() + LIFETIME}
        elif data:
            self.save()

    def memory_only(self):
        logging.warning("Session storage unavailable, using in-memory sessions")
        self.path = None

    def save(self):
        if self.path is None:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", dir=self.path.parent, delete=False) as f:
                json.dump(dict(salt=self.salt, binding=self.binding, tokens=self.tokens), f)
            os.replace(f.name, self.path)
        except OSError:
            self.memory_only()

    def check(self, ip, presented, basic=False):
        with self.lock:
            now = time.monotonic()
            count, until = self.attempts.get(ip, (0, 0))
            if now >= until:
                count, until = 0, now + 30
            if count >= 5:
                return 429
            digest = hashlib.sha256(presented).digest()
            candidates = self.basic if basic else [self.credentials]
            if not any(hmac.compare_digest(digest, hashlib.sha256(c).digest()) for c in candidates):
                if len(self.attempts) >= 1024 and ip not in self.attempts:
                    self.attempts.pop(next(iter(self.attempts)))
                self.attempts[ip] = count + 1, until
                return 401
            self.attempts.pop(ip, None)
            return 200

    def digest(self, token):
        return hmac.digest(self.credentials, token.encode(), "sha256").hex()

    def lookup(self, header):
        for part in header.split(";"):
            name, sep, value = part.strip().partition("=")
            if name != "kello" or not sep:
                continue
            key = self.digest(value)
            with self.lock:
                if self.tokens.get(key, 0) > time.time():
                    return key

    def update(self, old, login):
        token = secrets.token_urlsafe(32) if login else ""
        with self.lock:
            tokens = {k: v for k, v in self.tokens.items() if k != old and v > time.time()}
            if login:
                tokens[self.digest(token)] = int(time.time()) + LIFETIME
            while len(tokens) > 64:
                del tokens[next(iter(tokens))]
            self.tokens = tokens
            self.save()
        return f"kello={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={LIFETIME if login else 0}"
