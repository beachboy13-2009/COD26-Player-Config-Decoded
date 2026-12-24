"use strict";
// Optional. Run with node test_standard_ui.cjs from reencode.
const assert = require("node:assert/strict");
const Display = require("./menu/display.js");
const field = (rid, kind, v) => Display.format({rid},{kind},v);
const labels = (rid, kind, map) => {
  for (const [v,label] of Object.entries(map)) assert.equal(field(rid,kind,v),label,rid+" "+v);
};

labels("S097","string",{thumbstick_default:"Default", thumbstick_southpaw:"Southpaw", thumbstick_legacy:"Legacy",
  thumbstick_legacysouthpaw:"Legacy Southpaw", thumbstick_southpaw_ns:"Southpaw No Swap",
  thumbstick_legacysouthpaw_ns:"Legacy Southpaw No Swap"});
for (const rid of ["S033","S143"]) labels(rid,"string",{none:"Off", sprint:"On", super_sprint:"Tactical Sprint Assist"});
for (const rid of ["S049","S160"]) labels(rid,"string",{disabled:"Off", safe_jump:"Free Fall"});
for (const rid of ["S055","S165"]) labels(rid,"string",{jump:"On"});
for (const rid of ["S037","S171"]) labels(rid,"string",{double_tap:"Double Tap", hold:"Hold"});
labels("S068","string",{always:"Always Enabled"});
labels("S074","string",{disabled:"On Toggle"});
labels("S180","string",{tap_all:"Apply All", tap_single:"Apply One"});
labels("S230","enum",{"Low Quality":"Low", "Medium Quality":"Normal", "High Quality":"High"});
labels("S264","text",{"":"Home Theater", headphones_rex:"Headphones"});
assert.notEqual(field("S264","text","headphones_cer"),"Headphones");
labels("S316","string",{style:"Square", none:"Round"});
labels("S317","string",{none:"On", rotation_disabled:"Off"});
labels("S320","bool",{false:"Off", true:"On"});
labels("S328","bool",{false:"Off", true:"On"});
labels("S075","bool",{false:"Press", true:"Hold"});
labels("O077","bool",{false:"Hold", true:"Toggle"});
labels("S185","bool",{false:"Hold", true:"Toggle"});
labels("S084","bool",{false:"Hold", true:"Toggle"});
labels("S078","i32",{0:"Toggle", 1:"Hold"});
labels("S332","i32",{0:"Off", 1:"On"});
labels("S349","i32",{0:"Off", 1:"On"});
labels("S266","i32",{0:"Windows Default", 2:"Stereo", 6:"5.1 Surround", 16:"16 Channels"});
for (const rid of ["S258","S259"]) {
  labels(rid,"f32",{"1":"Default (100%)", "0.75":"Moderate (75%)", "0.5":"Low (50%)", "0.25":"Minimal (25%)"});
  assert.deepEqual(Object.keys(Display.choices({rid})),["1","0.75","0.5","0.25"]);
}
labels("S031","i32",{0:"Default"});
labels("S105","f32",{"0.5":"50"});
labels("S347","string",{"Text chat completly enabled":"Enabled"});
// Pending rows keep plain values. No label order is assumed.
labels("S327","i32",{0:"0"});
labels("S252","f32",{"1":"1"});
console.log("Passed MW4 choice labels and proven token subsets");

assert.deepEqual(Object.keys(Display.choices({rid:"S266"})),["0","2","4","6","8","16"]);
assert.deepEqual(Display.bounds({rid:"S225"}),[50,100]);
assert.deepEqual(Display.bounds({rid:"S217"}),[50,200]);
assert.equal(Display.bounds({rid:"S014"}),undefined);
assert.equal(Display.choices({rid:"S014"}),undefined);
console.log("Passed MW4 slider limits and listed numeric choices");

for (const role of ["header","action","preset","account","keybind","device","pending","offmenu"]) {
  const [chip,detail] = Display.roles[role];
  assert.ok(chip && chip.length <= 16 && detail.endsWith("."),role);
}
assert.equal(Display.roles.offmenu[0],"Not in game menu");
assert.doesNotMatch(Display.roles.offmenu[1],/read-only|removed/i);
assert.match(Display.risky,/another PC or player/);
assert.equal(Display.roles.pending[0],"Pending");
const controls = {
  a:{name:"HDRMinLum",file:"g.cod26.1.0.l.txt",key:"HDRMinLum@0"},
  b:{name:"DxrMode",file:"s.1.0.cod26.txt",key:"DxrMode@1"},
  c:{name:"MinimapStyleBR",file:"g.cod26.1.0.b",key:"F9E81DF9@0"},
  d:{name:"SoundInputDevice",file:"s.1.0.cod26.txt",key:"SoundInputDevice@0"}};
const page = {ids:Object.keys(controls)};
assert.deepEqual(page.ids.map(id => Display.variant(page,id,controls)),
  ["Minimum Luminance","Quality","Warzone","Selected device"]);
console.log("Passed MW4 roles and variant names");
