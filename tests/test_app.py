import secrets
import http.client
import json

import socket
import time
import subprocess
import sys
import socketserver
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
import re
import base64
import os
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kello.extras import offsets
from kello.clock import prepare

from kello.clock import Clock, escape, split
from kello.server import server, send_timezone, start_timezone, timezone_delay, timezone_loop

ALARM = b"\n00212:2:7:0:22:32:0:0:0:0:SRF 3:http\\:\\/\\/stream.srg-ssr.ch\\/m\\/drs3\\/mp3_128\r"
ADD = b"\n00201\r\n\xffe211:1:16:2f:0:2c:0:0:0:0:TEST:http\\:\\/\\/example.org\\/a\r"
BASE = dict(enabled=True, hour=8, minute=45, days=0, volume=100)
STATION = dict(name="A:B", url="http://example.org/a", region="UK")


PW = secrets.token_urlsafe(12)  # throwaway, new each run

class Fake(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(4)
        while self.rfile.read(1) == b"\n":
            frame = bytearray()
            while (c := self.rfile.read(1)) != b"\r":
                if not c:
                    return
                frame.extend(c)
            assert frame[:1] == b"0"
            cmd = frame[1:4].decode()
            self.server.log.append(frame[1:].decode())
            data = dict(c00="Kello:p:h:SECRET:f:w:l:MAC", g23="0", g24="708",
                        g25="12c", g07="64", g40="32").get(cmd,"")
            reply = ("\n00"+cmd[1:]+data+"\r").encode()
            if cmd == "g21":
                reply = ALARM if frame[4:] == b"2" else b"\n00210:ad:6:a:0:1:9:b:7:12:A\\:B:local\\:\\/\\/\\/9\r"
            if cmd == "g20":
                reply = b"\n00205\r"
            if cmd == "g22":
                reply = b"\n0022waiting::6b357bd4:1:::\r"
            if cmd == "a20":
                reply = ADD
            if cmd == "c00":
                self.wfile.write(b"\n\xffe00bad\r\n0099wrong\r\n10")
                self.wfile.write(b"00wrong\r")
            if cmd in self.server.responses:
                reply = self.server.responses[cmd]
                if reply is None:
                    self.wfile.write(b"\n00")
                    return
            self.wfile.write(reply[:3])
            self.wfile.write(reply[3:])


def run(s):
    threading.Thread(target=s.serve_forever,args=(.01,),daemon=True).start()
    return s


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.fake = run(socketserver.TCPServer(("127.0.0.1",0), Fake))
        self.fake.log = []
        self.fake.responses = {}
        env = patch.dict(os.environ, APP_PASSWORD="", APP_NO_PASSWORD="yes", TZ="Europe/Zurich", STATION_LIBRARY="on")
        env.start()
        self.addCleanup(env.stop)
        self.http = run(server(("127.0.0.1",0),self.fake.server_address,self.tmp.name,"home.test"))

    def tearDown(self):
        for s in (self.http,self.fake):
            s.shutdown()
            s.server_close()
        self.tmp.cleanup()

    def request(self, op, body=None, code=200, **headers):
        c = http.client.HTTPConnection(*self.http.server_address, timeout=6)
        headers.setdefault("X-Kello","1")
        headers.setdefault("Content-Type","application/json")
        c.request("GET" if body is None else "POST","/api/"+op,json.dumps(body) if body is not None else None,headers)
        r = c.getresponse()
        data = json.load(r)
        c.close()
        self.assertEqual(r.status,code,data)
        self.assertEqual(r.getheader("X-Frame-Options"),"DENY")
        self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))
        return data

    def test_status(self):
        s = self.request("status")
        self.assertNotIn("SECRET",str(s))
        self.assertNotIn("MAC",str(s))
        self.assertEqual(s["nextEpoch"],0x6b357bd4)
        self.assertEqual([a["id"] for a in s["alarms"]],[0,2])
        self.assertEqual(s["alarms"][1]["uri"],"http://stream.srg-ssr.ch/m/drs3/mp3_128")
        self.assertEqual(s["snooze"],300)

    def test_packets(self):
        sock = Mock()
        sock.recv.side_effect = [ADD[:3],ADD[3:]+b"\n0099x\r\n002",b"1a\xff\r"]
        clock = Clock(sock)
        self.assertEqual(clock.ask("a20"),"1")
        self.assertEqual(clock.ask("g21","1"),"a�")

    def test_escape(self):
        value = "ä:a\\/b:"
        self.assertEqual(split(escape(value)+":x"),[value,"x"])

    def test_alarm_changes(self):
        self.assertEqual(self.request("add",dict(BASE,name="A:B",uri="local:///1",days=65)),{"id":1})
        self.assertEqual(self.fake.log[-1],r"a203:8:2d:41:64:0:0:0:0:A\:B:local\:\/\/\/1")
        a,b = self.request("status")["alarms"]
        self.request("edit",dict(BASE,id=0,fingerprint=a["fingerprint"],target=None))
        self.assertEqual(self.fake.log[-1],r"p210:a5:8:2d:0:64:0:0:0:0:A\:B:local\:\/\/\/9")
        self.request("toggle",dict(id=0,enabled=False,fingerprint=a["fingerprint"]))
        self.assertEqual(self.fake.log[-1],r"p210:ac:6:a:0:1:9:b:7:12:A\:B:local\:\/\/\/9")
        self.request("delete",dict(id=2,fingerprint=b["fingerprint"]))
        self.assertEqual(self.fake.log[-1],"d202")

    def test_forbidden(self):
        sock = Mock()
        for cmd in ("p04","p05","c04","d05","g99","p20","p41\r"):
            with self.assertRaises(ValueError):
                Clock(sock).ask(cmd)
        with self.assertRaises(ValueError):
            Clock(sock).ask("p41","x\r")
        sock.sendall.assert_not_called()

    def test_invalid(self):
        for k,v in dict(name="ü"*21,uri="http://x/"+201*"a",hour=24,minute=-1,
                        days=128,volume=True,enabled=1).items():
            self.request("add",{**BASE,"name":"a","uri":"local:///1",k:v},400)
        for c in ("\r","\n","\0","\x7f","\x85"):
            self.request("station-add",dict(STATION,name="a"+c),400)
        self.assertEqual(self.request("play",dict(url="https://example.org"),400)["error"],
                         "the clock is only proven with plain http")
        self.request("settings",dict(key="brightness",value=0),400)
        self.assertFalse(self.fake.log)

    def test_headers(self):
        for host in ("evil.test","localhost@evil.test","127.0.0.1.evil"):
            self.request("stations",code=403,Host=host)
        self.request("stop",{},403,Host="localhost",Origin="http://localhost:99")
        self.request("stop",{},415,**{"Content-Type":"text/plain"})
        self.assertFalse(self.fake.log)
        self.request("stations",Host="[::1]:8080")
        self.request("stop",{},Host="home.test",Origin="http://home.test")

    def test_down(self):
        self.fake.shutdown()
        self.fake.server_close()
        self.assertIn("error",self.request("status",code=502))

    def test_stations(self):
        defaults = self.request("stations")
        self.request("station-add",STATION)
        self.assertEqual(json.loads(self.http.data.read_text()),[STATION])
        self.assertTrue(self.request("stations")[-1]["custom"])
        for url in (defaults[0]["url"],STATION["url"]):
            self.request("station-delete",dict(url=url))
        self.assertEqual(self.request("stations"),defaults)

    def test_controls(self):
        for op, d, cmd in [("mute",{"muted":True},"p231"),("mute",{"muted":False},"d231"),
                           ("snooze",{},"p22snooze"),("stop",{},"p22stop"),
                           ("play",{"url":"http://x/a"},r"p41uri:http\:\/\/x\/a"),
                           ("stop-radio",{},"d41"),("settings",dict(key="volume",value=63),"p403f")]:
            self.request(op,d)
            self.assertEqual(self.fake.log[-2:],["c00",cmd])

    def test_optional(self):
        for cmd in ("g24", "g27", "g28", "g29"):
            self.fake.responses[cmd] = ("\n01" + cmd[1:] + "\r").encode()
        self.fake.responses.update(g07=None, g01=b"\n0401\r", g06=b"\n00061\r")
        data = self.request("status")
        self.assertEqual(len(data["alarms"]), 2)
        for key in ("autoOff", "alarmFlags", "limit", "bedtime", "brightness", "locale"):
            self.assertIsNone(data[key])
        self.assertEqual(data["screen"], 1)
        self.assertEqual(data["snooze"], 300)
        self.assertGreater(self.fake.log.count("c00"), 1)

    def test_extended_status(self):
        values = dict(g01="1", g06="0", g26="0:708:1:64:64::", g27="b",
                      g28="8:a:41:2", g29="1:16:1e", g50="e10,2,,ff::,,a,::::")
        for cmd, raw in values.items():
            self.fake.responses[cmd] = ("\n00"+cmd[1:]+raw+"\r").encode()
        s = self.request("status")
        self.assertTrue(set(values).issubset(self.fake.log))
        self.assertEqual(s["sleep"]["duration"], 1800)
        self.assertEqual(s["alarmFlags"], 11)
        self.assertEqual(s["limit"]["days"], 65)
        self.assertEqual(s["bedtime"]["minute"], 30)
        self.assertEqual(len(s["stats"]), 7)
        self.assertEqual(s["stats"][0], dict(alarm=3600, snoozes=2, wake=None, off=255))
        self.assertEqual(s["stats"][2]["wake"], 10)
        self.assertRegex(s["nextAlarm"], r"T.*\+0[12]:00")

    def test_extended_writes(self):
        for op, suffix in [("display24","011"), ("alwaysOn","061"), ("sound","271"),
                           ("doubleTap","272"), ("remoteOnly","274")]:
            for enabled in (True, False):
                self.request(op, dict(enabled=enabled))
                self.assertEqual(self.fake.log[-1], ("p" if enabled else "d")+suffix)
        self.fake.responses.update(g28=b"\n00288:0:0:1\r", g29=b"\n0129\r")
        sleep = dict(duration=1800, flags=1, brightness=100, volume=100, name="", uri="")
        for op, data, frame in [
            ("sleep", sleep, "p26708:1:64:64::"),
            ("limit", dict(target=10, days=65), "p288:a:41"),
            ("bedtime", dict(hour=22, minute=30, star=True), "p291:16:1e"),
            ("disable-auto-off", {}, "d24"), ("stop-sleep", {}, "d26"),
            ("remove-limit", {}, "d28"), ("remove-bedtime", {}, "d29")
        ]:
            self.request(op, data)
            self.assertEqual(self.fake.log[-1], frame)

    def test_gradual(self):
        with patch("kello.clock.time.time", return_value=256):
            self.request("add", dict(BASE, days=1, important=True, name="Bees", uri="local:///1",
                                     target=dict(hour=6, minute=30, days=14)))
        self.assertTrue(self.fake.log[-1].startswith("a20f:8:2d:1:64:6:1e:e:100:"))
        self.request("edit", dict(BASE, id=0, fingerprint=self.request("status")["alarms"][0]["fingerprint"], important=False, target=None))
        self.assertTrue(self.fake.log[-1].startswith("p210:a1:8:2d:0:64:0:0:0:0:"))

    def test_auto_timezone(self):
        spring, autumn, following = 1711846800, 1729990800, 1743296400
        for now, expected in [
            (spring-1, f"e10:{spring:x}:1c20"),
            (spring, f"1c20:{autumn:x}:e10"),
            (autumn-1, f"1c20:{autumn:x}:e10"),
            (autumn, f"e10:{following:x}:1c20"),
        ]:
            self.fake.log.clear()
            with patch("kello.server.time.time", return_value=now):
                send_timezone(self.http)
            self.assertEqual(self.fake.log, ["c00", "p11"+expected])
        with patch.dict(os.environ, TZ="Etc/GMT+5"):
            send_timezone(self.http)
        self.assertEqual(self.fake.log[-2:], ["c00", "p11-4650"])

    def test_timezone_delay(self):
        self.assertEqual(timezone_delay("e10:100:1c20", 250), 66)
        self.assertEqual(timezone_delay("e10:10000:1c20", 250), 21600)
        self.assertEqual(timezone_delay("-4650", 250), 21600)

    def test_timezone_off(self):
        with patch.dict(os.environ, AUTO_TIMEZONE="off"):
            with server(("127.0.0.1",0), self.fake.server_address, self.tmp.name) as srv:
                self.assertIsNone(start_timezone(srv, threading.Event()))
                self.assertEqual(srv.auto_timezone["result"], "off")
        self.assertFalse(self.fake.log)

    def test_timezone_retry(self):
        self.request("status")
        self.fake.responses["p11"] = None
        waits = []
        def wait(delay):
            waits.append(delay)
            if len(waits) == 2:
                self.assertEqual(self.request("status")["autoTimezone"]["result"], "failed")
                self.fake.responses.clear()
            return len(waits) == 3

        with patch.dict(os.environ, TZ="UTC"), self.assertLogs(level="WARNING"):
            timezone_loop(self.http, Mock(wait=wait))
        self.assertEqual(waits, [5, 300, 21600])
        result = self.request("status")["autoTimezone"]
        self.assertEqual(result["result"], "sent")
        self.assertIsInstance(result["time"], int)
        self.assertEqual(self.fake.log.count("p110"), 2)

    def test_sync(self):
        # 2024-01-01 UTC to Zurich's March and October transitions.
        now, spring, autumn = 1704067200, 1711846800, 1729990800
        with patch("kello.extras.time.time_ns", return_value=now*10**9+255):
            self.request("sync", {})
        self.assertEqual(self.fake.log[-2:], [f"p10{now:x}:ff", f"p11e10:{spring:x}:1c20"])
        self.assertEqual(offsets(spring, ZoneInfo("Europe/Zurich")), f"1c20:{autumn:x}:e10")
        self.assertEqual(offsets(now, ZoneInfo("Etc/GMT+5")), "-4650")

    def secure(self, password=PW, user="kello"):
        self.http.shutdown()
        self.http.server_close()
        with patch.dict(os.environ, APP_USER=user, APP_PASSWORD=password):
            self.http = run(server(("127.0.0.1",0), self.fake.server_address, self.tmp.name))

    def call(self, path, code, data=None, **headers):
        conn = http.client.HTTPConnection(*self.http.server_address, timeout=3)
        try:
            headers["Content-Type"] = "application/json"
            conn.request("GET" if data is None else "POST", path,
                         None if data is None else json.dumps(data), headers)
            response = conn.getresponse()
            self.assertEqual(response.status, code)
            self.assertIsNone(response.getheader("WWW-Authenticate"))
            return response.getheader("Set-Cookie"), response.read()
        finally:
            conn.close()

    def login(self):
        cookie, _ = self.call("/api/login",200,dict(username="kello",password=PW))
        for attr in ("HttpOnly","SameSite=Strict","Path=/","Max-Age=15552000"):
            self.assertIn(attr,cookie)
        return cookie.split(";")[0]

    def test_login_logout(self):
        self.secure()
        self.assertIn(b'autocomplete="current-password"',self.call("/",200)[1])
        for header in ({"Origin":"http://other.invalid"},{"Host":"other.invalid"}):
            self.call("/api/login",403,dict(username="kello",password=PW),**header)
        cookie = self.login()
        self.assertNotIn(cookie.split("=")[1],self.http.auth.path.read_text())
        self.assertIn(b'id="logout"',self.call("/",200,Cookie=cookie)[1])
        self.call("/api/status",403,Cookie=cookie)
        self.request("status",Cookie=cookie)
        self.assertIn("Max-Age=0",self.call("/api/logout",200,{},Cookie=cookie)[0])
        self.request("status",code=401,Cookie=cookie)

    def test_session_restart(self):
        self.secure()
        cookie = self.login()
        self.secure()
        self.request("stations",Cookie=cookie)
        for change in (dict(password=PW+"2"), dict(user="changed")):
            cookie = self.login()
            self.secure(**change)
            self.request("stations",code=401,Cookie=cookie)
            self.secure()
            self.request("stations",code=401,Cookie=cookie)

    def test_foreign_cookies(self):
        self.secure()
        cookie = self.login()
        self.request("stations", Cookie='prefs={"theme":"dark"}; kello=bad; '+cookie+'; flag; kello=no')

    def test_basic_encodings(self):
        self.secure("café")
        for encoding in ("utf8", "latin1"):
            token = base64.b64encode("kello:café".encode(encoding)).decode()
            self.request("stations", Authorization="Basic "+token)

    def test_unreadable_sessions(self):
        (Path(self.tmp.name)/"sessions.json").mkdir()
        with self.assertLogs(level="WARNING") as logs:
            self.secure()
            self.request("stations", Cookie=self.login())
        self.assertEqual(len(logs.output), 1)


    def test_throttle(self):
        self.secure()
        cookie = self.login()
        for _ in range(5):
            self.call("/api/login",401,dict(username="kello",password=PW+"x"))
        self.call("/api/login",429,dict(username="kello",password=PW))
        self.request("stations",Cookie=cookie)
        auth = self.http.auth
        self.assertEqual(auth.check("127.0.0.2",auth.credentials),200)

    def test_api_header(self):
        self.call("/api/stations",403)
        self.call("/api/status",403,**{"X-Kello":"0"})
        self.call("/api/status",200,**{"X-Kello":"1"})

    def test_incomplete_request(self):
        with patch.object(self.http, "handle_error") as errors:
            with socket.create_connection(self.http.server_address, timeout=2) as conn:
                conn.sendall(b"GET /")
                conn.shutdown(socket.SHUT_WR)
                self.assertEqual(conn.recv(1), b"")
            errors.assert_not_called()

    def test_session_expiry_and_cap(self):
        self.secure()
        first = self.login()
        for _ in range(64):
            self.http.auth.update(None, True)
        self.assertEqual(len(self.http.auth.tokens), 64)
        self.request("stations",code=401,Cookie=first)
        last = self.login()
        with patch("kello.sessions.time.time",return_value=time.time()+181*86400):
            self.assertIsNone(self.http.auth.lookup(last))

    def test_stale(self):
        status = self.request("status")
        with self.http.lock, patch("kello.server.STATUS_SECONDS", .02):
            self.assertEqual(self.request("status"),dict(status,stale=True))
        self.assertEqual(self.request("status"),status)

    def test_damaged_stations(self):
        for raw in ("{","null",'{"a":1}',"[{}]"):
            self.http.data.write_text(raw)
            for op in ("station-add","station-delete"):
                self.assertEqual(self.request(op,STATION,500)["error"],"Stations file damaged")
            self.assertEqual(self.http.data.read_text(),raw)

    def test_password(self):
        with patch.dict(os.environ, APP_USER="guest", APP_PASSWORD=PW):
            secured = run(server(("127.0.0.1",0), self.fake.server_address, self.tmp.name))
        try:
            auth = "Basic " + base64.b64encode(("guest:"+PW).encode()).decode()
            for path, token, expected in [("/health","",200), ("/","",200), ("/api/status",auth,200),
                                          ("/api/status","Basic bad",401), ("/app.js",auth,200)]:
                conn = http.client.HTTPConnection(*secured.server_address, timeout=3)
                conn.request("GET", path, headers={"Authorization":token})
                response = conn.getresponse()
                self.assertEqual(response.status, expected)
                self.assertEqual(response.getheader("Referrer-Policy"), "no-referrer")
                self.assertIn("frame-ancestors 'none'", response.getheader("Content-Security-Policy"))
                response.read()
                conn.close()
        finally:
            secured.shutdown()
            secured.server_close()

    @patch("kello.library.fetch")
    def test_library(self, fetch):
        rows = [None, {}, STATION, dict(name="B",url="https://test.invalid/live"),
                dict(name="bad\n",url="http://x"), dict(name="x",url="file:///a"),
                dict(name="x",url="http://a@b"), dict(name="x",url=[])]
        fetch.return_value = json.dumps(rows).encode()
        data = self.request("search", dict(name="FM",countrycode="ch"))
        fetch.assert_called_once_with(dict(name="FM",countrycode="CH",codec="MP3",
                                           hidebroken="true",order="clickcount",reverse="true",limit=30))
        self.assertEqual(len(data), 2)
        self.assertEqual(data[1], dict(name="B",url="http://test.invalid/live",region="Other",converted=True))
        fetch.return_value = b" " * 1000001
        self.request("search",dict(name="x"),502)
        with patch.dict(os.environ, STATION_LIBRARY="off"):
            self.request("search",dict(name="x"),403)
        self.assertEqual(fetch.call_count, 2)
        self.assertFalse(self.fake.log)

    def test_limits_and_failure(self):
        self.http.data.write_text(json.dumps([STATION]*200))
        self.request("station-add",dict(STATION,url="http://other"),400)
        with patch("kello.server.stations",side_effect=RuntimeError("private")):
            self.assertEqual(self.request("stations",code=500), {"error":"Server error"})

    def test_integration_payloads(self):
        root = Path(__file__).resolve().parents[1]
        ha = (root/"integrations/homeassistant.yaml").read_text()
        js = (root/"integrations/iobroker.js").read_text()
        docs = (root/"README.md").read_text()
        payloads = []
        for line in ha.splitlines():
            if line.strip().startswith(("resource:", "url:")):
                op = line.split("/api/")[1]
            if line.strip().startswith(("body_on:", "body_off:", "payload:")):
                raw = line.split("'")[1].replace("{{ url | to_json }}", '"http://test.invalid"')
                raw = raw.replace("{{ id | int }}", "0").replace("{{ fingerprint }}", "a"*64)
                raw = re.sub(r"{{ (enabled|muted) \| to_json }}", "true", raw)
                payloads.append((op, json.loads(raw)))
                if op in ("toggle","mute"):
                    payloads.append((op, json.loads(raw.replace("true","false"))))
        examples = dict(fingerprint="a"*64,id=7, enabled=True, muted=False, value=50, url="http://test.invalid")
        for op, body in re.findall(r'request\("([\w-]+)",\{([^}]*)\}\)', js):
            data = {}
            for field in body.split(",") if body else []:
                key, _, literal = field.partition(":")
                data[key] = json.loads(literal) if literal else examples[key]
            payloads.append((op,data))
        for raw, op in re.findall(r"""--json '([^']+)' "\$base/([\w-]+)" """.strip(), docs):
            payloads.append((op,json.loads(raw)))
        self.assertGreaterEqual(len(payloads), 21)
        for op, data in payloads:
            self.assertTrue(callable(prepare(op,data)))

    def test_timeout_reconnects(self):
        first, second = Mock(), Mock()
        first.recv.side_effect = [b"\n0024dead", TimeoutError()]
        second.recv.side_effect = [b"\n0000hello\r", b"\n002512c\r"]
        clock = Clock(first, lambda: second)
        self.assertIsNone(clock.optional(lambda: clock.reading("24")))
        first.close.assert_called_once()
        self.assertEqual(clock.reading("25"), 300)
        self.assertEqual([call.args[0] for call in second.sendall.call_args_list],
                         [b"\n0c00\r", b"\n0g25\r"])

    def test_restricted_resources(self):
        for resource in ("02","04","05","08","09","50"):
            for verb in "gpd":
                if verb+resource == "g50":
                    continue
                with self.assertRaises(ValueError):
                    Clock(Mock()).ask(verb+resource)

    def test_stale_alarm(self):
        a = self.request("status")["alarms"][1]
        for op, data in [("edit", BASE), ("toggle", {"enabled":True}), ("delete", {})]:
            self.request(op, dict(data,id=2),400)
            for reply in [ALARM.replace(b"SRF",b"ABC"), b"\n0121\r"]:
                self.fake.responses["g21"] = reply
                self.request(op, dict(data,id=2,fingerprint=a["fingerprint"]),409)
                self.assertEqual(self.fake.log[-1],"g212")

    def test_once_gradual(self):
        self.request("add",dict(BASE,name="A",uri="local:///1",target=dict(hour=6,minute=0,days=5)),400)
        a = self.request("status")["alarms"][0]
        self.request("edit",dict(BASE,id=0,fingerprint=a["fingerprint"]),400)
        self.assertEqual(self.fake.log[-1],"g210")

    def test_unreadable(self):
        self.fake.responses.update(g21=b"\n0421\r",g23=None)
        s = self.request("status")
        self.assertEqual(s["alarms"][0],dict(id=0,unreadable=True))
        self.assertIsNone(s["muted"])

    def test_cache_and_backoff(self):
        self.fake.responses["g07"] = None
        self.request("status")
        self.request("status")
        self.assertEqual(self.fake.log.count("g20"),1)
        for _ in range(2):
            self.http.cache_until = 0
            self.request("status")
        self.assertEqual(self.fake.log.count("g07"),2)
        self.request("stop",{})
        self.assertIsNone(self.http.cached)
        self.request("status")
        self.assertEqual(self.fake.log.count("g07"),3)

    def test_sigterm(self):
        # Run the module entry point with binding restricted to loopback.
        code = """
import http.server, runpy
bind = http.server.ThreadingHTTPServer.server_bind
listen = http.server.ThreadingHTTPServer.server_activate
def local(self):
    self.server_address = ("127.0.0.1", 0)
    bind(self)
def ready(self):
    listen(self)
    print(self.server_address[1], flush=True)
http.server.ThreadingHTTPServer.server_bind = local
http.server.ThreadingHTTPServer.server_activate = ready
runpy.run_module("kello.server", run_name="__main__")
"""
        env = dict(os.environ, KELLO_HOST="127.0.0.1", KELLO_PORT=str(self.fake.server_address[1]),
                   DATA_DIR=self.tmp.name, PORT="0")
        with subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, env=env, cwd=ROOT) as proc:
            try:
                port = int(proc.stdout.readline())
                conn = http.client.HTTPConnection("127.0.0.1",port,timeout=2)
                conn.request("GET","/health")
                self.assertEqual(conn.getresponse().status,200)
                conn.close()
                proc.terminate()
                self.assertEqual(proc.wait(timeout=2),0)
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_favicon(self):
        conn = http.client.HTTPConnection(*self.http.server_address,timeout=2)
        conn.request("GET","/favicon.svg")
        response = conn.getresponse()
        self.assertEqual(response.status,200)
        self.assertIn(b"<svg",response.read())
        conn.close()

    @patch("kello.server.STATUS_SECONDS", .1)
    def test_cold_status_waits_for_lock(self):
        self.http.lock.acquire()
        threading.Timer(.13, self.http.lock.release).start()
        self.request("status")

    @patch("kello.server.STATUS_SECONDS", .1)
    def test_status_lock_deadline(self):
        with self.http.lock:
            self.request("status",code=502)
        self.assertFalse(self.fake.log)

    def test_build_exclusions(self):
        root = Path(__file__).resolve().parents[1]
        ignore = (root/".dockerignore").read_text().splitlines()
        for pattern in ("tests/", "**/__pycache__", ".env*"):
            self.assertIn(pattern, ignore)

    def test_budget(self):
        clock = Clock(Mock())
        clock.deadline = time.monotonic() - 1
        with self.assertRaises(TimeoutError):
            clock.ask("g20")
        clock.sock.sendall.assert_not_called()

    def test_format_char(self):
        self.fake.responses["g21"] = ALARM.replace(b"SRF","A\u200dB".encode())
        a = self.request("status")["alarms"][1]
        self.request("toggle",dict(id=2,enabled=True,fingerprint=a["fingerprint"]))
        self.assertIn("A\u200dB", self.fake.log[-1])

    @patch("kello.server.REQUEST_SECONDS", .4)
    def test_client_limits(self):
        clients = []
        for _ in range(11):
            c = socket.create_connection(self.http.server_address,timeout=2)
            self.addCleanup(c.close)
            clients.append(c)
        self.assertEqual(clients[-1].recv(1),b"")
        for _ in range(3):
            try:
                clients[0].sendall(b"G")
            except ConnectionError:
                break  # already cut off, which the recv below confirms
            time.sleep(.1)
        time.sleep(.2)
        self.assertEqual(clients[0].recv(1),b"")
        self.request("stations")

    def test_password_required(self):
        with patch.dict(os.environ, APP_NO_PASSWORD="no"):
            with self.assertRaisesRegex(SystemExit,"APP_PASSWORD"):
                server(("127.0.0.1",0),self.fake.server_address,self.tmp.name)

    def test_cross_site(self):
        self.request("status",code=403,**{"Sec-Fetch-Site":"cross-site"})
        self.assertFalse(self.fake.log)

    @patch("kello.library.fetch")
    def test_directory_filter(self,fetch):
        hosts = ["127.0.0.1","[::1]","192.168.0.1","10.0.0.1","127.1","localhost","x/a.m3u?q"]
        fetch.return_value = json.dumps([dict(STATION,url="http://"+h) for h in hosts]).encode()
        self.assertEqual(self.request("search",dict(name="x")),[])

    def test_config(self):
        with patch.dict(os.environ,TZ="Bad/Zone"):
            with self.assertRaisesRegex(SystemExit,"TZ"):
                server(("127.0.0.1",0),self.fake.server_address,self.tmp.name)
        self.http.data.write_text("{")
        self.assertTrue(self.request("stations"))
        self.request("settings",dict(key="autoOff",value=59),400)
        self.request("settings",dict(key="autoOff",value=60))

    def test_thread_cap(self):
        for _ in range(16):
            self.assertTrue(self.http.slots.acquire(blocking=False))
        self.assertFalse(self.http.slots.acquire(blocking=False))
        for _ in range(16):
            self.http.slots.release()
