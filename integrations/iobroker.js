"use strict";
const HOST = "SERVER-IP";
const PORT = 8080;
const USER = "kello";
const PASSWORD = "";
const ROOT = "0_userdata.0.kello.";
const http = require("http");

function request(op, data) {
  return new Promise((resolve,reject)=>{
    const body = data === undefined ? "" : JSON.stringify(data);
    const req = http.request({
      host:HOST, port:PORT, path:"/api/"+op, method:body ? "POST" : "GET",
      auth:PASSWORD ? USER+":"+PASSWORD : undefined,
      headers:body ? {"Content-Type":"application/json","Content-Length":Buffer.byteLength(body)} : {"X-Kello":"1"}
    },res=>{
      let text = "";
      res.setEncoding("utf8");
      res.on("data",part=>{ text += part; });
      res.on("error",reject);
      res.on("end",()=>{
        if (res.statusCode !== 200) return reject(Error(op+" HTTP "+res.statusCode));
        try { resolve(JSON.parse(text)); } catch(e) { reject(e); }
      });
    });
    req.on("error",reject);
    req.setTimeout(20000,()=>req.destroy(Error("Kello timeout")));
    req.end(body);
  });
}

async function poll() {
  const s = await request("status");
  setState(ROOT+"state",s.state ?? "",true);
  setState(ROOT+"ringing",s.state === "ringing",true);
  setState(ROOT+"nextAlarm",s.nextAlarm ?? "",true);
  for (const key of ["muted","volume"]) {
    if (s[key] != null) setState(ROOT+key,s[key],true);
  }
  for (let id=0; id<8; id++) {
    const alarm = s.alarms.find(a=>a.id === id);
    if (alarm?.unreadable) continue;
    setState(ROOT+"alarms."+id+".enabled",alarm?.enabled ?? false,true);
  }
}

let queue = Promise.resolve();
function schedule(action) {
  queue = queue.then(action).catch(e=>log("Kello "+e.message,"warn"));
}

async function define(key, initial, write, role="state") {
  const path = ROOT+key;
  const common = {name:"Kello "+key,type:typeof initial,role,read:true,write:!!write};
  if (key === "volume") Object.assign(common,{min:0,max:100});
  await createStateAsync(path,initial,false,common);
  if (!write) return;
  on({id:path,ack:false,change:"any"},event=>{
    const value = event.state.val;
    schedule(async ()=>{
      try {
        if (!key.startsWith("commands.") || value) await write(value);
      } finally {
        if (key.startsWith("commands.")) setState(path,initial,true);
        await poll();
      }
    });
  });
}

async function start() {
  await define("state","");
  await define("ringing",false);
  await define("nextAlarm","");
  await define("muted",false,muted=>request("mute",{muted}),"switch");
  await define("volume",0,value=>request("settings",{key:"volume",value}),"level.volume");
  for (let id=0; id<8; id++) {
    await define("alarms."+id+".enabled",false,async enabled=>{
      const alarm = (await request("status")).alarms.find(a=>a.id === id);
      if (!alarm?.fingerprint) throw Error("Alarm unavailable");
      const {fingerprint} = alarm;
      await request("toggle",{id,enabled,fingerprint});
    },"switch");
  }
  await define("commands.play","",url=>request("play",{url}));
  await define("commands.stopRadio",false,()=>request("stop-radio",{}),"button");
  await define("commands.snooze",false,()=>request("snooze",{}),"button");
  await define("commands.stop",false,()=>request("stop",{}),"button");
  schedule(poll);
  setInterval(()=>schedule(poll),30000);
}
start().catch(e=>log("Kello "+e.message,"error"));
