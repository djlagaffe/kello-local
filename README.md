# Kello Web

Control your Kello from a phone on your home Wi-Fi. Set up to eight alarms,
choose a radio stream or Bees, mute alarms for holidays, play radio, adjust
brightness and volume, or snooze a ringing alarm. Switch between English
and German at the top of the page. Leave every weekday clear to ring once.

This project is unofficial, not affiliated with Kello.
Tested on one clock, firmware 20180613: adding, editing and deleting alarms, radio wake-up,
snooze and the time zone update work. Holiday mute and the settings are untested on real hardware.

**Trusted home LAN only.** The clock has no password: any device on your network can
control it directly on TCP 4444. APP_PASSWORD protects only this web app. Use a long one;
no minimum length is enforced. It is required by default for web sign-in and
preemptive HTTP Basic API authentication (APP_USER defaults to `kello`). Without it,
anyone with access can change alarms. Plain HTTP on your LAN exposes
credentials and session cookies to eavesdroppers. Don't reuse an important password. Never expose either
device to the internet, forward their ports, or put the clock on untrusted
Wi-Fi. Use a private network.

The compose file publishes the port on every network interface of the Docker host, and
Docker-published ports usually bypass host firewalls such as ufw. To limit this, bind to
the host's LAN address in compose.yaml, for example `"192.168.1.10:8080:8080"`.
Slow requests from two LAN IPs can exhaust all 16 request slots and block
other clients despite the per-IP limit.

Sign in with `kello` (or APP_USER) and APP_PASSWORD. Use **Sign out** on shared
devices. Sessions last 180 days across restarts. DATA_DIR/sessions.json holds
up to 64 password-bound token hashes and expiry times. Changing APP_PASSWORD or APP_USER
invalidates existing cookies. If storage fails, new sessions last only until restart. Five failed attempts from one IP block new
sign-ins and Basic requests from that IP until the 30-second window ends.
Existing sessions still work. Clients behind a proxy may share an IP.

## Start with Docker Compose

1. Open your router's list of connected devices. Find Kello and note its IP
   address. Reserve that address for the clock in the router's DHCP settings
   so it stays fixed.
2. Copy this folder to a machine on the same network that can run a Docker
   container. Export variables in your shell or create a private `.env` file with one NAME=value per line. Set KELLO_HOST to the
   clock's address, APP_PASSWORD to a unique password and TZ to your local
   IANA time zone (default Europe/Zurich). Keep .env private.
3. In this folder run `docker compose up -d --build`.
4. On your phone open `http://SERVER-IP:8080/`. Use the Docker host's LAN
   address here. If the clock is unreachable, check its reservation and
   whether the Docker host can reach TCP port 4444.

Use a direct plain HTTP audio stream. HTTPS is unverified and rejected.
Names can use 40 UTF-8 bytes and URLs 200 bytes. Added stations live in
the Docker data volume. Save up to 200 of your own stations.
Only these can be deleted. Regions are Switzerland, UK, Recife (Brazil)
and Other. Removing a station leaves existing alarms alone.

## More

Open **More** to search for MP3 stations. Only submitting a search sends
the search term and optional country code to radio-browser.info over HTTPS.
Set STATION_LIBRARY=off to disable searches. HTTPS stream addresses are
converted to HTTP. Check the address before pressing **Play** to test on
Kello. The server never fetches streams. **Add station** saves under Other.

These functions are **untested on real hardware**.

- In an alarm's **More** section mark it important or choose gradual waking.
  Select at least one weekday. Enter the current wake time in the usual time field, then the earlier
  target time and number of days. Changing the target starts a new schedule.
- Toggle 24-hour display, always-on screen, sound, double tap and remote-only
  snooze. Disable auto-off or enter a new duration in seconds to enable it.
- Start or stop a sleep program with breathing light or sound, set a weekly
  snooze limit for selected days, set a bedtime alert with optional star,
  and review seven days of wake statistics.
- Automatic summer/winter time is on by default. Set `TZ` to your IANA
  zone (default `Europe/Zurich`) or `AUTO_TIMEZONE=off` to disable updates.
  The server sends the offset and any next change (`p11`) five seconds after
  startup, every six hours and one minute after a change. The clock keeps
  getting time from NTP. A missing reply counts as failure and triggers a
  retry after five minutes, even if the clock applied the update.
  A real clock (firmware
  20180613) accepted the update; an actual summer/winter switch has not been
  observed yet.
- **Set clock time** manually writes both server time and zone settings,
  even when automatic updates are off. Check the server time first.

The screen refreshes every ten seconds. Missing optional readings are null.
A timeout on a required operation returns HTTP 502.
Check the next refresh before retrying a change because the clock may
have received it. The health check tests the web server only.

## Home Assistant

Merge `integrations/homeassistant.yaml` into configuration.yaml, replacing
SERVER-IP throughout. Define kello_user and kello_password in secrets.yaml.
For an unprotected server remove the authentication, username and password
lines. Copy the alarm switch for each occupied slot using its status ID.
Check configuration and restart. The sensors show state, next alarm and
ringing. Call script.kello_play with a plain HTTP stream in `url`.
Use script.kello_stop, script.kello_snooze or script.kello_stop_radio without
arguments. These scripts refresh sensor.kello_state and raise HTTP errors.

## ioBroker

Paste `integrations/iobroker.js` into a JavaScript adapter script. Set HOST,
PORT, USER and PASSWORD at the top, then start it. Protect access to script
source. No extra packages are required. Under `0_userdata.0.kello`, read
state, ringing and nextAlarm (empty if absent). Write muted, volume or
alarms.N.enabled for an existing slot 0–7. Write a stream URL to commands.play
or true to commands.stopRadio, commands.snooze or commands.stop. Send writes
with ack=false. Commands reset after use. Status refreshes every 30 seconds.

## HTTP API

Replace SERVER-IP below. For Basic authentication add `-u kello` to curl
and enter your password when prompted. GET /health is public.
GET /api/* requires `X-Kello: 1` or Authorization, even with cookies.
On lock timeout status may return the last snapshot with `stale: true`.
GET status returns JSON including state, muted, alarms and nextEpoch
(Unix seconds or null). API numbers are decimal. POST requests need JSON,
including an empty object for button actions.

```sh
base=http://SERVER-IP:8080/api
curl -H 'X-Kello: 1' "$base/status"
curl --json '{"muted":true}' "$base/mute"
curl --json '{"muted":false}' "$base/mute"
curl --json '{"url":"http://stream.srg-ssr.ch/m/drs3/mp3_128"}' "$base/play"
curl --json '{}' "$base/stop-radio"
curl --json '{}' "$base/snooze"
curl --json '{}' "$base/stop"
```

Use `stop` for a ringing alarm and `stop-radio` for music.

All paths below use /api/. POST with Content-Type application/json.
Success returns `{"ok":true}` except add (assigned id) and search (array).
Errors return an error string under `error` (400 invalid input, 401 credentials,
403 access denied, 502 upstream failure). Times use a 24-hour clock.

- GET status includes connected, state, currentId, nextId, nextEpoch,
  nextAlarm (ISO 8601 with offset or null), muted, alarms, volume,
  brightness, snooze, autoOff, locale, screen, alarmFlags, sleep, limit,
  bedtime and stats. Alarms include the edit fields plus gradual,
  targetHour, targetMinute, targetDays and targetStart (Unix seconds).
  Stats give alarm, wake and off seconds since midnight and snoozes per
  day, today first. Missing values are null.
- POST add takes enabled (boolean), hour, minute, days (Sunday bit 0
  through Saturday bit 6, zero for once), volume (0–100), name and uri
  (HTTP or local:///1). Optional important is boolean. Optional target
  takes an object with hour, minute and days (1–65535), or null to cancel.
  edit adds id (0–7) and fingerprint and allows omitting name and uri together.
  Omitted target and important are preserved. toggle takes id, enabled and fingerprint.
  delete takes id and fingerprint. Read fingerprint from the alarm in status.
  Missing or changed alarms return 409. Reload before retrying. Unreadable
  slots have only id and unreadable=true. Status is cached for two seconds.
  Both integrations control the current occupant of a slot.
- settings takes key and integer value for volume, brightness (1–100),
  autoOff or snooze (seconds). display24, alwaysOn, sound, doubleTap and
  remoteOnly each take enabled. sleep takes duration (1–65535 seconds),
  flags (1 breathing, 2 sound, add to combine), brightness and volume
  (0–100), name and uri (both empty for silence). limit takes target
  (0–255 snoozes/week) and days mask. bedtime takes hour, minute and
  star (boolean). sync, disable-auto-off, stop-sleep, remove-limit and
  remove-bedtime take empty objects.
- GET stations lists name, url, region and custom (true for user entries).
  station-add takes name, url and region. station-delete takes url.
  search takes name and optional countrycode (two letters), returns up to
  30 entries with a converted boolean.

## Configuration and tests

Compose reads shell variables or your own `.env` file.

- `KELLO_HOST` (required clock IP), `KELLO_PORT=4444`
- `APP_USER=kello`, `APP_PASSWORD` (required unless you explicitly set
  `APP_NO_PASSWORD=yes`, which allows anyone with access to make changes)
- `TZ=Europe/Zurich` (IANA zone), `STATION_LIBRARY=on` (off disables search)
- `PORT=8080`, `DATA_DIR=/data`, `ALLOWED_HOSTS` (empty by default)

The base image uses the mutable python:3.12-slim tag. No digest was verified offline.

IP addresses and localhost work automatically. For local DNS names set
`ALLOWED_HOSTS` to a comma-separated list of extra names without schemes.
The app assumes a range of 60–65535 seconds for auto-off and 1–65535 for snooze.

Compose runs as UID 10001 with a read-only root filesystem. Existing
data volumes must allow this UID to write /data. Python 3.12+ uses only
the standard library and needs system time zone data and CA certificates. Export APP_PASSWORD first. Run locally with
`KELLO_HOST=192.0.2.10 DATA_DIR=./data python3 -m kello.server` after
substituting your clock's IP. Run `python3 -m unittest discover -s tests`
for tests using only a fake clock on loopback.
