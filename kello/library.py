import http.client
import ipaddress
import socket
import json
import os
import re
from urllib.parse import urlencode, urlsplit

from .clock import check, clean, fields, name, url

LIMIT = 1_000_000


def fetch(params):
    connection = http.client.HTTPSConnection("de1.api.radio-browser.info", timeout=5)
    try:
        path = "/json/stations/search?" + urlencode(params)
        connection.request("GET", path, headers={"User-Agent": "kello-web"})
        response = connection.getresponse()
        if response.status != 200:
            raise OSError
        return response.read(LIMIT + 1)
    finally:
        connection.close()


def search(data):
    fields(data, "name", *(["countrycode"] if "countrycode" in data else []))
    term = clean(data["name"]).strip()
    check(0 < len(term) <= 100)
    params = dict(name=term, codec="MP3", hidebroken="true", order="clickcount",
                  reverse="true", limit=30)
    if "countrycode" in data:
        check(re.fullmatch("[a-zA-Z]{2}", clean(data["countrycode"])))
        params["countrycode"] = data["countrycode"].upper()
    if os.getenv("STATION_LIBRARY", "").lower() == "off":
        raise PermissionError
    try:
        body = fetch(params)
        check(len(body) <= LIMIT)
        rows = json.loads(body.decode())
        check(type(rows) is list)
    except (ValueError, RecursionError, http.client.HTTPException) as exc:
        raise OSError from exc
    results = []
    for row in rows[:30]:
        if not isinstance(row, dict):
            continue
        try:
            stream = clean(row.get("url"))
            converted = stream.startswith("https://")
            if converted:
                stream = "http://" + stream[8:]
            host = urlsplit(url(stream)).hostname.rstrip(".").encode("idna").decode()
            try:
                address = ipaddress.ip_address(host)
            except ValueError:
                try:
                    address = ipaddress.ip_address(socket.inet_aton(host))
                except OSError:
                    address = None
            if host == "localhost" or (address and not address.is_global):
                continue
            results.append(dict(name=name(row.get("name")), url=stream,
                                region="Other", converted=converted))
        except ValueError:
            continue
    return results
