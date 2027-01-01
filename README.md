# Kello Web: give your Kello alarm clock a new life

Did your Kello's radio stations stop working? Kello Web is a small app that runs on your own
network and controls the clock from your phone, tablet or computer. No cloud, no account, no
subscription, no flashing.

<p>
  <img src="docs/phone.png" alt="Kello Web on a phone: next alarm, alarm list and radio" width="260">
  <img src="docs/computer.png" alt="Kello Web on a computer screen" width="560">
</p>

## What you get

- **Wake up to internet radio again.** 32 stations from Switzerland, the UK and Recife (Brazil)
  are built in. Search for more, or add your own stream.
- **Up to eight alarms.** Pick the weekdays, the station and the volume, and switch each one on
  or off with one tap. Leave all days unselected to ring once.
- **Holiday mode.** Mute all alarms while you're away.
- **Radio now.** Play and stop a station whenever you like.
- **Snooze and stop** a ringing alarm from your phone.
- **Summer and winter time** are sent to the clock automatically.
- **The clock's extras** in one place: gradual wake-up, sleep programs, bedtime alert, snooze
  limit, wake statistics and display settings.
- **Works everywhere.** Fits phone, tablet and computer screens, in English or German.
- **Smart home ready.** Includes examples for Home Assistant and ioBroker, plus a simple HTTP API.
- **Light.** One small Docker container, plain Python, no extra libraries.

This is an unofficial community project, not affiliated with Kello. It has been tested on one
clock (firmware 20180613): adding, editing and deleting alarms, radio wake-up, snooze and the
time zone update work. Holiday mode, the clock's extras and the Home Assistant example have not
been tried on real hardware yet.

## Install

You need your Kello on Wi-Fi, and a computer on the same network that runs Docker and stays on.

**1. Find your clock's address.** Open your router's list of connected devices, note the Kello's
IP address, and set the router to always give it that address (often called "DHCP reservation").

**2. Get the app.**

```sh
git clone https://github.com/djlagaffe/kello-local.git
cd kello-local
```

**3. Add your settings.** Create a file named `.env` in that folder:

```
KELLO_HOST=192.168.1.50
APP_PASSWORD=choose-a-long-password
```

Use your clock's address and your own password. Your time zone is `Europe/Zurich` unless you add
a line such as `TZ=Europe/London`.

**4. Start it.**

```sh
docker compose up -d --build
```

**5. Open it.** Go to `http://SERVER-IP:8080/`, where `SERVER-IP` is the computer running Docker.
Sign in as `kello` with your password. On a phone, add the page to your home screen.

To update later: `git pull && docker compose up -d --build`.

Kello Web is for your home network only. Please read [Security](#security).

### If something doesn't work

- **"Clock unreachable":** check the clock's address and that the Docker computer can reach it on
  TCP port 4444.
- **A station doesn't play:** the clock needs a direct plain HTTP audio stream. HTTPS addresses
  are not supported. Press **Play** to test a station before you use it for an alarm.
- **A change seems missing:** the page refreshes every ten seconds. Wait for that before trying
  again, because the clock may already have received it.

## Using it

**Alarms.** Tap **Add alarm**, choose the time, weekdays and sound, and save. "Clock tone" uses
the clock's built-in sound instead of a station.

**Your own stations.** Open **More** to search for MP3 stations, or add a stream address
yourself. You can save up to 200 (name up to 40 bytes, address up to 200 bytes); only these can
be deleted. Removing a station leaves existing alarms unchanged.

**Gradual wake-up.** In an alarm's **More** section, choose at least one weekday, enter your
current wake time as the alarm time, then the earlier target time and the number of days.

**More** also holds the 24-hour display, always-on screen, sound, double tap, remote-only snooze,
auto-off, sleep programs, weekly snooze limit, bedtime alert and seven days of wake statistics.

**Summer and winter time.** The app sends your time zone and the next change to the clock at
start, every six hours and after each change. The clock still gets the time itself from the
internet. It accepted the update in testing; an actual switch has not been observed yet. If the
clock does not reply, the app reports a failure and retries after five minutes. Turn this off with
`AUTO_TIMEZONE=off`. **Set clock time** sends the server's time and time zone by hand, so check
the server's clock first.

## Home Assistant

Merge `integrations/homeassistant.yaml` into `configuration.yaml`, replacing `SERVER-IP`
throughout. Define `kello_user` and `kello_password` in `secrets.yaml`. For a server without a
password, remove the authentication, username and password lines. Copy the alarm switch for each
used slot, using its ID from the status. Check the configuration and restart.

The sensors show state, next alarm and ringing. Call `script.kello_play` with a plain HTTP stream
in `url`. Use `script.kello_stop`, `script.kello_snooze` or `script.kello_stop_radio` without
arguments. These scripts refresh `sensor.kello_state` and raise HTTP errors.

## ioBroker

Paste `integrations/iobroker.js` into a new script of the JavaScript adapter. Set `HOST`, `PORT`,
`USER` and `PASSWORD` at the top and start it. No extra packages are required.

Under `0_userdata.0.kello` you can read `state`, `ringing` and `nextAlarm` (empty if none). Write
`muted`, `volume` or `alarms.N.enabled` for an existing slot 0–7. Write a stream address to
`commands.play`, or `true` to `commands.stopRadio`, `commands.snooze` or `commands.stop`. Send
writes with `ack=false`; commands reset after use. The status refreshes every 30 seconds.

## HTTP API

Replace `SERVER-IP` below. With a password, add `-u kello` to curl and enter it when prompted.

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

<details>
<summary>API reference</summary>

All paths are below `/api/`. `GET /health` is public. `GET /api/*` requires `X-Kello: 1` or
`Authorization`, even with cookies. POST requests need `Content-Type: application/json`,
including an empty object for button actions. API numbers are decimal and times use a 24-hour
clock. Success returns `{"ok":true}`, except `add` (assigned id) and `search` (array). Errors
return a string under `error` (400 invalid input, 401 credentials, 403 access denied, 502 upstream
failure). A timeout on a required operation returns 502. The health check tests the web server
only.

- `GET status` includes connected, state, currentId, nextId, nextEpoch (Unix seconds or null),
  nextAlarm (ISO 8601 with offset or null), muted, alarms, volume, brightness, snooze, autoOff,
  locale, screen, alarmFlags, sleep, limit, bedtime and stats. Alarms include the edit fields plus
  gradual, targetHour, targetMinute, targetDays and targetStart (Unix seconds). Stats give alarm,
  wake and off seconds since midnight and snoozes per day, today first. Missing values are null.
  Status is cached for two seconds; on lock timeout it may return the last snapshot with
  `stale: true`.
- `add` takes enabled (boolean), hour, minute, days (Sunday bit 0 through Saturday bit 6, zero for
  once), volume (0–100), name and uri (HTTP or `local:///1`). Optional important is boolean.
  Optional target takes an object with hour, minute and days (1–65535), or null to cancel.
- `edit` adds id (0–7) and fingerprint and allows omitting name and uri together. Omitted target
  and important are preserved. `toggle` takes id, enabled and fingerprint. `delete` takes id and
  fingerprint.
- Read the fingerprint from the alarm in status. Missing or changed alarms return 409; reload
  before retrying. Unreadable slots have only id and `unreadable: true`. Both integrations control
  whatever alarm currently occupies a slot.
- `settings` takes key and integer value for volume, brightness (1–100), autoOff or snooze
  (seconds; the app assumes 60–65535 for autoOff and 1–65535 for snooze).
- `display24`, `alwaysOn`, `sound`, `doubleTap` and `remoteOnly` each take enabled. `sleep` takes
  duration (1–65535 seconds), flags (1 breathing, 2 sound, add to combine), brightness and volume
  (0–100), name and uri (both empty for silence). `limit` takes target (0–255 snoozes per week)
  and days mask. `bedtime` takes hour, minute and star (boolean).
- `sync`, `disable-auto-off`, `stop-sleep`, `remove-limit` and `remove-bedtime` take empty
  objects.
- `GET stations` lists name, url, region and custom (true for your own). `station-add` takes name,
  url and region. `station-delete` takes url. `search` takes name and an optional countrycode (two
  letters) and returns up to 30 entries with a converted boolean.

</details>

## Settings and development

Set these in `.env` or as shell variables:

| Setting | Default | Meaning |
|---|---|---|
| `KELLO_HOST` | required | the clock's address |
| `KELLO_PORT` | `4444` | the clock's port |
| `APP_USER` | `kello` | sign-in name |
| `APP_PASSWORD` | required | sign-in password |
| `APP_NO_PASSWORD` | `no` | `yes` removes sign-in: anyone with access can change alarms |
| `TZ` | `Europe/Zurich` | your IANA time zone |
| `AUTO_TIMEZONE` | `on` | `off` stops the automatic time zone updates |
| `STATION_LIBRARY` | `on` | `off` disables the station search |
| `PORT` | `8080` | web port |
| `DATA_DIR` | `/data` | where your stations and sessions are stored |
| `ALLOWED_HOSTS` | empty | local DNS names you use to open the app, comma-separated |

IP addresses and `localhost` work without `ALLOWED_HOSTS`.

The container runs as user 10001 with a read-only root filesystem, so existing data volumes must
let this user write to `/data`. To run without Docker you need Python 3.12 or newer, system time
zone data and CA certificates. Export `APP_PASSWORD`, then:

```sh
KELLO_HOST=192.0.2.10 DATA_DIR=./data python3 -m kello.server
```

Run the tests, which use only a fake clock on your own computer, with
`python3 -m unittest discover -s tests`.

## Security

**Use Kello Web on a trusted home network only.** Never expose the app or the clock to the
internet, forward their ports, or put the clock on untrusted Wi-Fi.

- **The clock has no password.** Any device on your network can control it directly on TCP 4444.
  `APP_PASSWORD` protects only this web app.
- **No HTTPS.** Others on your network could read your password and session cookie, so don't reuse
  an important password. The browser also sends the cookie to other services on the same host.
- **Choose a long password.** No minimum length is enforced. Five failed attempts from one address
  block new sign-ins from it for 30 seconds. Devices behind a proxy may share an address.
- **Firewalls:** the port is published on every network interface of the Docker computer, and
  Docker-published ports usually bypass host firewalls such as ufw. To limit this, bind to its
  network address in `compose.yaml`, for example `"192.168.1.10:8080:8080"`.
- **Sessions** last 180 days, also across restarts. Use **Sign out** on shared devices. Changing
  `APP_PASSWORD` or `APP_USER` signs everyone out. Up to 64 password-bound token hashes are stored
  in `sessions.json`; if storage fails, new sessions last only until restart.
- **Overload:** slow requests from two devices can use up all 16 request slots and block others.
- **Station search** sends your search term and country code to radio-browser.info over HTTPS,
  and only when you search. HTTPS stream addresses are converted to HTTP; check an address before
  pressing **Play**, because the clock, not the app, connects to it.
- **Password visibility:** Docker administrators can read `APP_PASSWORD`, and the ioBroker script
  holds it in plain text.
- **Base image:** it uses the moving `python:3.12-slim` tag, without a pinned digest.

## Licence

MIT. See [LICENSE](LICENSE).
