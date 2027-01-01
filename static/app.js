"use strict";
const words = {
  alarm:["Alarm","Wecker"], holidayOn:["On - all alarms muted","Ein - alle Wecker stumm"],
  welcome:["Sign in to Kello","Bei Kello anmelden"], login:["Sign in","Anmelden"], logout:["Sign out","Abmelden"],
  username:["Username","Benutzername"], password:["Password","Passwort"],
  denied:["Check your username and password.","Prüfe Benutzername und Passwort."],
  throttle:["Too many attempts. Wait 30 seconds.","Zu viele Versuche. Warte 30 Sekunden."],
  stale:["Showing the last known clock status.","Letzter bekannter Stand des Weckers."],
  "Stations file damaged":["Stations file damaged. Check the saved stations file.","Senderdatei beschädigt. Prüfe die gespeicherte Senderliste."],
  brightHint:["Adjust the clock display.","Helligkeit der Uhr einstellen."],
  delayHint:["Time until the alarm rings again.","Zeit bis zum nächsten Klingeln."],
  searchHint:["Send a station name to the online directory.","Sendernamen im Online-Verzeichnis suchen."],
  stationsHint:["Save a direct radio stream for later.","Einen direkten Radiostream speichern."],
  importantHint:["Mark this alarm as important on the clock.","Diesen Wecker auf der Uhr als wichtig markieren."],
  gradualHint:["Choose a target time and how many days to reach it.","Zielzeit und Anzahl der Tage bis dahin wählen."],
  noAlarm:["No alarms yet. Tap Add alarm to set one.","Noch kein Wecker. Tippe auf Wecker hinzufügen."],
  noNext:["No upcoming alarm","Kein Wecker geplant"],
  unreadable:["Couldn’t read alarm","Wecker nicht lesbar"],
  "Alarm changed":["Alarm changed elsewhere. Check the updated list.","Wecker wurde geändert. Bitte Liste prüfen."],
  pick:["Choose at least one weekday for gradual waking.","Zum schrittweisen Aufstehen mindestens einen Wochentag wählen."],
  offline:["Can’t reach Kello. Check that the clock is on and connected to Wi-Fi.","Kello ist nicht erreichbar. Prüfe, ob der Wecker eingeschaltet und im WLAN ist."],
  again:["Retry","Erneut versuchen"], playing:["Playing","Wiedergabe"],
  stopped:["Radio stopped","Radio gestoppt"], stopRadio:["Stop radio","Radio stoppen"],
  stopAlarm:["Stop alarm","Wecker stoppen"], added:["Station added","Sender hinzugefügt"],
  term:["Search term","Suchbegriff"], found:["stations found","Sender gefunden"],
  show:["Show more","Mehr anzeigen"], direct:["Plain HTTP streams only. Check the address before playing.","Nur HTTP-Streams. Adresse vor dem Abspielen prüfen."],
  nameHint:["Up to 40 UTF-8 bytes, no control characters.","Bis 40 UTF-8-Bytes, keine Steuerzeichen."],
  urlHint:["Direct http:// stream, up to 200 bytes. No playlists.","Direkter http://-Stream, bis 200 Bytes. Keine Wiedergabelisten."],
  duplicate:["This stream is already saved.","Dieser Stream ist bereits gespeichert."],
  full:["200 stations saved. Delete one first.","200 Sender gespeichert. Lösche zuerst einen."],
  auto:["Auto-off","Automatisch abschalten"], group:["Days","Tage"],
  autoHint:["Starts at 30 minutes. Set 60–65535 seconds.","Startwert 30 Minuten. Wähle 60–65535 Sekunden."],
  autoZone:["Automatic summer/winter time","Automatische Sommer-/Winterzeit"],
  zoneSent:["last sent","zuletzt gesendet"], zoneFailed:["failed","fehlgeschlagen"],
  syncHint:["Use the server’s time and time zone.","Zeit und Zeitzone des Servers übernehmen."],
  sleepHint:["Fall asleep with light or sound.","Mit Licht oder Ton einschlafen."],
  limitHint:["Choose how often you can snooze each week.","Lege fest, wie oft du pro Woche schlummern kannst."],
  bedtimeHint:["Get a reminder to go to bed.","Lass dich ans Schlafengehen erinnern."],
  doubleTapHint:["Tap the clock twice to snooze.","Zum Schlummern zweimal auf den Wecker tippen."],
  remoteOnlyHint:["Snooze from the app only.","Nur über die App schlummern."],
  display24Hint:["Show 14:00 instead of 2 PM.","14:00 statt 2 PM anzeigen."],
  alwaysOnHint:["Keep the display lit at night.","Display nachts eingeschaltet lassen."],
  soundHint:["Allow alarms to play audio.","Wecktöne zulassen."],
  noStats:["No data from the clock yet.","Noch keine Daten vom Wecker."],
  more:["More","Mehr"], important:["Important alarm","Wichtiger Wecker"],
  gradual:["Wake up earlier gradually","Schrittweise früher aufstehen"],
  target:["Target time","Zielzeit"], count:["Number of days","Anzahl Tage"],
  display24:["24-hour display","24-Stunden-Anzeige"], alwaysOn:["Screen always on","Display immer an"],
  doubleTap:["Double tap","Doppeltippen"], remoteOnly:["Remote snooze only","Nur aus der Ferne schlummern"],
  playSound:["Play sound","Ton abspielen"], sync:["Set clock time","Uhrzeit einstellen"],
  sleep:["Sleep program","Einschlafprogramm"], duration:["Duration (seconds)","Dauer (Sekunden)"],
  breathe:["Breathing light","Pulsierendes Licht"], start:["Start","Starten"],
  limit:["Weekly snooze limit","Schlummerlimit pro Woche"], max:["Maximum per week","Maximum pro Woche"],
  activeDays:["Active days","Aktive Tage"], bedtime:["Bedtime alert","Schlafenszeit"],
  star:["Show star","Stern anzeigen"], stats:["Last 7 days","Letzte 7 Tage"],
  today:["Today","Heute"], yesterday:["Yesterday","Gestern"], ago:["days ago","Tage zuvor"],
  statLabels:["Alarm · Snoozes · Awake · Off","Wecker · Schlummern · Wach · Aus"],
  search:["Search radio-browser.info","Auf radio-browser.info suchen"],
  country:["Country code (optional, e.g. CH)","Ländercode (optional, z. B. CH)"],
  empty:["No stations found","Keine Sender gefunden"], Other:["Other","Sonstige"],
  saving:["Sending…","Wird gesendet…"], saved:["Done","Erledigt"],
  unknown:["Unavailable","Nicht verfügbar"], remaining:["seconds left","Sekunden übrig"],
  retry:["Could not complete this action. Check the clock and try again.","Aktion fehlgeschlagen. Wecker prüfen und erneut versuchen."],
  "Search disabled":["Station search is disabled","Sendersuche ist deaktiviert"],
  "Search unavailable":["Station search unavailable","Sendersuche nicht erreichbar"],
  alarms:["Alarms","Wecker"], add:["Add alarm","Wecker hinzufügen"], edit:["Edit","Bearbeiten"],
  del:["Delete","Löschen"], sure:["Delete this item?","Eintrag löschen?"], cancel:["Cancel","Abbrechen"],
  save:["Save","Speichern"], on:["On","Ein"], off:["Off","Aus"], enabled:["Enabled","Aktiv"],
  time:["Time","Uhrzeit"], once:["Once","Einmal"], days:["Pick days to repeat, or leave blank to ring once.","Zum Wiederholen Tage wählen. Ohne Auswahl klingelt der Wecker einmal."],
  weekdays:["Su Mo Tu We Th Fr Sa","So Mo Di Mi Do Fr Sa"], next:["Next alarm","Nächster Wecker"],
  tone:["Clock tone","Weckton"], keep:["Keep current sound","Aktuellen Ton behalten"],
  sound:["Sound","Ton"], mute:["Holiday mode","Ferienmodus"],
  radio:["Radio now","Radio hören"], station:["Station","Sender"], play:["Play","Abspielen"],
  stop:["Stop","Stopp"], snooze:["Snooze alarm","Wecker schlummern lassen"], settings:["Settings","Einstellungen"],
  volume:["Volume","Lautstärke"], brightness:["Brightness","Helligkeit"],
  autoOff:["Auto-off (seconds)","Abschalten (Sekunden)"], delay:["Snooze (seconds)","Schlummerzeit (Sekunden)"],
  stations:["Stations","Sender"], newStation:["Add station","Sender hinzufügen"], region:["Region","Region"],
  name:["Name","Name"], url:["Stream URL (http://)","Stream-URL (http://)"],
  Switzerland:["Switzerland","Schweiz"], UK:["UK","Großbritannien"], "Recife (Brazil)":["Recife (Brazil)","Recife (Brasilien)"],
  waiting:["Ready","Bereit"], ringing:["Ringing","Wecker klingelt"], snoozed:["Snoozed","Schlummermodus"],
  alarms_muted:["Alarms muted","Wecker stumm"], loading:["Connecting…","Verbinden…"],
  failed:["Connection failed","Verbindung fehlgeschlagen"],
  "Clock unreachable or timed out":["Clock unreachable or timed out","Wecker nicht erreichbar oder Zeitüberschreitung"],
  "Invalid input":["Invalid input","Ungültige Eingabe"],
  "the clock is only proven with plain http":["the clock is only proven with plain http","Nur einfaches HTTP wurde mit dem Wecker getestet"]
};
let de = (localStorage.language || navigator.language).startsWith("de");
const t = key => words[key]?.[+de] ?? key;
const main = document.querySelector("main"), dialog = document.querySelector("dialog");
const errorBox = document.querySelector("#error"), language = document.querySelector("#language");
let pendingRender = false, offline = false;
const notice = document.querySelector("#notice");
function announce(message) {
  notice.textContent = message;
  clearTimeout(announce.timer);
  announce.timer = setTimeout(()=>notice.textContent="",5000);
}
let statusData, stations = [], radioURL, busy = 0, polling = false, version = 0;
const tone = "local:///1";
function el(tag, ...children) {
  const node = document.createElement(tag);
  for (const child of children) {
    if (child instanceof Node) node.append(child);
    else {
      const span = document.createElement("span");
      span.textContent = child;
      node.append(span);
    }
  }
  return node;
}
function group(cls, ...children) {
  const node = el("div", ...children);
  node.className = cls;
  return node;
}
const row = (...nodes) => group("row", ...nodes);
function icon(path) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns,"svg"), shape = document.createElementNS(ns,"path");
  svg.setAttribute("viewBox","0 0 24 24");
  svg.setAttribute("aria-hidden","true");
  shape.setAttribute("d",path);
  shape.setAttribute("stroke","currentColor");
  shape.setAttribute("stroke-width","1.8");
  shape.setAttribute("stroke-linejoin","round");
  shape.setAttribute("stroke-linecap","round");
  shape.setAttribute("fill","none");
  svg.append(shape);
  return svg;
}
function button(text, action, primary=false) {
  const b = el("button", text);
  b.type = "button";
  b.onclick = action;
  if (primary) b.className = "primary";
  if (text===t("add")) b.prepend(icon("M12 5v14M5 12h14"));
  if (text===t("play")) b.prepend(icon("M6 4l13 8-13 8Z"));
  if (text===t("edit")) b.prepend(icon("M4 20l4-1L20 7l-4-4L4 15Z M13 6l4 4"));
  if (text===t("del")) {
    b.className = "remove";
    b.prepend(icon("M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"));
  }
  return b;
}
function toggle(label, value, change) {
  if (value == null) return el("small",t("unknown"));
  const b = button(t(value ? "on" : "off"), async ()=>{
    if (busy) return;
    await change(!value);
    if (b.isConnected && !dialog.contains(b)) b.setAttribute("aria-checked",value);
  });
  b.setAttribute("role","switch");
  b.setAttribute("aria-label",label);
  b.setAttribute("aria-checked",value);
  return b;
}
function input(type, value, min, max) {
  const n = document.createElement("input");
  Object.assign(n,{type,value,required:true});
  if (min !== undefined) Object.assign(n,{min,max});
  return n;
}
function slider(key, n) {
  const display = el("span");
  n.oninput = () => display.textContent = n.value;
  n.oninput();
  return el("label", t(key)+" ", display, n);
}
async function api(op, body) {
  const response = await fetch("/api/"+op, body ? {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)
  } : {headers:{"X-Kello":"1"}});
  if (response.status===401 && !login) location.reload();
  if (response.headers.has("X-Kello-Session") && !login) logout.hidden = false;
  const data = await response.json();
  if (!response.ok) throw Object.assign(Error(data.error),{status:response.status});
  return data;
}
function report(e) {
  const alert = dialog.open ? dialog.querySelector("[role=alert]") : errorBox;
  alert.classList.remove("progress");
  alert.textContent =
    e.message==="gradual" ? t("pick") : e instanceof TypeError ? t("failed") : words[e.message] ? t(e.message) : t("retry");
}
async function refresh(force=false) {
  if (busy || polling && !force) return;
  polling = true;
  const id = ++version;
  try {
    const [s,list] = await Promise.all([api("status"),api("stations")]);
    if (id !== version) return;
    errorBox.textContent = "";
    const changed = offline || JSON.stringify([s,list]) !== JSON.stringify([statusData,stations]);
    offline = false;
    if (s.stale) {
      errorBox.textContent = t("stale");
      if (["ringing","snoozed"].includes(statusData?.state)) {
        render();
        return;
      }
    }
    statusData = s;
    stations = list;
    if (force || changed || pendingRender) render(force);
  } catch(e) {
    if (id === version) {
      offline = true;
      errorBox.classList.remove("progress");
      const now = new Date();
      errorBox.replaceChildren(el("p",t("offline")),el("small",time({hour:now.getHours(),minute:now.getMinutes()})),
        button(t("again"),()=>refresh(true)));
      render();
    }
  } finally { polling = false; }
}
async function send(op, body={}, rollback=()=>{}) {
  if (busy && !["stop","snooze"].includes(op)) return rollback();
  const feedback = dialog.open ? dialog.querySelector("[role=alert]") : errorBox;
  feedback.classList.add("progress");
  feedback.textContent = t("saving");
  busy++;
  version++;
  try {
    await api(op,body);
    feedback.textContent = "";
    dialog.close();
    let message = t("saved");
    if (["add","edit"].includes(op))
      message = de ? "Wecker "+time(body)+" gespeichert" : "Alarm "+time(body)+" saved";
    if (op==="play") message = t("playing")+" · "+stations.find(s=>s.url===body.url)?.name;
    if (op==="stop-radio") message = t("stopped");
    if (op==="station-add") message = t("added")+" · "+body.name;
    announce(message);
    pendingRender = true;
  } catch(e) {
    rollback(e);
    if (e.status===409) {
      dialog.close();
      announce(t("Alarm changed"));
      pendingRender = true;
      return;
    }
    report(e);
    return;
  } finally {
    busy--;
    if (pendingRender && !busy) await refresh(true);
  }
}
function editor(title, nodes, action, submit="save") {
  const heading = el("h2",title);
  heading.id = "heading";
  const alert = el("p");
  alert.setAttribute("role","alert");
  const save = button(t(submit),null,true);
  if (submit==="del") save.className = "danger";
  save.type = "submit";
  const form = el("form", heading,...nodes,alert,row(button(t("cancel"),()=>dialog.close()),save));
  form.onsubmit = e => { e.preventDefault(); action(); };
  if (busy) return;
  dialog.replaceChildren(form);
  dialog.showModal();
  (form.querySelector("input:not([disabled]),select") || form.querySelector("button")).focus();
}
function remove(item, op, body) {
  const kind = op==="delete" ? t("alarm") : op==="station-delete" ? t("station") : "";
  const title = [kind,item].filter(Boolean).join(" ");
  editor(de ? title+" löschen?" : "Delete "+title+"?",[],()=>send(op,body),"del");
}
function choices(alarm) {
  const select = el("select");
  if (alarm) {
    if (alarm.id !== undefined && alarm.uri !== tone && !stations.some(s=>s.url===alarm.uri))
      select.add(new Option(t("keep"),""));
    select.add(new Option(t("tone"),tone));
  }
  for (const region of new Set(stations.map(s=>s.region))) {
    const g = el("optgroup");
    g.label = t(region);
    for (const s of stations.filter(s=>s.region===region)) g.append(new Option(s.name,s.url));
    select.append(g);
  }
  // A new alarm has no sound yet: start on a station, not on the clock tone.
  const current = alarm ? alarm.uri ?? radioURL ?? stations[0]?.url : radioURL;
  if ([...select.options].some(o=>o.value===current)) select.value = current;
  return select;
}
const pad = n => String(n).padStart(2,"0");
const twelve = () => statusData?.locale != null && !(statusData.locale & 1);
function time({hour,minute}) {
  return (twelve() ? hour%12 || 12 : pad(hour))+":"+pad(minute)+(twelve() ? hour<12?" AM":" PM" : "");
}
function timePicker(value) {
  function part(count, current, label, format) {
    const select = el("select");
    select.setAttribute("aria-label",label);
    for (let i=0;i<count;i++) select.add(new Option(format(i),i));
    select.value = current;
    return select;
  }
  const period = twelve() ? part(2,Math.floor(value.hour/12),"AM/PM",i=>i?"PM":"AM") : null;
  const hours = part(period?12:24,period?value.hour%12:value.hour,de?"Stunde":"Hour",
    h=>period ? h || 12 : pad(h));
  const minutes = part(60,value.minute,"Minute",pad);
  const picker = group("picker",hours,":",minutes);
  if (period) picker.append(period);
  picker.read = ()=>({hour:+hours.value+(period?12*period.value:0),minute:+minutes.value});
  return picker;
}
const weekdays = () => t("weekdays").split(" ");
function edit(a={hour:7,minute:0,volume:50,enabled:true,days:0}) {
  const when = timePicker(a), volume = input("range",a.volume,0,100);
  const select = choices(a), adding = a.id === undefined;
  let days = a.days, enabled = a.enabled;
  const chips = weekdays().map((day,i)=>{
    const b = button(day,()=>{ days ^= 1<<i; sync(); });
    function sync(){ b.setAttribute("aria-pressed",!!(days & (1<<i))); }
    sync();
    return b;
  });
  const sw = toggle(t("enabled"),enabled,()=>{
    enabled = !enabled;
    sw.textContent = t(enabled?"on":"off");
    sw.setAttribute("aria-checked",enabled);
  });
  const important = checkbox(a.important), gradual = checkbox(a.gradual);
  const goal = timePicker(a.gradual ? {hour:a.targetHour,minute:a.targetMinute} : {hour:6,minute:30});
  const count = input("number",a.targetDays || 7,1,65535);
  const update = () => { for (const n of [...goal.querySelectorAll("select"),count]) n.disabled = !gradual.checked; };
  gradual.onchange = update;
  update();
  const advanced = el("details",el("summary",t("more")),
    el("label",important,t("important")),el("small",t("importantHint")),
    el("label",gradual,t("gradual")),el("small",t("gradualHint")),
    el("label",t("target"),goal),el("label",t("count"),count));
  const dayGroup = group("days",...chips);
  dayGroup.setAttribute("role","group");
  dayGroup.setAttribute("aria-label",t("group"));
  editor(t(adding?"add":"edit"),[el("label",t("time"),when),el("p",t("days")),dayGroup,
    el("label",t("sound"),select),slider("volume",volume),row(t("enabled"),sw),advanced],()=>{
    const {hour,minute} = when.read();
    const body = {id:a.id,fingerprint:a.fingerprint,hour,minute,days,volume:+volume.value,enabled};
    body.important = important.checked;
    if (gradual.checked) {
      if (!days) { chips[0].focus(); return report(Error("pick")); }
      const target = goal.read();
      if (!a.gradual || target.hour !== a.targetHour || target.minute !== a.targetMinute || +count.value !== a.targetDays)
        body.target = {...target, days:+count.value};
    } else if (a.gradual) body.target = null;
    if (adding || select.value && select.value !== a.uri) {
      body.uri = select.value;
      body.name = select.value===tone ? "Bees" : select.selectedOptions[0].textContent;
    }
    send(adding?"add":"edit",body);
  });
}
function newStation() {
  const region = el("select"), name = input("text",""), url = input("url","http://");
  for (const r of ["Switzerland","UK","Recife (Brazil)","Other"]) region.add(new Option(t(r),r));
  const nameHelp = el("small",t("nameHint")), urlHelp = el("small",t("urlHint"));
  editor(t("newStation"),[el("label",t("region"),region),el("label",t("name"),name,nameHelp),
    el("label",t("url"),url,urlHelp)],()=>{
    name.removeAttribute("aria-invalid");
    url.removeAttribute("aria-invalid");
    send("station-add",{region:region.value,name:name.value,url:url.value},e=>{
      if (e?.status!==400) return;
      const field = e.message==="nameHint" ? name : url;
      field.setAttribute("aria-invalid","true");
      field.focus();
    });
  });
}
function setting(key) {
  const value = statusData[key] ?? "";
  const range = key==="volume" || key==="brightness";
  const n = input(range?"range":"number",value,key==="volume"?0:key==="autoOff"?60:1,range?100:65535);
  if (value==="") return row(t(key==="snooze"?"delay":key),t("unknown"));
  n.onchange = ()=>{
    const reset = ()=>{ n.value=value; n.oninput?.(); };
    if (!n.reportValidity()) return reset();
    send("settings",{key,value:+n.value},reset);
  };
  return range ? slider(key,n) : el("label",t(key==="snooze"?"delay":key),n);
}
function render(force=true) {
  document.documentElement.lang = de?"de":"en";
  language.textContent = de?"English":"Deutsch";
  if (login) {
    login.querySelector("h2").textContent = t("welcome");
    login.querySelector("button").textContent = t("login");
    for (const key of ["username","password"])
      login.elements[key].previousElementSibling.textContent = t(key);
    errorBox.textContent = "";
    return;
  }
  logout.textContent = t("logout");
  const s = statusData;
  if (!s || offline && !["ringing","snoozed"].includes(s.state)) {
    if (!offline) return main.replaceChildren(el("p",t("loading")));
    return main.replaceChildren();
  }
  const state = el("section");
  state.className = "hero";
  const current = s.alarms.find(a=>a.id===s.currentId && !a.unreadable);
  if (["ringing","snoozed"].includes(s.state)) {
    const label = t("alarm")+(current ? " "+time(current) : "");
    state.append(el("h2",s.state==="ringing" ? label+(de?" klingelt":" is ringing") : label+" · "+t("snoozed")),
      row(button(t("snooze"),()=>send("snooze"),true),button(t("stopAlarm"),()=>send("stop"))));
  } else if (s.muted) state.append(el("h2",t("alarms_muted")));
  else {
    state.append(el("h2",t("next")));
    if (s.nextAlarm) {
      const date = new Date(s.nextAlarm.slice(0,10)+"T12:00:00");
      const [hour,minute] = s.nextAlarm.slice(11,16).split(":").map(Number);
      state.append(el("strong",time({hour,minute})),
        date.toLocaleDateString(de?"de":"en",{weekday:"long",month:"long",day:"numeric"}));
    } else state.append(t(s.state ? "noNext" : "unknown"));
  }
  if (offline) return main.replaceChildren(state);
  const add = button(t("add"),()=>edit(),true);
  add.disabled = s.alarms.length>=8;
  const holiday = t(s.muted==null?"unknown":s.muted?"holidayOn":"off");
  const mute = toggle(t("mute")+" · "+holiday,s.muted,muted=>send("mute",{muted}));
  if (s.muted!=null) mute.textContent = holiday;
  const alarms = el("section",row(el("h2",t("alarms")),add),group("row holiday",t("mute"),mute));
  alarms.className = "alarms";
  if (!s.alarms.length) alarms.append(el("p",t("noAlarm")));
  for (const a of s.alarms) {
    if (a.unreadable) {
      alarms.append(el("article",t("unreadable")+" #"+(a.id+1)));
      continue;
    }
    const ref = {id:a.id,fingerprint:a.fingerprint};
    const days = weekdays().filter((_,i)=>a.days & (1<<i)).join(" ") || t("once");
    const title = time(a)+" · "+(a.uri===tone?t("tone"):a.name);
    alarms.append(el("article",row(el("strong",time(a)),toggle(title,a.enabled,enabled=>send("toggle",{...ref,enabled}))),
      el("p",days+" · "+(a.uri===tone?t("tone"):a.name)),
      row(button(t("edit"),()=>edit(a)),button(t("del"),()=>remove(title,"delete",ref)))));
  }
  const select = choices();
  select.onchange = ()=>radioURL=select.value;
  const play = button(t("play"),()=>send("play",{url:select.value}),true);
  play.disabled = !select.options.length;
  const radio = el("section",el("h2",t("radio")),el("label",t("station"),select),
    row(play,button(t("stopRadio"),()=>send("stop-radio"))),
    setting("volume"));
  const list = el("section",row(el("h2",t("stations")),button(t("newStation"),newStation)),el("small",t("stationsHint")));
  for (const s of stations.filter(s=>s.custom))
    list.append(row(s.name,button(t("del"),()=>remove(s.name,"station-delete",{url:s.url}))));
  const previous = main.querySelector("details");
  const more = el("details",el("summary",t("more")),advancedSettings(s),list);
  more.open = previous?.open || false;
  pendingRender = false;
  if (!force && previous) {
    // Keep active controls and their selection, including partially typed numbers.
    const sections = [state,alarms,radio,more];
    sections.forEach((section,i)=>{
      const old = main.children[i];
      if ((i>=2 && old.contains(document.activeElement)) || dialog.open) pendingRender = true;
      else old.replaceWith(section);
    });
  } else main.replaceChildren(state,alarms,radio,more);
}
language.onclick = ()=>{ de=!de; localStorage.language=de?"de":"en"; render(); if (offline) refresh(true); };
const login = document.querySelector("#login"), logout = document.querySelector("#logout");
render();
if (login) {
  login.onsubmit = async event=>{
    event.preventDefault();
    const submit = login.querySelector("button");
    submit.disabled = true;
    try {
      await api("login",Object.fromEntries(new FormData(login)));
      location.replace("/");
    } catch(e) {
      errorBox.textContent = t(e.status===429?"throttle":e.status===401?"denied":"failed");
      submit.disabled = false;
    }
  };
} else {
  logout.onclick = async ()=>{
    try { await api("logout",{}); location.replace("/"); }
    catch(e) { report(e); }
  };
  refresh();
  setInterval(()=>refresh(),10000);
}

function checkbox(value) {
  const box = input("checkbox","");
  box.required = false;
  box.checked = !!value;
  return box;
}
function editSleep(s) {
  const duration = input("number",s?.duration || 1800,1,65535);
  const light = checkbox((s?.flags ?? 1) & 1), sound = checkbox(s?.flags & 2);
  const select = choices({uri:s?.uri || tone});
  const brightness = input("range",s?.brightness ?? 50,0,100);
  const volume = input("range",s?.volume ?? 30,0,100);
  editor(t("sleep"),[el("label",t("duration"),duration),el("label",light,t("breathe")),
    slider("brightness",brightness),el("label",sound,t("playSound")),
    el("label",t("sound"),select),slider("volume",volume)],()=>{
    const uri = sound.checked ? select.value : "";
    const name = uri === tone ? "Bees" : uri ? select.selectedOptions[0].textContent : "";
    send("sleep",{duration:+duration.value,flags:+light.checked + 2*sound.checked,
      brightness:+brightness.value,volume:+volume.value,name,uri});
  },"start");
}
function editLimit(s) {
  const target = input("number",s?.target ?? 5,0,255);
  const boxes = weekdays().map((_,i)=>checkbox((s?.days ?? 127) & (1<<i)));
  const labels = weekdays().map((day,i)=>el("label",boxes[i],day));
  editor(t("limit"),[el("label",t("max"),target),el("p",t("activeDays")),row(...labels)],()=>{
    const days = boxes.reduce((mask,b,i)=>mask | (b.checked<<i),0);
    send("limit",{target:+target.value,days});
  });
}
function editBedtime(s) {
  const when = timePicker(s || {hour:22,minute:0}), star = checkbox(s?.flags & 1);
  editor(t("bedtime"),[el("label",t("time"),when),el("label",star,t("star"))],
    ()=>send("bedtime",{...when.read(),star:star.checked}));
}
function stats(days) {
  const section = el("section",el("h2",t("stats")));
  if (!days) return el("section",section.firstChild,t("noStats"));
  section.append(el("p",t("statLabels")));
  days.forEach((day,i)=>{
    const label = i===0 ? t("today") : i===1 ? t("yesterday") : i+" "+t("ago");
    const values = ["alarm","snoozes","wake","off"].map(key=>{
      const n = day[key];
      if (n == null) return "–";
      if (key === "snoozes") return n;
      return time({hour:Math.floor(n/3600),minute:Math.floor(n/60)%60});
    });
    section.append(row(label,values.join(" · ")));
  });
  return section;
}
function advancedSettings(s) {
  const panel = el("section",el("h2",t("settings")),setting("brightness"),el("small",t("brightHint")),
    setting("snooze"),el("small",t("delayHint")),
    row(t("auto"),toggle(t("auto"),s.autoOffEnabled,on=>on ?
      send("settings",{key:"autoOff",value:1800}) : send("disable-auto-off"))),
    el("small",t("autoHint")));
  if (s.autoOffEnabled) panel.append(setting("autoOff"));
  for (const [key,flags,bit] of [["display24",s.locale,1],["alwaysOn",s.screen,1],
    ["sound",s.alarmFlags,1],["doubleTap",s.alarmFlags,2],["remoteOnly",s.alarmFlags,4]]) {
    const label = t(key==="sound"?"playSound":key);
    panel.append(row(label,toggle(label,flags==null?null:!!(flags & bit),enabled=>send(key,{enabled}))),el("small",t(key+"Hint")));
  }
  const zone = s.autoTimezone;
  let summary = t("autoZone")+" "+t(zone?.result==="off"?"off":"on");
  if (zone?.time != null) {
    const stamp = new Date(zone.time*1000).toLocaleString(de?"de-CH":"en-GB",
      {day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"});
    summary += " · "+t(zone.result==="sent"?"zoneSent":"zoneFailed")+" "+stamp;
  }
  panel.append(button(t("sync"),()=>send("sync")),el("small",t("syncHint")),el("small",summary),
    row(button(t("sleep"),()=>editSleep(s.sleep)),button(t("stop"),()=>send("stop-sleep"))),el("small",t("sleepHint")));
  if (s.sleep?.remaining) panel.append(el("p",s.sleep.remaining+" "+t("remaining")));
  for (const [key,edit] of [["limit",editLimit],["bedtime",editBedtime]]) {
    const item = s[key];
    const line = row(button(t(key),()=>edit(item)));
    if (item) line.append(key==="limit"?item.target:time(item),
      button(t("del"),()=>remove(t(key),"remove-"+key,{})));
    panel.append(line,el("small",t(key+"Hint")));
  }
  return el("div",panel,stats(s.stats),el("section",button(t("search"),searchStations),el("small",t("searchHint"))));
}
function searchStations() {
  const term = input("search",""), country = input("text","");
  term.maxLength = 100;
  country.required = false;
  country.pattern = "[A-Za-z]{2}";
  const results = el("div");
  editor(t("search"),[el("label",t("term"),term),el("label",t("country"),country),results],async ()=>{
    const body = {name:term.value};
    if (country.value) body.countrycode = country.value;
    const submit = dialog.querySelector("[type=submit]");
    submit.disabled = true;
    results.replaceChildren(t("loading"));
    dialog.querySelector("[role=alert]").textContent = "";
    try {
      const matches = await api("search",body);
      results.replaceChildren();
      results.append(el("p",matches.length+" "+t("found")),el("small",t("direct")));
      let offset = 0;
      function showPage() {
        for (const {name,url,region} of matches.slice(offset,offset+10)) {
          const status = el("p");
          status.setAttribute("role","status");
          results.append(el("article",el("b",name),el("small",url),
            row(button(t("play"),async ()=>{
              try {
                await api("play",{url});
                status.textContent = t("playing")+" · "+name;
              } catch(e) { if (results.isConnected) report(e); }
            }),button(t("newStation"),()=>send("station-add",{name,url,region}))),status));
        }
        offset += 10;
        if (offset<matches.length) results.append(button(t("show"),e=>{
          e.currentTarget.remove();
          showPage();
        }));
      }
      showPage();
    } catch(e) {
      results.replaceChildren();
      if (results.isConnected) report(e);
    } finally { submit.disabled = false; }
  },"search");
}
