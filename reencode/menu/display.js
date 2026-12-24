"use strict";
// Presentation only. The setting and pending change keep their exact stored units.
const Display = (() => {
  const booleans = new Map();
  function pair(ids, off, on) {
    for (const n of ids.split(" ")) booleans.set("S" + n, [off,on]);
  }
  // Explicit polarity only. Registry caption order alone doesn't establish it.
  pair("006 025 122 125 126 127", "Standard", "Inverted");
  pair("015 095", "Keyboard & Mouse", "Controller");
  pair("032", "Operating System", "Game");
  pair("047 053 162", "Toggle", "Hold");
  pair("056", "Independent", "Shared");
  pair("190", "Independent", "Paired");
  pair("057", "Standard", "Inverted");
  pair("062", "Dedicated Keybind", "Sprint / Tactical Sprint / Focus");
  pair("070 172", "Behind Vehicle", "Free Look");
  pair("071 173", "Melee / Finishing Move / Body Shield", "ADS");
  pair("072 084 085 086 094 174 193 198", "Hold", "Toggle");
  pair("183", "Press", "Hold");
  pair("059 167", "Trigger", "Free");
  pair("182", "Toggle", "Hold");
  pair("185", "Hold", "Toggle");
  pair("195", "Directional Buttons", "Stick");
  pair("206", "Unlimited", "Custom");
  pair("251", "Independent", "Affected");
  pair("260", "1st Person ADS", "3rd Person ADS");
  pair("280", "Open Mic", "Push to Talk");
  pair("075", "Press", "Hold");
  booleans.set("O077", ["Hold","Toggle"]);
  const hundreds = new Set("007 010 014 105 108 109 110 111 112 113 212 222 225 268 269 270 271 272 273 293 309 312".split(" "));
  // Only values the game is known to write. Keys are stored values, labels are MW4 captions.
  const camera = {"1":"Default (100%)", "0.75":"Moderate (75%)", "0.5":"Low (50%)", "0.25":"Minimal (25%)"};
  const toggle = {"0":"Off", "1":"On"};
  const listed = {S258:camera, S259:camera, S078:{"0":"Toggle","1":"Hold"}, S332:toggle, S349:toggle,
    S266:{"0":"Windows Default","2":"Stereo","4":"4 Channels","6":"5.1 Surround","8":"7.1 Surround","16":"16 Channels"}};
  // In-game slider limits inside the wider stored range, in displayed units.
  const limits = {S225:[50,100], S217:[50,200]};
  const tokens = {
    S033:{none:"Off", sprint:"On", super_sprint:"Tactical Sprint Assist"},
    S049:{disabled:"Off", safe_jump:"Free Fall"},
    S055:{jump:"On"},
    S068:{always:"Always Enabled"},
    S074:{disabled:"On Toggle"},
    S097:{thumbstick_default:"Default", thumbstick_southpaw:"Southpaw", thumbstick_legacy:"Legacy",
      thumbstick_legacysouthpaw:"Legacy Southpaw", thumbstick_southpaw_ns:"Southpaw No Swap",
      thumbstick_legacysouthpaw_ns:"Legacy Southpaw No Swap"},
    S230:{"Low Quality":"Low", "Medium Quality":"Normal", "High Quality":"High"},
    S264:{"":"Home Theater", headphones_rex:"Headphones"},
    S316:{style:"Square", none:"Round"},
    S317:{none:"On", rotation_disabled:"Off"},
  };
  for (const [from,to] of [["S033","S143"],["S049","S160"],["S055","S165"],["S074","S175"]]) tokens[to] = tokens[from];
  const roles = {
    header:["Opens in game","This group opens in the game."],
    action:["In-game tool","A live tool in the game. It saves no setting by itself."],
    preset:["Preset","Applies several other settings at once. Change those settings instead."],
    account:["Account","Saved on your Activision account, not on this PC."],
    keybind:["Keybind","Set on the keybinds page in the game. The editor keeps keybinds unchanged."],
    device:["This PC","Choose the device in the game. The editor never writes device names."],
    pending:["Pending","Not editable yet. The stored values for this option are still being confirmed."],
    offmenu:["Not in game menu","Not shown in the Modern Warfare 4 menu."],
  };
  const risky = "Held back when importing from another PC or player. Tied to this PC or account.";
  const terms = {
    disabled:"Off", enabled:"On", "Enabled + boost":"On + Boost", "BT709_sRGB":"2.2 (sRGB)",
    buttons_default:"Default",thumbstick_default:"Default", immediately:"Instant",
    ads_melee:"ADS + Melee",ads_dpad_down:"ADS + Down Button",single_tap_sprint:"Single Tap Sprint",
    slide_tap:"Tap to Slide", dive_tap:"Tap to Dive",reload_tap:"Tap to Reload",contextual_tap:"Prioritize Interact",
    helmet:"Helmet Camera",DLSS:"NVIDIA DLSS",min:"Minimum", full:"Full",off:"Off",on:"On",
    tap_all:"Apply All", tap_single:"Apply One", breath:"Sprint / Tactical Sprint / Focus", carousel:"Weapon Cycle",
    "Text chat completly enabled":"Enabled"
  };
  function readable(text) {
    return text.replace(/^QUALITY_|^\d+_/,"").replace(/_/g," ").replace(/([a-z])([A-Z])/g,"$1 $2")
      .replace(/\b[A-Z]{4,}\b/g, w => /^(HDR|DLSS|SMAA|VRS|NVIDIA|RGB|VRAM|KBM|HUD|WARZONE|HDMI|SSAA|HBAO|FXAA)$/.test(w) ? w : w.toLowerCase())
      .replace(/\b\w/g, c => c.toUpperCase()).replace(/\b(Ads|Fov|Kbm|Hud|Fps|Gpu|Cpu|Rgb|Hdr|Dlc|Vram|Ptt)\b/g, s => s.toUpperCase());
  }
  const scale = (p,c) => c.kind === "f32" && p.rid.startsWith("S") && hundreds.has(p.rid.slice(1)) ? 100 : 1;
  const number = n => String(+Number(n).toPrecision(10));
  function format(p,c,v) {
    if (Object.hasOwn(tokens[p.rid] || {},v)) return tokens[p.rid][v];
    if (Object.hasOwn(listed[p.rid] || {},v)) return listed[p.rid][v];
    if (v === "") return "Enter a value";
    if (c.kind === "bool") return (booleans.get(p.rid) || ["Off","On"])[Number(v === "true")];
    if (c.kind === "word32" && /color/i.test(c.name)) return "Custom";
    if (c.kind.startsWith("opaque")) return "Custom";
    if (c.kind === "text") {
      if (["RefreshRate","Resolution"].includes(c.name) && /^[0-9 xX.]+$/.test(v)) return v;
      if (p.extra) return "Current selection";
      if (p.rid !== "S264" || !/^[a-zA-Z0-9_ -]{1,45}$/.test(v)) return v ? "Current device" : "Default";
    }
    if (["f32","i32","u8","word32"].includes(c.kind) && Number.isFinite(Number(v))) {
      if (["S003","S054"].includes(p.rid)) return ({"0.3":"Slow","0.49":"Moderate","0.7":"Fast"})[v] || v;
      if (p.rid === "S031" && v === "0") return "Default";
      return number(Number(v)*scale(p,c));
    }
    if (p.rid === "S210" && v === "full") return "Native";
    if (["S033","S143","S037","S147","S163","S191"].includes(p.rid) && v === "none") return "Off";
    if (["S048","S157"].includes(p.rid)) return ({auto:"On",manual:"Off"})[v] || readable(v);
    if (["S037","S147"].includes(p.rid) && v === "all") return "On";
    if (Object.hasOwn(terms,v)) return terms[v];
    return readable(String(v));
  }
  const parts = {EnableGamepadHandheld:"Handheld", FocusedModeOpacity:"Opacity", FocusedMode:"Mode",
    HDRMinLum:"Minimum Luminance", HDRMaxLum:"Maximum Luminance", HDRGamma:"Brightness",
    HUDHorizBound:"Horizontal", HUDVertBound:"Vertical", MinimapStyle:"Multiplayer & Zombies", MinimapStyleBR:"Warzone",
    VoiceInputDevice:"Default device", SoundInputDevice:"Selected device"};
  function variant(page,id,controls) {
    const c = controls[id];
    if (c.name === "DxrMode") return c.key.endsWith("@0") ? "Mode" : "Quality";
    if (Object.hasOwn(parts,c.name)) return parts[c.name];
    const store = c.file.includes(".pm.") ? "Alternate" : c.file.startsWith("s.") ? "System" : "Primary";
    const same = page.ids.filter(s => controls[s].file === c.file);
    return same.length > 1 ? (store === "Primary" ? "Option" : store) + " " + (1 + same.indexOf(id)) : store;
  }
  const choices = p => listed[p.rid];
  const bounds = p => limits[p.rid];
  return {booleans, scale, format, number, variant, readable, choices, bounds, roles, risky};
})();
if (typeof module !== "undefined") module.exports = Display;
