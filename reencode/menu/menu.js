"use strict";
const $ = id => document.getElementById(id);
function el(tag, style, text) {
  const node = document.createElement(tag);
  if (style) node.className = style;
  if (text != null) node.textContent = text;
  return node;
}
function button(title, click, style) {
  const node = el("button", style, title);
  node.type = "button";
  node.onclick = click;
  return node;
}
const icons = {
  "Quick Settings": "M14 2 4 14h7l-1 8 10-13h-7Z",
  "Keyboard & Mouse": "M2 5h20v14H2zM6 9h.2M10 9h.2M14 9h.2M18 9h.2M6 12h.2M10 12h.2M14 12h.2M18 12h.2M8 15h8",
  Controller: "M7 6h10c3 0 4 5 5 11 0 3-3 3-5 0l-2-2H9l-2 2c-2 3-5 3-5 0C3 11 4 6 7 6ZM6 11h4M8 9v4M15 12h.2M18 10h.2",
  Graphics: "M2 4h20v13H2zM12 17v3M7 20h10",
  Audio: "M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q7 7 0 14",
  Interface: "M3 4h18v16H3zM3 10h18M10 10v10",
  "Account & Network": "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 6 0 0 1 16 0",
  Experimental: "M9 3h6M10 3v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M7 14h10",
  "All records": "M3 5h18M3 12h18M3 19h18M7 3v4M16 10v4M10 17v4"
};
const methods = {
  suggested:"Suggested category",
  "menu-id":"Menu ID", name:"Name match", inferred:"Inferred link", registry:"October registry",
  profile:"Profile name", shared:"Shared declaration", candidate:"Candidate", none:"Unlinked", raw:"Exact record"
};
const rawTab = "All records", trialTab = "Experimental";
let trialPages = [], enabled = false, developer = false;
const variants = new Map();
let expanded = false, currentPages = [];
const extraPaths = new Map();
const mainPages = () => currentPages;
const variantKey = p => p.ids.join("|");
const picked = p => variants.get(variantKey(p)) || p.ids[0];
const place = id => paths.get(id)?.find(p => p.rid.startsWith("S") && !blocked(p) && p.tab !== "Quick Settings") ||
  paths.get(id)?.find(p => p.rid.startsWith("S") && !blocked(p)) || extraPaths.get(id) ||
  paths.get(id)?.find(p => !blocked(p));
const readableValue = (id, v, p = place(id)) => developer ? v : Display.format(p || {rid:""},controls[id],v);
const showName = id => developer ? pageName(id) : place(id)?.label ||
  (controls[id].confidence === "unidentified" ? "Unidentified setting" : Display.readable(controls[id].name));
function accessibleDetail(details,page,id,c,navigation) {
  details.replaceChildren(el("div","eyebrow",page.tab), el("h2","",page.label),
    el("p","muted",[page.subtab,page.section,page.parent].filter(Boolean).join(" / ")));
  if (page.extra) {
    details.append(el("p","muted footnote",c?.confidence === "candidate" ?
      "Candidate name. This setting and its location are unconfirmed." : "Additional setting · Suggested location"));
  }
  if (!c || blocked(page)) {
    const shortcut = data.extras.find(p => p.rid === shortcuts[page.rid]);
    if (shortcut && !expanded) {
      details.append(button("Show related settings", () => {
        $("hiddenSettings").checked = expanded = true;
        jump(shortcut);
      }));
      return;
    }
    details.append(el("p","empty",navigation ? "Open this group to see its settings." :
      page.note || Display.roles[page.role]?.[1] || "This option is available in the game only."));
    return;
  }
  const group = el("div","details simple");
  function line(label,text) {
    const row = el("div","detailLine");
    row.append(el("span","muted",label),el("strong","",text));
    group.append(row);
  }
  line("Saved",readableValue(id,c.current,page));
  if (changed(id)) line("Pending",readableValue(id,value(id),page));
  if (Display.bounds(page)) line("Range",Display.bounds(page).join(" – "));
  else if (!Display.choices(page) && c.domain.includes(" to ") && !c.domain.startsWith("one of ")) {
    line("Range",c.domain.split(" to ").map(v => readableValue(id,v,page)).join(" – "));
  }
  details.append(group);
  if (Display.roles[page.role]) details.append(el("p","muted footnote",page.note || Display.roles[page.role][1]));
  if (page.ids.length > 1) {
    const picker = el("select");
    picker.setAttribute("aria-label","Saved version");
    for (const sid of page.ids) picker.add(new Option(Display.variant(page,sid,controls) +
      " · " + readableValue(sid,value(sid),page) + (changed(sid) ? " *" : ""),sid));
    picker.value = id;
    picker.onchange = () => {
      variants.set(variantKey(page),picker.value);
      selected.id = picker.value;
      render(true);
      $("inspect").querySelector("select")?.focus({preventScroll:true});
    };
    details.append(el("div","label","Saved version"),picker,
      el("p","muted footnote","Each version keeps its own value. Changes apply only to the one selected."));
  }
  if (c.trial && enabled) details.append(el("p","pending footnote","Experimental edit"));
  else if (c.trial) {
    details.append(el("p","muted footnote","This control requires experimental editing. The game may reset changes."));
    details.append(button("Enable experimental edits", confirmExperimental));
  }
  else if (c.access === "COPY ONLY" && c.portable) {
    details.append(el("p","muted footnote", c.incoming || c.donor != null ?
      "Choose the original or a saved value." : "Import a backup or shared players folder to use a saved value for this setting."));
  } else if (c.access !== "EDIT" && c.donor == null && !c.incoming) {
    details.append(el("p","muted footnote","View only · Adjust this setting in the game."));
  }
  if (c.risky) details.append(el("p","pending footnote","Risky · " + Display.risky));
  if (c.local) details.append(el("p","muted footnote",MenuState.localNote(c)));
  if (changed(id)) details.append(button("Undo change", () => undo(id)));
  for (const p of paths.get(id) || []) {
    if (p !== page && p.rid.startsWith("S") && !blocked(p) && p.tab !== page.tab) {
      details.append(button("Go to " + p.tab,() => jump(p,id),"jump"));
    }
  }
}
const activeTrial = c => enabled && c?.trial;
function confirmExperimental() {
  modal("Enable experimental edits?", "This unlocks experimental controls for this session. The game may reject these values. Sharing with pending changes includes them.", [
    button("Cancel", () => $("dialog").close()), button("Enable", () => {
      enabled = true;
      $("dialog").close();
      render(true);
    },"primary")]);
}
// Pending edits that only exist because experimental editing is on.
function experimentalDrafts() {
  return [...changes].filter(([id,v]) => {
    try { MenuState.request(controls,new Map([[id,v]]),false); return false; } catch { return true; }
  }).map(([id]) => id);
}
function disableExperimental() {
  const ids = experimentalDrafts();
  const off = () => {
    for (const id of ids) changes.delete(id);
    enabled = false;
    $("dialog").close();
    render(true);
  };
  if (!ids.length) return off();
  modal("Turn off experimental edits?", "Your " + ids.length + " pending experimental edit" +
    (ids.length === 1 ? "" : "s") + " will be discarded.", [button("Keep editing", () => $("dialog").close()),
    button("Discard and turn off", off, "primary")]);
}
const fmt = n => String(Number(n.toPrecision(8)));
function rangeText(t) {
  if (t.choices) return t.choices.join(" / ");
  if (!t.bounds) return "";
  const [low,high,step] = t.bounds;
  return fmt(low) + " – " + fmt(high) + " · step " + fmt(step);
}
function trialDetail(details, c, id, field) {
  const t = c.trial;
  field(details, t.basis, [rangeText(t), t.note].filter(Boolean).join(" · "));
  if (t.scale !== 1) {
    const draft = value(id);
    const ui = draft !== "" && Number.isFinite(Number(draft)) ? fmt(Number(draft) * t.scale) : "—";
    field(details, "Historical menu units", "Stored × " + t.scale + " ≈ " + ui);
  }
  if (t.paired) {
    const other = Object.values(controls).find(o => o.key === t.paired && o.trial);
    details.append(el("p","trialNote","Older menu code also writes " + (other?.name || t.paired) +
      ". This editor changes each field separately."));
  }
  if (!enabled && (tab !== trialTab || $("search").value)) {
    details.append(button("Open experimental controls", () => {
      go(trialTab);
      const target = Array.from($("list").children).find(n => n.dataset.id === id);
      target?.focus();
      target?.scrollIntoView({block:"center"});
    }));
  }
}
function trialNumber(node, c, id, set) {
  const t = c.trial, wrap = el("div","number"), input = el("input");
  input.type = "number";
  input.step = c.kind === "i32" ? "1" : "any";
  input.required = true;
  input.value = value(id);
  if (c.kind === "i32") { input.min = "0"; input.max = "2147483647"; }
  let slide;
  if (t.bounds) {
    const [lo,hi,step] = t.bounds;
    if (t.limit) { input.min = String(lo); input.max = String(hi); }
    // Integer ticks avoid accumulated rounding for repeating scales such as 1 / 300.
    slide = el("input");
    slide.type = "range";
    slide.min = "0";
    slide.max = String(Math.round((hi - lo) / step));
    slide.step = "1";
    function sync() {
      const n = Number(input.value);
      slide.value = String(Math.round((n - lo) / step));
      slide.setAttribute("aria-valuetext",input.value || "Empty");
      slide.hidden = !input.value || n < lo || n > hi;
    }
    slide.oninput = () => {
      input.value = String(Number((lo + Number(slide.value) * step).toPrecision(12)));
      input.dispatchEvent(new Event("input"));
    };
    input.addEventListener("input",sync);
    sync();
    wrap.append(slide);
  }
  input.oninput = () => {
    const same = input.value !== "" && Math.fround(Number(input.value)) === Math.fround(Number(c.current));
    set((c.kind === "f32" ? same : input.value === c.current) ? c.current : input.value);
  };
  input.onchange = () => input.reportValidity();
  wrap.append(input);
  node.append(wrap);
}
const changes = new Map();
const paths = new Map();
let data, controls, raw, tab = "Quick Settings", sub = "", selected, selectedNode;
const changed = id => changes.has(id);
const value = id => changes.get(id) ?? controls[id].current;
const {blocked, group: groupKey} = MenuState;
const collapsed = new Set();
const children = new Map();
// Links are navigation shortcuts only. They select no record and assign no value.
const shortcuts = {
  S028:"O051", S080:"O074", S088:"S089", S123:"S124", S142:"O007",
  S184:"S185", S194:"S195", S314:"O099"
};
function jump(page, id) {
  if (expanded && !page.rid.startsWith("S") && !page.extra) page = extraPaths.get(id) || page;
  if (id && page.ids.includes(id)) variants.set(variantKey(page),id);
  collapsed.delete(groupKey(page));
  go(page.tab,page.subtab);
  const target = Array.from($("list").children).find(n => n.dataset.rid === page.rid &&
    (!id || n.dataset.id === id));
  target?.focus();
  target?.scrollIntoView({block:"center"});
}
const path = page => [page.tab, page.subtab, page.section, page.parent].filter(Boolean).join(" / ");
const evidence = page => methods[page.evidence];
const canBuild = () => changes.size > 0;
const shortStore = file => ({"g.cod26.1.0.b":"Main","g.cod26.pm.1.0.b":"PM","g.cod26.1.0.l.b":"Local",
  "g.cod26.pm.1.0.l.b":"PM local","g.cod26.1.0.txt":"Account","g.cod26.1.0.l.txt":"Local text",
  "g.cod26.pm.1.0.l.txt":"PM local text","s.1.0.cod26.txt":"System"})[file] || file;
const stamp = c => [shortStore(c.file), c.key, c.kind].join(" · ");
function pageName(id) {
  return paths.get(id)?.find(p => !blocked(p))?.label || controls[id].name;
}
function go(next, nextSub = "") {
  tab = next;
  sub = nextSub;
  $("search").value = "";
  $("filter").selectedIndex = 0;
  render();
}
function nav() {
  $("tabs").replaceChildren();
  for (const name of Object.keys(icons)) {
    if (!developer && [trialTab,rawTab].includes(name)) continue;
    const b = button(name, () => go(name), tab === name && !$("search").value ? "active" : "");
    if (name === trialTab) {
      if (!trialPages.length) continue;
      b.classList.add("trial");
    }
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"), line = document.createElementNS(ns,"path");
    svg.setAttribute("viewBox", "0 0 24 24");
    line.setAttribute("d", icons[name]);
    svg.append(line);
    b.prepend(svg);
    if (b.classList.contains("active")) b.setAttribute("aria-current", "page");
    $("tabs").append(b);
  }
}
function showDetail(page, id, node) {
  selectedNode?.classList.remove("selected");
  node.classList.add("selected");
  selectedNode = node;
  selected = {page, id, node};
  const details = $("inspect"), c = controls[id], locked = blocked(page);
  const navigation = !page.variants && (children.has(groupKey(page)) || shortcuts[page.rid]);
  if (!developer) return accessibleDetail(details,page,id,c,navigation);
  const text = navigation ? "Menu group" : !c ? (page.variants ? "Signature missing" : "Unlinked") :
    locked ? evidence(page) : activeTrial(c) ? "Experimental" : c.access;
  const tone = locked || activeTrial(c) ? "pending" : c?.access === "EDIT" ? "edit" : c?.access === "COPY ONLY" ? "copy" : "";
  const heading = page.evidence === "raw" && c?.trial ?
    page.label.replaceAll("_"," ").replace(/([a-z])([A-Z])/g,"$1 $2") : page.label;
  details.replaceChildren(el("span","badge " + tone,text), el("h2","",heading),el("p","muted",path(page)));
  if (!c) {
    if (navigation) {
      details.append(el("p","empty",shortcuts[page.rid] ?
        "Jump to the available controls from this page." : "Expand or collapse the settings in this group."));
      return;
    }
    details.append(el("p","empty",page.variants ? "No matching record in this copy. Check its type and descriptors." :
      "This historical menu item has no linked record. It may open another page or depend on account state."));
    return;
  }
  const group = el("div","details");
  function field(parent, title, content) {
    parent.append(el("div","label",title), el("div","datum",content));
  }
  field(group,"Stored value", c.current);
  if (changed(id)) field(group,"Requested value",value(id));
  if (c.domain) field(group,"Stored domain", c.domain);
  if (c.access === "COPY ONLY" && c.donor !== null) field(group,"Donor value",c.donor);
  if (c.incoming) field(group,"Preset value",c.incoming.value);
  details.append(group);
  if (locked) details.append(el("p","muted","This link is unresolved. It cannot target an edit from this page."));
  else if (c.trial) trialDetail(details,c,id,field);
  else if (c.access === "READ ONLY") details.append(el("p","muted","No reviewed write rule for this signature."));
  else if (c.incoming) details.append(el("p","muted","Choose the imported value or keep the original."));
  else if (c.access === "COPY ONLY") details.append(el("p","muted",c.donor !== null ?
    "Choose the matching donor value or leave the original." : data.donor ?
    "No compatible different value in this donor." : "Open with a donor ZIP to compare exact matches."));
  if (page.variants > 1) details.append(el("p","muted",page.variants + " linked records. Each selection targets one store and scope."));
  if (changed(id)) details.append(button("Restore original", () => undo(id)));
  field(details, "Field · " + c.confidence, c.name);
  field(details, "Source", c.file + (c.section ? " / section " + c.section : ""));
  field(details, "Key and type", c.key + " · " + c.kind);
  field(details, "Descriptors", "A " + c.a + "    /    B " + c.b);
  field(details, "Menu evidence", evidence(page) + (page.rid ? " · " + page.rid : ""));
  for (const h of c.historical) {
    field(details,"October caption",h.caption + (h.choices.length ? " · " + h.choices.map(x => x || "?").join(" / ") : ""));
  }
  if (c.historical.length) details.append(el("p","muted","Historical labels only. Inputs use stored units and tokens."));
  if (page.evidence === "raw") {
    for (const p of paths.get(id) || []) {
      details.append(button(p.tab + " / " + p.label, () => jump(p, id)));
    }
  }
}
const live = () => data?.live?.mode === "live";
function update() {
  const kept = live() ? "Active config stays unchanged until you swap" : "Original ZIP stays unchanged";
  $("count").textContent = changes.size;
  $("reset").disabled = !canBuild();
  $("notice").textContent = (changes.size ? changes.size + " pending · " : "") + kept;
}
function undo(id) {
  changes.delete(id);
  render(true);
}
function control(page, id) {
  const c = controls[id], node = el("div","row");
  node.tabIndex = 0;
  node.dataset.id = id || "";
  node.dataset.rid = page.rid;
  const name = el("div","name",page.label);
  if (page.extra) {
    node.classList.add("additional");
    if (!developer && c?.confidence === "candidate") name.append(el("span","tentative","Candidate"));
  }
  if (page.evidence === "raw" && ["unidentified","candidate"].includes(c.confidence)) {
    name.prepend(el("span","badge pending",c.confidence),document.createTextNode(" "));
  }
  if (c?.risky) {
    const badge = el("span","badge risky","Risky");
    badge.title = Display.risky;
    name.append(document.createTextNode(" "),badge);
  }
  let context = [];
  if (page.parent) context.push(page.parent);
  if ((blocked(page) || page.evidence === "inferred") && (page.variants ||
      !(children.has(groupKey(page)) || shortcuts[page.rid]))) context.push(evidence(page));
  if (c && (page.variants > 1 || page.evidence === "raw" || page.subtab === "October menu" || blocked(page))) {
    context.push(stamp(c));
    if (page.variants > 1 && c.name !== page.label) context.push(c.name);
  }
  if (activeTrial(c)) context.push("Experimental");
  else if (c && c.access !== "EDIT") context.push(c.access === "COPY ONLY" ? "Copy only" : "Read only");
  if (!developer) {
    context = page.parent ? [page.parent] : [];
    if (page.ids.length > 1 && id !== page.ids[0]) context.push(Display.variant(page,id,controls));
    if (activeTrial(c)) context.push("Experimental");
    if (c && !blocked(page) && Display.roles[page.role]) context.push(Display.roles[page.role][0]);
  }
  if (context.length) name.append(el("div","meta",context.join(" · ")));
  if (developer && c?.trial && (tab === trialTab || enabled)) {
    node.classList.add("trialField");
    name.append(el("div","meta guide",[c.trial.basis,rangeText(c.trial)].filter(Boolean).join(" · ")));
  }
  node.append(name);
  const focus = () => showDetail(page,id,node);
  node.onclick = node.onfocusin = focus;
  node.onkeydown = e => {
    if (e.target === node && e.key === "Enter") node.querySelector("button,select,input[type=number]")?.focus();
  };
  function set(v) {
    if (v === c.current) changes.delete(id);
    else changes.set(id, v);
    node.classList.toggle("dirty",changed(id));
    for (const sibling of $("list").querySelectorAll(".row")) {
      if (sibling !== node && sibling.dataset.id === id) {
        const alias = mainPages().find(p => p.rid === sibling.dataset.rid);
        const linked = alias || raw.find(p => p.ids[0] === id);
        if (linked) sibling.replaceWith(control(linked,id).node);
      }
    }
    update();
    focus();
  }
  function select(options) {
    const input = el("select");
    for (const [token,label] of options) input.add(new Option(developer ? label : readableValue(id,token,page),token));
    input.value = value(id);
    input.onchange = () => set(input.value);
    node.append(input);
  }
  const destination = mainPages().find(p => p.rid === shortcuts[page.rid]);
  if (!page.variants && destination) {
    node.append(button("Open →", event => {event.stopPropagation(); jump(destination);}));
  } else if (!page.variants && !page.parent && children.has(groupKey(page))) {
    const group = groupKey(page), hidden = collapsed.has(group);
    const toggle = button((hidden ? "Show " : "Hide ") + children.get(group), event => {
      event.stopPropagation();
      if (hidden) collapsed.delete(group); else collapsed.add(group);
      render(true);
      $("list").querySelector('[data-rid="' + page.rid + '"]')?.focus();
    });
    toggle.setAttribute("aria-expanded", String(!hidden));
    node.append(toggle);
  } else if (!developer && (!c || blocked(page))) {
    node.append(el("span","value muted",Display.roles[page.role]?.[0] || "In game"));
  } else if (!c) node.append(el("span","value muted",page.variants ? "Unavailable" : "—"));
  else if (blocked(page) || (!activeTrial(c) && (c.access === "READ ONLY" ||
      (c.access === "COPY ONLY" && c.donor === null && !c.incoming)))) {
    if (!developer && c.kind === "bool" && !Display.booleans.has(page.rid)) {
      const b = button(readableValue(id,value(id),page),null,"switch");
      b.setAttribute("role","switch");
      b.setAttribute("aria-checked",value(id));
      b.disabled = true;
      node.append(b);
    } else node.append(el("span","value",readableValue(id,value(id),page)));
  } else if (activeTrial(c) && c.trial.choices) {
    const options = c.trial.choices.map(x => [x,x]);
    if (!c.trial.choices.includes(c.current)) options.unshift([c.current, c.current + " · original"]);
    select(options);
  } else if (activeTrial(c) && c.kind !== "bool") {
    trialNumber(node,c,id,set);
    if (c.donor != null) node.append(button("Donor", () => {set(c.donor); render(true);}));
  } else if (c.access === "COPY ONLY") {
    const options = [[c.current,c.current]];
    if (c.donor != null) options.push([c.donor,"Donor · " + c.donor]);
    if (c.incoming && c.incoming.value !== c.donor) options.push([c.incoming.value,"Preset · " + c.incoming.value]);
    select(options);
  } else if (!developer && c.kind === "bool" && Display.booleans.has(page.rid)) {
    select([["false"],["true"]]);
  } else if (c.kind === "bool") {
    const b = button("", () => {set(value(id) === "true" ? "false" : "true"); paint();}, "switch");
    b.setAttribute("role","switch");
    function paint() {
      b.setAttribute("aria-checked",value(id));
      b.textContent = value(id) === "true" ? "On" : "Off";
    }
    paint();
    node.append(b);
  } else if (["enum","string","text"].includes(c.kind)) {
    const options = c.domain.slice(7).split(", ").map(t => [t,t]);
    if (!options.some(pair => pair[0] === c.current)) options.unshift([c.current, c.current]);
    select(options);
  } else if (!developer && Display.choices(page)) {
    const options = Object.keys(Display.choices(page)).map(t => [t,t]);
    if (!options.some(pair => pair[0] === c.current)) options.unshift([c.current, c.current]);
    select(options);
  } else {
    const wrap = el("div","number"), input = el("input"), slide = el("input");
    input.type = "number";
    slide.type = "range";
    const factor = developer ? 1 : Display.scale(page,c);
    const toUI = v => developer ? v : Display.number(Number(v)*factor);
    const [lo,hi] = (!developer && Display.bounds(page)) || c.domain.split(" to ").map(toUI);
    for (const part of [input,slide]) {
      part.min = lo;
      part.max = hi;
      part.step = c.kind === "i32" ? "1" : "any";
      part.value = value(id) === "" ? "" : toUI(value(id));
    }
    const places = c.file.endsWith(".txt") ? (c.current.split(".")[1] || "").length : 8;
    function storeInput() {
      const n = Number(input.value) / factor;
      const same = c.kind === "f32" && !c.file.endsWith(".txt") ?
        Math.fround(n) === Math.fround(Number(c.current)) : n === Number(c.current);
      set(input.value === "" ? "" : same ? c.current : factor === 1 ? input.value : Display.number(n));
    }
    slide.oninput = () => {
      const decimals = developer ? places : Math.min(places, factor === 100 ? 0 : 2);
      input.value = String(Number(Number(slide.value).toFixed(decimals)));
      storeInput();
    };
    input.oninput = () => {
      if (input.value !== "") slide.value = input.value;
      storeInput();
    };
    input.required = true;
    input.onchange = () => input.reportValidity();
    wrap.append(slide,input);
    node.append(wrap);
  }
  for (const input of node.querySelectorAll("select,input,button")) {
    input.setAttribute("aria-label",page.label + (developer && page.variants > 1 && c ? " " + stamp(c) : ""));
  }
  node.classList.toggle("dirty", changed(id));
  return {node, focus};
}
function matches(page, id) {
  const c = controls[id], locked = blocked(page);
  const unresolved = locked || !c || ["candidate","unidentified"].includes(c.confidence);
  return [true,!locked && (activeTrial(c) || c?.access === "EDIT"),
    !locked && !activeTrial(c) && c?.access === "COPY ONLY",!locked && c?.donor != null,
    !locked && !activeTrial(c) && c?.access === "READ ONLY",unresolved][$("filter").selectedIndex];
}
function render(keep = false) {
  const query = $("search").value.trim().toLowerCase(), list = $("list");
  const scroll = list.scrollTop, prev = selected;
  nav();
  const onTrial = tab === trialTab && !query;
  $("trialBar").hidden = !onTrial;
  $("enableTrials").hidden = enabled;
  $("experimental").checked = enabled;
  $("trialTitle").textContent = trialPages.length + " matching fields · " + (enabled ? "Trial edits enabled" : "Preview");
  $("trialHelp").textContent = "Use stored units. Ranges are estimates. Game acceptance is untested.";
  currentPages = MenuState.visible(data.pages,data.extras,developer,expanded)
    .filter(p => developer || expanded || p.role !== "offmenu");
  const visible = mainPages();
  const pages = tab === trialTab ? trialPages : tab === rawTab ? raw : visible.filter(p => p.tab === tab);
  const subs = [...new Set(pages.map(p => p.subtab))];
  if (!subs.includes(sub)) sub = subs[0];
  $("title").textContent = query ? "Search results" : tab;
  $("subs").replaceChildren();
  if (!query && subs.length > 1) for (const t of subs) {
    $("subs").append(button(t || "General", () => {sub=t; render();}, t === sub ? "active" : ""));
  }
  list.replaceChildren();
  let group, first, preferred;
  const jumpMenu = $("jumpSection"), headings = [];
  jumpMenu.replaceChildren(new Option("Jump to section",""));
  const results = query ? MenuState.search(query,visible,developer ? raw : []) : [];
  for (const page of query ? results : pages) {
    if (!query && page.subtab !== sub) continue;
    if (!query && page.parent && collapsed.has(groupKey(page)) && !$("filter").selectedIndex) continue;
    for (const id of page.ids.length ? (developer ? page.ids : [picked(page)]) : [null]) {

      if (!matches(page, id)) continue;
      const heading = query ? path(page) : page.section;
      if (group !== heading) {
        group = heading;
        const section = el("h3","group",group || "Settings");
        list.append(section);
        if (!query && expanded) {
          jumpMenu.add(new Option(group || "Settings", String(headings.length)));
          headings.push(section);
        }
      }
      const row = control(page, id);
      list.append(row.node);
      first ||= row.focus;
      if (keep && prev?.id === id && prev.page === page) preferred = row.focus;
    }
  }
  jumpMenu.hidden = headings.length < 4;
  jumpMenu.onchange = () => {
    if (jumpMenu.value === "") return;
    const target = headings[Number(jumpMenu.value)];
    target.nextElementSibling?.focus({preventScroll:true});
    list.scrollTop = target.offsetTop - list.offsetTop - 14;
    jumpMenu.value = "";
  };
  if (first) (preferred || first)();
  else {
    selected = null;
    $("inspect").replaceChildren();
    list.append(el("p","empty","No matching settings. Try another filter or search."));
  }
  list.scrollTop = keep ? scroll : 0;
  update();
}
function modal(title, message, buttons = []) {
  $("dialogTitle").textContent = title;
  $("message").textContent = message;
  $("changes").replaceChildren();
  $("actions").replaceChildren(...buttons);
  if (!$("dialog").open) $("dialog").showModal();
}
function showChange(id, before, after, removable) {
  const row = el("div","change"), label = el("div","",showName(id));
  const c = controls[id];
  if (developer && c.trial && after !== c.donor) {
    label.replaceChildren(document.createTextNode(c.name));
    label.append(el("div","meta pending","Experimental · " + c.trial.basis +
      (c.confidence === "candidate" ? " · candidate name" : "")));
  }
  const p = place(id);
  const context = developer ? stamp(c) : [p?.tab,p?.subtab,p?.extra && p.section,
    p?.extra && c.confidence === "candidate" && "Candidate",p?.ids.length > 1 && Display.variant(p,id,controls),
    c.trial && after !== c.donor && "Experimental"].filter(Boolean).join(" · ");
  if (context) label.append(el("div","meta",context));
  row.append(label,el("span","value",readableValue(id,before) + " → " + readableValue(id,after)));
  if (removable) row.append(button("Undo", () => {undo(id); review();}));
  $("changes").append(row);
  return row;
}
function review() {
  const hasTrial = [...changes].some(([id,v]) => controls[id].trial && v !== controls[id].donor);
  modal("Review changes", hasTrial ?
    "Includes experimental edits. Game acceptance is untested." : changes.size ?
    "Check your changes before generating a private copy. Your original settings stay unchanged." :
    "Generate a copy of your current settings without any changes.",
    [button("Generate config",build,"primary")]);
  for (const [id, next] of changes) showChange(id,controls[id].current,next,true);
}
let flow = MenuState.flow(), generation = 0, panelStatus, verifyButton, swapGauge;
const wait = ms => new Promise(done => setTimeout(done, ms));
async function api(path, body, fallback = "The editor did not respond.") {
  const response = await fetch(path, body === undefined ? {cache:"no-store"} :
    {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(Error(answer.error || fallback), {status:response.status});
  return answer;
}
function send(event) {
  const prev = flow;
  flow = MenuState.next(flow, event);
  if (flow !== prev) paint(prev);
}
// Polls until the job leaves "running". A newer poll silently ends older ones.
async function follow(id) {
  const mine = ++generation;
  send({type:"started", id});
  for (let misses = 0; mine === generation;) {
    let job;
    try {
      job = await api("job/" + encodeURIComponent(id));
      misses = 0;
    } catch (error) {
      if (error.status || ++misses > 20) throw error;
      await wait(150);
      continue;
    }
    if (mine !== generation) break;
    send({type:"job", job:{...job, id:job.id ?? id}});
    if (job.status !== "running") return job;
    await wait(150);
  }
  return null;
}
async function retrieve(request) {
  try {
    const answer = await request();
    if (answer.job != null && (await follow(answer.job))?.status !== "done") return;
    for (let tries = 0;; tries++) {
      try {
        load(await api("state", undefined, "Open the local address printed by the editor."));
        break;
      } catch (error) {
        if (error.status !== 409 || tries > 400) throw error;
        await wait(150);
      }
    }
    send({type:"loaded"});
  } catch (error) {
    send({type:"failed", error:error.message});
  }
}
function gauge(node, job, fallback) {
  const bar = node.querySelector("progress"), [label, count] = node.querySelectorAll(".gaugeText span");
  const total = Number(job?.total) || 0;
  if (total > 0) bar.value = MenuState.percent(job);
  else bar.removeAttribute("value");
  bar.setAttribute("aria-label", fallback);
  label.textContent = job?.label || fallback;
  count.textContent = total > 0 ? Math.max(0, Math.min(Number(job.step) || 0, total)) + " / " + total : "";
}
function facts(rows) {
  const box = el("div","facts");
  for (const [title, text] of rows) if (text) box.append(el("div","label",title), el("div","datum path",text));
  return box;
}
async function build() {
  send({type:"build"});
  modal("Generating config", "Creating and verifying a private copy of your settings…");
  try {
    const request = changes.size ? MenuState.request(controls,changes,enabled) : {original:true};
    const answer = await api("build", request, "The config could not be verified.");
    send({type:"built", panel:MenuState.panel(answer, data.live)});
  } catch (error) {
    send({type:"failed", error:error.message});
    let message = error.message;
    if (!developer) {
      for (const id of changes.keys()) {
        message = message.replaceAll(id,showName(id)).replaceAll(controls[id].key,showName(id));
      }
    }
    modal("Build incomplete",message,[button("Review changes",review)]);
  }
}
function swapPanel(p) {
  const swap = button("Swap", () => swapConfig(p), "primary");
  swap.disabled = !p.can_swap;
  verifyButton = button("Verify generated config", () => verifyConfig(p));
  const download = button("Download config",() => downloadConfig(p.trial,download),live() ? "" : "primary");
  modal("Config ready", "Your private config has been verified. " +
    (p.can_swap ? "Swap archives the active players folder, installs the generated one and checks every file." :
      "Changes stay in your draft. Game acceptance is untested."),
    [button("Back to settings", () => send({type:"back"}), "quiet"),
      download, ...(p.players ? [button("Open folder", () => viewConfig(p))] : []), verifyButton,
      ...(live() && p.changes.length ? [swap] : [])]);
  if (developer) $("changes").append(facts([["Trial", p.trial], ["Generated players folder", p.players],
    ["Change log", p.changes_txt], ["Active players folder", p.live]]));
  if (developer && p.game_flags > 0) {
    $("changes").append(el("p","muted footnote", p.game_flags + " game-written flag" +
      (p.game_flags === 1 ? "" : "s") + " will be noted in CHANGES.txt"));
  }
  if (p.reason && live()) $("changes").append(el("p","panelNote pending", p.reason));
  panelStatus = el("p","status");
  panelStatus.setAttribute("role","status");
  $("changes").append(panelStatus, el("div","label",
    p.changes.length + (p.changes.length === 1 ? " change" : " changes") + (developer ? " · " + p.stores + " stores checked" : "")));
  for (const item of p.changes) showChange(item.id,item.before,item.stored,false);
  verifyButton.focus();
}
async function viewConfig(p) {
  send({type:"view"});
  try {
    await api("open", {trial:p.trial});
    send({type:"opened"});
  } catch (error) {
    send({type:"opened", error:error.message});
  }
}
async function verifyConfig(p) {
  send({type:"verify"});
  try {
    await follow((await api("verify", {trial:p.trial})).job);
  } catch (error) {
    send({type:"failed", error:error.message});
  }
}
async function swapConfig(p) {
  send({type:"swap"});
  try {
    await follow((await api("swap", {trial:p.trial})).job);
  } catch (error) {
    send({type:"failed", error:error.message});
  }
}
function swapped(result) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns,"svg");
  svg.setAttribute("viewBox","0 0 64 64");
  svg.setAttribute("aria-hidden","true");
  for (const [tag, attrs] of [["circle",{cx:32,cy:32,r:29}],["path",{d:"M19 33.5 28 42.5 45.5 23"}]]) {
    const part = document.createElementNS(ns,tag);
    for (const [k, v] of Object.entries({...attrs,pathLength:1})) part.setAttribute(k,v);
    svg.append(part);
  }
  $("hero").replaceChildren(svg);
  const back = button("Back to settings", backToSettings, "primary");
  modal("Config swapped successfully", "The generated config is now active. The previous one is archived; " +
    "moving it back restores it.", [button("Close app", closeApp), back]);
  $("changes").append(facts([["Archive", result.archive], ["Change log", result.changes_txt],
    ["Active players folder", result.players]]));
  back.focus();
}
function backToSettings() {
  send({type:"back"});
  retrieve(() => api("reload", {}));
}
async function closeApp() {
  send({type:"close"});
  let note = null;
  try {
    await api("shutdown", {});
  } catch (error) {
    // A dropped connection means the server already stopped.
    if (error.status) note = "The editor did not confirm it stopped: " + error.message +
      " Close its console window to stop it.";
  }
  changes.clear();
  send({type:"stopped", note});
  window.close();
}
const bootViews = ["loading","choose","error","closed"];
function paintBoot(s, prev) {
  const shown = bootViews.includes(s.view);
  $("boot").hidden = !shown;
  for (const node of document.body.children) node.inert = shown && node !== $("boot");
  if (!shown) return;
  if ($("dialog").open) $("dialog").close();
  $("bootTitle").textContent = {loading:"Retrieving current settings", choose:"Choose an account",
    error:"Settings not retrieved", closed:s.stopped ? "Editor stopped" : "Stopping the editor"}[s.view];
  $("bootGauge").hidden = s.view !== "loading";
  if (s.view === "loading") gauge($("bootGauge"), s.job, "Starting…");
  if (s.view === prev.view && s.view !== "closed") return;
  const body = $("bootBody"), actions = $("bootActions");
  body.replaceChildren();
  actions.replaceChildren();
  if (s.view === "choose") {
    body.append(el("p","muted","More than one account has COD26 settings. Most recently played first."));
    const list = el("div","choices"), current = data?.live?.accounts?.find(a => a.selected)?.id;
    for (const choice of s.choices) {
      const pick = button(MenuState.accountName(choice.label, choice.id), () => {
        send({type:"account"});
        retrieve(() => api("account", {id:choice.id}));
      });
      if (current != null && String(choice.id) === String(current)) pick.append(el("span","meta","Current"));
      list.append(pick);
    }
    body.append(list);
  } else if (s.view === "error") {
    body.append(el("p","status bad",s.error));
    actions.append(button("Close app", closeApp, "quiet"), button("Retry", () => {
      send({type:"retry"});
      retrieve(() => api("reload", {}));
    }, "primary"));
  } else if (s.view === "closed") {
    body.append(el("p","muted",s.stopped ? s.note || "The editor has stopped. You can close this tab." :
      "Stopping the editor…"));
  }
  (body.querySelector("button") || actions.querySelector(".primary") || $("boot").firstElementChild).focus();
}
function paintLayer(s, prev) {
  const on = s.view === "verifying", r = s.report;
  $("layer").hidden = !on;
  for (const node of $("dialog").children) node.inert = on && node !== $("layer");
  if (!on) return;
  $("layerTitle").textContent = !r ? "Verifying generated config" : r.error ? "Verification could not finish" :
    r.ok ? "Verification passed" : "Verification failed";
  $("layerGauge").hidden = !!r;
  if (!r) {
    gauge($("layerGauge"), s.job, "Starting verification…");
    if (prev.view !== "verifying") {
      $("layerBody").replaceChildren();
      $("layerActions").replaceChildren();
      $("layer").firstElementChild.focus();
    }
    return;
  }
  if (prev.report === r) return;
  const checks = r.checks || [], passed = checks.filter(c => c.ok).length;
  $("layerBody").replaceChildren(el("p", r.ok && !r.error ? "status ok" : "status bad", r.error ||
    passed + " of " + checks.length + " checks passed" + (r.ok ? ". Nothing was changed." : ".")));
  for (const c of checks) {
    const row = el("div","check"), text = el("div","",c.label);
    if (c.detail) text.append(el("div","meta",c.detail));
    row.append(el("span","badge " + (c.ok ? "edit" : "bad"), c.ok ? "Pass" : "Fail"), text);
    $("layerBody").append(row);
  }
  const close = button("Close", () => send({type:"close"}), "primary");
  $("layerActions").replaceChildren(close);
  close.focus();
}
function paint(prev) {
  const s = flow, view = s.view, entered = view !== prev.view, panelViews = ["swapPanel","verifying"];
  paintBoot(s, prev);
  $("close").hidden = MenuState.busy(s) || view === "swapped";
  $("dialog").classList.toggle("done", view === "swapped");
  $("hero").hidden = view !== "swapped";
  if (view === "swapPanel" && (!panelViews.includes(prev.view) || prev.panel !== s.panel)) swapPanel(s.panel);
  if (panelViews.includes(view) && panelStatus) {
    panelStatus.textContent = s.notice?.text || "";
    panelStatus.className = "status " + (s.notice?.tone || "");
  }
  if (view === "swapping") {
    if (entered) {
      modal("Swapping config", "Keep the game closed until this finishes. Any failure restores the previous config.");
      swapGauge = $("bootGauge").cloneNode(true);
      swapGauge.removeAttribute("id");
      swapGauge.hidden = false;
      $("changes").append(swapGauge);
    }
    gauge(swapGauge, s.job, "Starting swap…");
  }
  if (view === "swapped" && entered) swapped(s.result);
  if (view === "confirmSwitch" && entered) {
    const keep = button("Cancel", () => send({type:"cancel"}));
    modal("Switch account?", MenuState.switchPrompt(changes.size) + ". The account list opens next.",
      [keep, button("Switch account", () => {
        send({type:"confirm"});
        retrieve(() => api("switch", {}));
      }, "primary")]);
    keep.focus();
  }
  if (view === "editing" && [...panelViews,"confirmSwitch"].includes(prev.view) && $("dialog").open) $("dialog").close();
  paintLayer(s, prev);
  if (view === "swapPanel" && prev.view === "verifying") verifyButton.focus();
}
function load(next) {
  data = next;
  controls = data.controls;
  variants.clear();
  extraPaths.clear();
  for (const p of data.extras) for (const id of p.ids) extraPaths.set(id,p);
  enabled = false;
  changes.clear();
  paths.clear();
  children.clear();
  collapsed.clear();
  selected = selectedNode = null;
  for (const p of data.pages) {
    if (p.parent) children.set(groupKey(p), (children.get(groupKey(p)) || 0) + 1);
  }
  for (const p of data.pages) for (const id of p.ids) {
    if (!paths.has(id)) paths.set(id,[]);
    paths.get(id).push(p);
  }
  raw = Object.entries(controls).map(([id,c]) => {
    const aliases = paths.get(id) || [];
    return {rid:"",tab:rawTab,subtab:"",section:shortStore(c.file),ids:[id],variants:1,
      parent:"",evidence:"raw",label:c.name,terms:[id,c.name,...aliases.map(p=>p.label),
        ...c.historical.map(h=>h.caption)].join(" ").toLowerCase()};
  });
  const trialInfo = p => controls[p.ids[0]].trial;
  trialPages = raw.filter(trialInfo).sort((a,b) => trialInfo(a).rank - trialInfo(b).rank)
    .map(p => ({...p,tab:trialTab,section:trialInfo(p).group}));
  if (tab === trialTab && !trialPages.length) tab = "Quick Settings";
  const counts = data.counts;
  $("scope").replaceChildren(el("strong","",raw.length.toLocaleString("en-US") + " assignments"),
    document.createTextNode(counts.EDIT + " editable · " + counts["COPY ONLY"] + " copy only"),
    el("div","",data.donor ? data.alternatives + " donor alternatives" : "No donor loaded"));
  const who = MenuState.account(data.live);
  $("workspace").textContent = live() ? "Live settings" : "Offline workspace";
  $("account").hidden = !who.label;
  $("accountLabel").textContent = $("accountLabel").title = who.label;
  $("switch").hidden = !who.canSwitch;
  for (const id of ["backup","share"]) {
    $(id).disabled = !live();
    $(id).title = live() ? "" : "Available when the editor opens your live settings";
  }
  if (trialPages.length) $("scope").append(el("div","pending",trialPages.length + " experimental options"));
  render();
}
function start() {
  $("backup").onclick = backupDialog;
  $("share").onclick = shareDialog;
  $("import").onclick = importDialog;
  $("experimental").onchange = () => {
    if ($("experimental").checked) confirmExperimental(); else disableExperimental();
  };
  $("hiddenSettings").onchange = () => {
    expanded = $("hiddenSettings").checked;
    if (sub === "October menu") sub = "";
    render(true);
  };
  $("dev").onchange = () => {
    developer = $("dev").checked;
    $("scope").hidden = $("filter").hidden = !developer;
    $("filter").selectedIndex = 0;
    $("search").placeholder = developer ? "Search settings or field IDs" : "Search settings";
    if (!developer && [rawTab,trialTab].includes(tab)) tab = "Quick Settings";
    render(true);
  };
  $("enableTrials").onclick = () => {
    enabled = true;
    $("filter").selectedIndex = 0;
    render(true);
    selected?.node.focus({preventScroll:true});
  };
  $("search").oninput = () => render();
  $("filter").onchange = () => render();
  $("review").onclick = review;
  $("switch").onclick = () => {
    send({type:"switch", drafts:changes.size});
    if (flow.view === "loading") retrieve(() => api("switch", {}));
  };
  $("close").onclick = () => $("dialog").close();
  $("build").onclick = review;
  $("reset").onclick = () => modal("Discard changes?", "Restore every draft value from the " +
    (live() ? "retrieved settings." : "original ZIP."),
    [button("Cancel",()=> $("dialog").close()), button("Discard all",()=>{
      changes.clear();
      for (const c of Object.values(controls)) delete c.incoming;
      render(true); $("dialog").close();
    },"primary")]);
  // Escape must not dismiss a running job or the swap result. Chrome may ignore preventDefault on
  // cancel without a fresh user gesture, so Escape is stopped at keydown and close reopens as a fallback.
  const locked = () => MenuState.busy(flow) || ["verifying","swapped"].includes(flow.view);
  $("dialog").addEventListener("cancel", e => {
    if (locked()) e.preventDefault();
  });
  $("dialog").addEventListener("close", () => {
    $("experimental").checked = enabled;
    if (["building","verifying","swapping","swapped"].includes(flow.view)) $("dialog").showModal();
    else if (flow.view === "swapPanel") send({type:"back"});
    else if (flow.view === "confirmSwitch") send({type:"cancel"});
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && locked()) {
      e.preventDefault();
      if (flow.view === "verifying") send({type:"close"});
    }
    if (e.key === "/" && !e.target.matches("input,select") && !$("dialog").open && $("boot").hidden) {
      e.preventDefault(); $("search").focus();
    }
  }, true);
  window.addEventListener("beforeunload", e => {
    if (changes.size || flow.view === "swapping") {e.preventDefault(); e.returnValue = true;}
  });
  paint({});
  retrieve(() => api("startup").catch(error => {
    if (error.status === 404) return {};
    throw error;
  }));
}
start();
