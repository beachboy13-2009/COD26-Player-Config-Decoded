"use strict";
// Optional. Run with node test_menu_ui.cjs from reencode.
const assert = require("node:assert/strict");
const {blocked, request, search, group, percent, panel, accountName, account, switchPrompt, flow, next, busy} =
  require("./menu/state.js");
const [x, y, z] = ["main/1/ABC@1/f32", "main/1/ABC@2/string", "pm/1/ABC@1/f32"];
const controls = {
  [x]: {access:"EDIT"}, [y]: {access:"COPY ONLY",donor:"example"}, [z]: {access:"READ ONLY"}
};
const page = {tab:"Controller",subtab:"Inputs",label:"Axis",evidence:"menu-id",ids:[x]};
const mirror = {...page,tab:"Quick Settings"};
const candidate = {...page,label:"Alternate",evidence:"candidate",ids:[z]};
const variant = {...page,ids:[y]};
const raw = [x,y,z].map(id => ({ids:[id],terms:id.toLowerCase()}));
const pages = [page,mirror,candidate,variant];
assert.deepEqual(search("axis",pages,raw), [page,variant]);
assert.deepEqual(search("abc@1",pages,raw), [raw[0],raw[2]]);
assert.deepEqual(search("alternate",pages,raw), [candidate]);
assert.equal(blocked(candidate),true);
assert.notEqual(group(page),group(mirror));
assert.equal(group(page),group({...page,label:"Child",parent:"Axis"}));
const draft = new Map([[page.ids[0],"1.2"],[mirror.ids[0],"2.0"],[y,"example"]]);
assert.deepEqual(request(controls,draft),{edits:{[x]:"2.0"},copies:[y]});
for (const [id,val] of [[y,"fake"],[z,"1.0"],["bad","1.0"]]) {
  assert.throws(() => request(controls,new Map([[id,val]])));
}
console.log("Passed menu search, grouping, mirror and request checks");
const trialControls = {
  [x]: {access:"COPY ONLY",donor:"2",trial:{scale:10}},
  [y]: {access:"READ ONLY",trial:{scale:1}}, [z]: {access:"READ ONLY"}
};
const both = new Map([[x,"2"],[y,"0.45"]]);
assert.throws(() => request(trialControls,both));
assert.deepEqual(request(trialControls,both,true), {edits:{},copies:[x],experimental:{[y]:"0.45"}});
assert.deepEqual(request(trialControls,new Map([[x,"0.5"]]),true),
  {edits:{},copies:[],experimental:{[x]:"0.5"}});
assert.throws(() => request(trialControls,new Map([[z,"0.2"]]),true));
console.log("Passed opt-in trial, donor priority and unrelated field checks");

assert.equal(percent({step:3,total:4}),75);
assert.equal(percent({step:9,total:4}),100);
assert.equal(percent({step:-2,total:4}),0);
assert.equal(percent({step:5,total:0}),0);
assert.equal(percent({step:1}),0);
assert.equal(percent(null),0);
const run = (s, ...events) => events.reduce(next, s);
const job = (id, status, extra) => ({type:"job", job:{id, status, step:1, total:2, label:"Working", ...extra}});
// Startup: progress, account choice, error and retry, then the editor.
let s = run(flow(), {type:"started",id:"a"}, job("a","running"));
assert.equal(s.view,"loading");
assert.equal(s.job.label,"Working");
assert.equal(busy(s),true);
assert.equal(run(s, job("old","error")), s);
const choices = [{id:"1",label:"Account 1"},{id:"2",label:"Account 2"}];
s = run(s, job("a","choose",{choices}));
assert.equal(s.view,"choose");
assert.deepEqual(s.choices,choices);
s = run(s, {type:"account"}, {type:"started",id:"b"}, job("b","error",{error:"Exit the game first."}));
assert.deepEqual([s.view,s.error],["error","Exit the game first."]);
s = run(s, {type:"retry"}, {type:"started",id:"c"}, job("c","done"));
assert.equal(s.view,"loading");
assert.equal(run(s,{type:"failed",error:"state"}).view,"error");
s = run(s, {type:"loaded"});
assert.equal(s.view,"editing");
assert.equal(busy(s),false);
// Build leads to the swap panel. Failure keeps the draft in the editor.
assert.equal(run(s,{type:"build"},{type:"failed",error:"bad"}).view,"editing");
const liveInfo = {mode:"live",players:"P:/players",account:"1",snapshot:"snap",can_swap:true,game_flags:3};
const built = panel({trial:"trial-1",changes:[{id:x,before:"1",stored:"2"}],stores:12,
  players:"T:/trial-1/players",changes_txt:"T:/trial-1/CHANGES.txt"}, liveInfo);
assert.deepEqual([built.can_swap,built.game_flags,built.reason,built.live],[true,3,"","P:/players"]);
s = run(s, {type:"build"});
assert.equal(busy(s),true);
s = run(s, {type:"built",panel:built});
assert.equal(s.view,"swapPanel");
const home = s;
// View and Verify never change the panel; only Swap does.
const viewed = run(home, {type:"view"}, {type:"opened"});
assert.equal(viewed.view,"swapPanel");
assert.equal(viewed.panel,built);
assert.equal(viewed.notice.tone,"ok");
assert.equal(run(home,{type:"view"},{type:"opened",error:"No folder"}).notice.tone,"bad");
let v = run(home, {type:"verify"}, {type:"started",id:"v"}, job("v","running"));
assert.equal(v.view,"verifying");
assert.equal(busy(v),true);
assert.equal(run(v,{type:"close"}), v);
assert.equal(run(v,{type:"swap"}), v);
const checks = [{label:"Plan replay",ok:true,detail:""},{label:"Full folder",ok:false,detail:"1 file differs"}];
v = run(v, job("v","done",{result:{ok:false,checks}}));
assert.deepEqual(v.report,{ok:false,checks});
assert.equal(busy(v),false);
let back = run(v, {type:"close"});
assert.equal(back.view,"swapPanel");
assert.equal(back.panel,built);
assert.deepEqual(back,{...home,job:null});
back = run(home, {type:"verify"}, {type:"started",id:"w"}, job("w","error",{error:"lost"}));
assert.equal(back.report.error,"lost");
assert.equal(run(back,{type:"close"}).panel,built);
assert.equal(run(home,{type:"verify"},{type:"failed",error:"403"},{type:"close"}).view,"swapPanel");
assert.equal(run(home,{type:"back"}).view,"editing");
for (const e of ["loaded","account","retry","close","stopped"]) assert.equal(run(home,{type:e}), home);
// Swap: progress, rollback errors return to the same panel, success, then reload or close.
let w = run(home, {type:"swap"}, {type:"started",id:"s"}, job("s","running",{label:"archiving"}));
assert.deepEqual([w.view,w.job.label,busy(w)],["swapping","archiving",true]);
assert.equal(run(w,{type:"back"}), w);
const failed = run(w, job("s","error",{error:"Settings changed since the app opened"}));
assert.deepEqual([failed.view,failed.panel,failed.notice.tone],["swapPanel",built,"bad"]);
assert.match(failed.notice.text,/Settings changed since the app opened\. The active players folder is unchanged\./);
const stranded = run(w, job("s","error",{error:"Swap failed: x. Automatic restore did not finish (y). Move it back."}));
assert.doesNotMatch(stranded.notice.text,/unchanged/);
assert.match(run(w,{type:"failed",error:"offline"}).notice.text,/Lost contact/);
assert.match(run(home,{type:"swap"},{type:"failed",error:"403"}).notice.text,/did not start/);
const result = {archive:"A:/archive/x",changes_txt:"A:/archive/x/CHANGES.txt",players:"P:/players"};
w = run(w, job("s","done",{result}));
assert.deepEqual([w.view,w.result,busy(w)],["swapped",result,false]);
assert.equal(run(w,{type:"verify"}), w);
const reload = run(w, {type:"back"});
assert.deepEqual([reload.view,reload.panel,reload.result,reload.job],["loading",null,null,null]);
const closed = run(w, {type:"close"});
assert.deepEqual([closed.view,busy(closed)],["closed",true]);
assert.deepEqual([run(closed,{type:"stopped"}).stopped,busy(run(closed,{type:"stopped"}))],[true,false]);
// Swap stays off without a live players folder.
const zip = panel({trial:"trial-2",changes:[],stores:12,players:null}, undefined);
assert.equal(zip.can_swap,false);
assert.match(zip.reason,/ZIP/);
assert.equal(panel({trial:"t",players:"T"},{...liveInfo,can_swap:false}).can_swap,false);
const zipHome = run(flow(), {type:"loaded"}, {type:"build"}, {type:"built",panel:zip});
assert.equal(run(zipHome,{type:"swap"}), zipHome);
console.log("Passed startup, swap panel, verify, swap and close flow checks");

// Header label and Switch account. Numeric IDs never become the primary label.
const accounts = [
  {id:"81234567",label:"Battle.net: Name#1234 · last played 12/23 12:30",last_active:"2026-12-23T12:30:00",selected:true},
  {id:"70002595",label:"Account ending 2595 · last played 12/01 09:10",last_active:"2026-12-01T09:10:00",selected:false}];
const two = {...liveInfo,account:"81234567",account_label:accounts[0].label,accounts};
assert.deepEqual(account(two),{label:"Battle.net: Name#1234 · last played 12/23 12:30",canSwitch:true});
assert.deepEqual(account({...two,accounts:[accounts[0]]}),{label:accounts[0].label,canSwitch:false});
assert.equal(account({...two,account_label:undefined,accounts:[]}).label,"Account ending 4567");
assert.equal(account({...two,account_label:"81234567"}).label,"Account ending 4567");
assert.deepEqual(account({mode:"zip",accounts}),{label:"",canSwitch:false});
assert.deepEqual(account(undefined),{label:"",canSwitch:false});
assert.equal(accountName("","70002595"),"Account ending 2595");
assert.equal(accountName(accounts[1].label,"70002595"),accounts[1].label);
assert.doesNotMatch(accountName(undefined,"70002595"),/^\d+$/);
// Switch with no drafts: straight to the picker, then the chosen account loads.
const editing = run(flow(), {type:"loaded"});
s = run(editing, {type:"switch",drafts:0});
assert.equal(s.view,"loading");
const pick = [{id:accounts[0].id,label:accounts[0].label},{id:accounts[1].id,label:accounts[1].label}];
s = run(s, {type:"started",id:"sw"}, job("sw","choose",{choices:pick}));
assert.deepEqual([s.view,s.choices],["choose",pick]);
s = run(s, {type:"account"});
assert.deepEqual([s.view,s.job],["loading",null]);
s = run(s, {type:"started",id:"sw2"}, job("sw2","running"), job("sw2","done"), {type:"loaded"});
assert.equal(s.view,"editing");
// Switch with drafts asks first; cancel keeps the editor, confirm discards and loads.
assert.equal(switchPrompt(0),null);
assert.equal(switchPrompt(1),"Switching account discards your 1 draft change");
assert.equal(switchPrompt(3),"Switching account discards your 3 draft changes");
const asking = run(editing, {type:"switch",drafts:3});
assert.equal(asking.view,"confirmSwitch");
assert.equal(busy(asking),false);
assert.equal(run(asking,{type:"cancel"}).view,"editing");
assert.equal(run(asking,{type:"confirm"}).view,"loading");
assert.equal(run(asking,{type:"build"}), asking);
assert.equal(run(home,{type:"switch",drafts:0}), home);
console.log("Passed account label, switch visibility, switch flow and draft confirmation checks");

const Display = require("./menu/display.js");
const field = (rid, kind, v) => Display.format({rid},{kind},v);
assert.equal(field("S014","f32","0.800000"),"80");
assert.equal(field("S010","f32","0.01"),"1");
assert.equal(field("S006","bool","false"),"Standard");
assert.equal(field("S095","bool","true"),"Controller");
assert.equal(field("S251","bool","true"),"Affected");
assert.equal(field("S250","f32","120.000000"),"120");
assert.equal(field("S245","enum","1_Near"),"Near");
assert.equal(field("S284","text","{device id}"),"Current device");
assert.equal(field("S130","string","standard"),"Standard");
console.log("Passed menu captions, units and device masking");

const {visible} = require("./menu/state.js");
const base = {...page, rid:"S098"}, control = {...page,rid:"S099"};
const legacy = {...page,rid:"O030",subtab:"October menu"};
const more = {...legacy,extra:true,after:"S098",subtab:base.subtab};
const source = [base,control,legacy];
assert.deepEqual(visible(source,[more],false,false),[base,control]);
assert.deepEqual(visible(source,[more],true,false),source);
for (const dev of [false,true]) assert.deepEqual(visible(source,[more],dev,true),[base,more,control]);
const standard = {...more,rid:"O031",standard:true};
assert.deepEqual(visible(source,[more,standard],false,false),[base,standard,control]);
assert.deepEqual(visible(source,[more,standard],true,false),source);
assert.deepEqual(visible(source,[more,standard],false,true),[base,more,standard,control]);
assert.equal(field("S180","string","tap_all"),"Apply All");
assert.equal(field("S186","string","breath"),"Sprint / Tactical Sprint / Focus");
assert.equal(field("S076","string","carousel"),"Weapon Cycle");
assert.equal(field("S059","bool","true"),"Free");
assert.equal(field("S167","bool","false"),"Trigger");
assert.equal(field("S185","bool","false"),"Hold");
assert.equal(field("S182","bool","true"),"Hold");
assert.equal(field("S078","i32","1"),"Hold");
assert.equal(field("S078","i32","0"),"Toggle");
assert.equal(field("S037","string","all"),"On");
assert.equal(field("O007","f32","0.7"),"0.7");
assert.equal(field("H014","f32","0.7"),"0.7");
console.log("Passed normal, expanded and developer navigation checks");

const incoming = {value:"choice",record:{choice:"example"}};
const imported = {[y]:{access:"COPY ONLY",donor:null,incoming}};
assert.deepEqual(request(imported,new Map([[y,"choice"]])),{edits:{},copies:[],choices:{[y]:incoming.record}});
assert.throws(() => request(imported,new Map([[y,"another"]])));
console.log("Passed copy-only preset request checks");

const flag = "g.cod26.1.0.b/1/E2482BDC@0/bool";
const paired = {[x]:{access:"EDIT",companion:{value:"false",flags:{[flag]:"true"}}}};
assert.deepEqual(request(paired,new Map([[x,"false"]])),{edits:{[x]:"false"},copies:[],companions:{[flag]:"true"}});
assert.deepEqual(request(paired,new Map([[x,"true"]])),{edits:{[x]:"true"},copies:[]});
assert.deepEqual(request({[x]:{access:"EDIT"}},new Map([[x,"false"]])),{edits:{[x]:"false"},copies:[]});
console.log("Passed companion flag request checks");

const {importNotes, localNote} = require("./menu/state.js");
assert.deepEqual(importNotes({values:{},held:{system:[],player:[]},protected:[],skipped:[],other:0}),[]);
const notes = importNotes({match:{pc:false,player:false,vendor:"amd"},
  held:{system:["NVIDIA Reflex Low Latency","Upscaling/Sharpening"],player:[]}, protected:["LastUsedGPU","Monitor"],
  skipped:["Horizontal Stick Sensitivity"],other:2});
assert.deepEqual(notes.map(([title]) => title),["This PC","This player","Kept: hardware, account and game-written values (2)",
  "Skipped, not usable in your config (1)","Not imported (2)"]);
assert.equal(notes[0][1],"Different PC — kept 2 settings for this PC (AMD GPU): NVIDIA Reflex Low Latency, " +
  "Upscaling/Sharpening");
assert.equal(notes[1][1],"Different player — nothing held back");
assert.equal(notes[2][1],"LastUsedGPU, Monitor");
assert.match(notes[4][1],/Yours stay as they are/);
const same = importNotes({match:{pc:true,player:true,vendor:null},held:{system:[],player:[]},protected:[],other:0});
assert.deepEqual(same,[["This PC","Same PC — nothing held back"],["This player","Same player — nothing held back"]]);
assert.equal(importNotes({match:{pc:false,player:false},held:{system:["Resolution"],player:["X"]}})[1][1],
  "Different player — kept 1 setting for this player: X");
assert.deepEqual(importNotes({skipped:3,other:"x"}),[]);
assert.match(localNote({local:"game"}),/Written by the game/);
assert.match(localNote({local:"system",vendor:"nvidia"}),/only on an NVIDIA GPU/);
assert.match(localNote({local:"system",vendor:"choice"}),/Some choices need a GPU vendor/);
assert.match(localNote({local:"system"}),/another PC keep your value/);
assert.match(localNote({local:"player"}),/another player keep your value/);
assert.equal(localNote({local:"player",why:"two-factor one-time password prompt seen"}),
  "Two-factor one-time password prompt seen. Belongs to this player. Imports from another player keep your value.");
assert.equal(localNote({local:"game",why:7}),"Written by the game. Imports keep your value.");
console.log("Passed import summary checks");

const {crc32, zip:zipParts} = require("./menu/state.js");
assert.equal(crc32(Buffer.from("abc")),0x352441C2);
assert.equal(crc32(new Uint8Array()),0);
const folder = [["players/s.1.0.cod26.txt",Buffer.from("system")],["players/123/é.b",new Uint8Array([0,1,255])],
  ["players/123/empty.b",new Uint8Array()]];
const packed = Buffer.concat(zipParts(folder).map(p => Buffer.from(p.buffer,p.byteOffset,p.byteLength)));
const python = require("node:child_process").spawnSync("python",["-c",
  "import sys,zipfile,io,json;z=zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()));z.testzip();" +
  "print(json.dumps({i.filename:list(z.read(i)) for i in z.infolist()}))"],{input:packed});
if (python.error) console.log("Skipped ZIP readback: Python not found");
else {
  assert.equal(python.status,0,String(python.stderr));
  assert.deepEqual(JSON.parse(python.stdout),Object.fromEntries(folder.map(([n,b]) => [n,[...b]])));
}
console.log("Passed players folder ZIP checks");
