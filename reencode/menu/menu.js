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
  "menu-id":"Menu ID", name:"Name match", inferred:"Inferred link", registry:"Game registry",
  profile:"Profile name", shared:"Shared declaration", candidate:"Candidate link", none:"Unlinked", raw:"Exact record"
};
const rawTab = "All records", trialTab = "Experimental";
let enabled = false, developer = false, pins = [], pinSaves = Promise.resolve();
const starIcon = "M12 3.4 14.5 9l6 .5-4.6 4 1.4 5.9L12 16.6 6.7 19.4 8.1 13.5 3.5 9.5l6-.5Z";
let stars = {added:[], removed:[], seeds:[]}, quickIds = [];
const variants = new Map();
let expanded = false, currentPages = [], allPages = [];
const extraPaths = new Map();
const mainPages = () => currentPages;
const variantKey = p => p.ids.join("|");
const picked = p => variants.get(variantKey(p)) || p.pin || p.ids[0];
const place = id => mainPages().find(p => p.tab !== "Quick Settings" && !blocked(p) && p.ids.includes(id)) || paths.get(id)?.find(p => p.rid.startsWith("S") && !blocked(p) && p.tab !== "Quick Settings") ||
  paths.get(id)?.find(p => p.rid.startsWith("S") && !blocked(p)) || extraPaths.get(id) ||
  paths.get(id)?.find(p => !blocked(p));
const readableValue = (id, v, p = place(id)) => developer ? v : Display.format(p || {rid:""},controls[id],v);
const showName = id => developer ? pageName(id) : place(id)?.label ||
  (unidentified.has(id) ? "Unidentified setting " + unidentified.get(id) : Display.readable(controls[id].name));
// Tags show in the details panel, the filters and, with Developer details, on rows.
function fitTags(line) {
  if (!line?.clientWidth) return;
  const more = line.querySelector(".tagMore");
  more?.remove();
  const tags = [...line.querySelectorAll(".tag")];
  for (const node of tags) node.hidden = false;
  if (line.scrollWidth <= line.clientWidth) return;
  const extra = el("span","tag tagMore","+0");
  line.append(extra);
  let hidden = 0;
  for (let i = tags.length - 1; i >= 0 && line.scrollWidth > line.clientWidth; i--) {
    tags[i].hidden = true;
    extra.textContent = "+" + (++hidden);
  }
}
function fitRowTags() {
  for (const line of $("list").querySelectorAll(".tags")) fitTags(line);
}
function tag(name) {
  const {label, color, meaning} = MenuState.TAGS[name], node = el("span","tag",label);
  node.style.setProperty("--tag",color);
  node.title = meaning;
  return node;
}
// A bare record takes its placement tags from its menu row, so every view of a setting agrees.
const tagNames = (page, id) => MenuState.tagsOf(page.evidence === "raw" && place(id) || page, controls[id], controls);
function tagNotes(names) {
  const list = el("div","tagNotes");
  for (const name of names) list.append(tag(name), el("span","muted",MenuState.TAGS[name].meaning));
  return list;
}
// The one Developer details layout, used by the details panel and the review dialog.
function developerDetails(page, id, draft = changed(id) ? value(id) : null) {
  const c = controls[id], names = tagNames(page,id), list = el("dl","devDetails");
  const links = (id ? paths.get(id) || [] : page.rid ? [page] : []).map(p => p.rid + " (" + evidence(p) + ")");
  for (const [name, text] of Display.developerFields({c, draft, links, store:c && shortStore(c.file),
    tags:names.map(n => MenuState.TAGS[n].label)})) {
    const cell = el("dd",text === Display.NONE ? "none" : "",text);
    if (name === "Tags" && names.length) cell.replaceChildren(...names.map(tag));
    list.append(el("dt","",name), cell);
  }
  return list;
}
function renderInspector(details, {page, id, c, locked, navigation, developer: dev}) {
  const crumb = [page.subtab, page.section, page.parent].filter(Boolean).join(" / ");
  // Notes that name a record or menu ID are for Developer details.
  const note = dev || !/\b[SO]\d{3}\b|[0-9A-F]{8}/.test(page.note || "") ? page.note : "";
  details.replaceChildren(el("div","eyebrow",page.tab), el("h2","",page.label), el("p","muted",crumb));
  if (dev) details.append(developerDetails(page, id));
  else {
    // An unresolved link says nothing about the setting, so only the row's own tags apply.
    const names = locked ? MenuState.tagsOf(page, null, controls) : tagNames(page, id);
    if (names.length) details.append(tagNotes(names));
  }
  if (page.extra) details.append(el("p","muted footnote","Additional setting · Suggested location"));
  if (!c || (!dev && locked)) {
    const shortcut = mainPages().find(p => p.rid === shortcuts[page.rid]) || data.extras.find(p => p.rid === shortcuts[page.rid]);
    if (!dev && shortcut && !mainPages().includes(shortcut) && !expanded) {
      details.append(button("Show related settings", () => {
        $("hiddenSettings").checked = expanded = true;
        jump(shortcut);
      }));
      return;
    }
    if (dev && navigation && !c) {
      details.append(el("p","empty",shortcuts[page.rid] ?
        "Jump to the available controls from this page." : "This heading names a group. Its settings are listed separately."));
      return;
    }
    if (dev && !c) {
      details.append(el("p","empty",page.variants ? "No matching record in this copy. Check its type and descriptors." :
        "This historical menu item has no linked record. It may open another page or depend on account state."));
      return;
    }
    const groupHint = !navigation ? "" : shortcuts[page.rid] ? "Open this group to see its settings." :
      "This heading names a group. Its settings are listed separately.";
    details.append(el("p","empty",note || groupHint ||
      Display.roles[page.role]?.[1] || "This option is available in the game only."));
    return;
  }
  const block = el("div","details" + (dev ? "" : " simple"));
  function line(label, text) {
    const row = el("div","detailLine");
    row.append(el("span","muted",label), el("strong","",text));
    block.append(row);
  }
  function field(parent, title, content) {
    parent.append(el("div","label",title), el("div","datum",content));
  }
  if (dev) {
    if (c.access === "COPY ONLY" && c.donor !== null) field(block, "Donor value", c.donor);
    if (c.incoming) field(block, "Preset value", c.incoming.value);
  } else {
    line("Saved", readableValue(id, c.current, page));
    if (changed(id)) line("Pending", readableValue(id, value(id), page));
    if (Display.bounds(page)) line("Range", Display.bounds(page).join(" – "));
    else if (!Display.choices(page) && c.domain.includes(" to ") && !c.domain.startsWith("one of ")) {
      line("Range", c.domain.split(" to ").map(v => readableValue(id, v, page)).join(" – "));
    }
  }
  if (block.children.length) details.append(block);
  if (dev && locked) details.append(el("p","muted","This link is unresolved. It cannot target an edit from this page."));
  if (dev) {
    if (c.trial && (!c.trial.supplement || enabled)) trialDetail(details, c, id, field);
    else if (c.access === "READ ONLY") details.append(el("p","muted","No reviewed write rule for this signature."));
    else if (c.incoming) details.append(el("p","muted","Choose the imported value or keep the original."));
    else if (c.access === "COPY ONLY") details.append(el("p","muted",c.donor !== null ?
      "Choose the matching donor value or leave the original." : data.donor ?
      "No compatible different value in this donor." : "Open with a donor ZIP to compare exact matches."));
    if (page.variants > 1) details.append(el("p","muted",page.variants + " linked records. Each selection targets one store and scope."));
  }
  if (!(activeTrial(c) && page.role === "pending") && (note || Display.roles[page.role])) {
    details.append(el("p","muted footnote",note || Display.roles[page.role][1]));
  }
  if (page.ids.length > 1) {
    const picker = el("select");
    picker.setAttribute("aria-label","Saved version");
    for (const sid of page.ids) picker.add(new Option(Display.variant(page, sid, controls) +
      " · " + readableValue(sid, value(sid), page) + (changed(sid) ? " *" : ""), sid));
    picker.value = id;
    picker.onchange = () => {
      variants.set(variantKey(page), picker.value);
      selected.id = picker.value;
      render(true);
      $("inspect").querySelector("select")?.focus({preventScroll:true});
    };
    details.append(el("div","label","Saved version"), picker,
      el("p","muted footnote","Each version keeps its own value. Changes apply only to the one selected."));
  }
  const extraChoices = c.trial?.supplement && c.trial.choices.map(v => readableValue(id, v, page)).join(", ");
  if (extraChoices) {
    details.append(el("p",(enabled ? "pending" : "muted") + " footnote", enabled ?
      "Experimental choices: " + extraChoices + ". The game may reject them." :
      "Needs Experimental edits: " + extraChoices + "."));
    if (!enabled) details.append(button("Enable experimental edits", confirmExperimental));
  } else if (c.trial && enabled && !dev) details.append(el("p","pending footnote","Experimental edit · " + c.trial.note));
  else if (c.trial && !dev) {
    details.append(el("p","muted footnote","This control requires experimental editing. The game may reset changes."));
    details.append(button("Enable experimental edits", confirmExperimental));
  } else if (dev && c.access === "COPY ONLY" && c.portable) {
    details.append(el("p","muted footnote", c.incoming || c.donor != null ?
      "Choose the original or a saved value." : "Import a backup or shared players folder to use a saved value for this setting."));
  }
  if (c.local) details.append(el("p","muted footnote", MenuState.localNote(c)));
  if (changed(id)) details.append(button(dev ? "Restore original" : "Undo change", () => undo(id)));
  for (const p of paths.get(id) || []) {
    if (p !== page && p.rid.startsWith("S") && !blocked(p) && p.tab !== page.tab) {
      details.append(button((dev ? p.tab + " / " + p.label : "Go to " + p.tab), () => jump(p, id), dev ? "" : "jump"));
    }
  }
  if (dev) {
    for (const h of c.historical) {
      field(details, "Registry caption", h.caption + (h.choices.length ? " · " + h.choices.map(x => x || "?").join(" / ") : ""));
    }
    if (c.historical.length) details.append(el("p","muted","Historical labels only. Inputs use stored units and tokens."));
    if (page.evidence === "raw") {
      for (const p of paths.get(id) || []) details.append(button(p.tab + " / " + p.label, () => jump(p, id)));
    }
  }
}
const activeTrial = c => enabled && c?.trial;
const needsTrial = (id,v) => {
  if (!controls[id]?.trial) return false;
  try { MenuState.request(controls,new Map([[id,v]]),false); return false; } catch { return true; }
};
function confirmExperimental() {
  modal("Enable experimental edits?", "This unlocks experimental controls for this session. The game may reject these values. Share includes supported experimental values. The recipient chooses whether to import them.", [
    button("Cancel", () => $("dialog").close()), button("Enable", () => {
      enabled = true;
      $("dialog").close();
      render(true);
    },"primary")]);
}
// Pending edits that only exist because experimental editing is on.
function experimentalDrafts() {
  return [...changes].filter(([id,v]) => needsTrial(id,v)).map(([id]) => id);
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
const {fmt, rangeText} = Display;
function trialDetail(details, c, id, field) {
  const t = c.trial;
  details.append(el("p","muted footnote",t.note));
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
  if (!enabled) {
    const dest = place(id);
    details.append(button(dest ? "Show in menu" : "Enable experimental edits", () => {
      if (dest) {
        if (!expanded) {
          $("hiddenSettings").checked = expanded = true;
          render(true);
        }
        jump(dest, id);
      } else confirmExperimental();
    }));
  }
}
function trialNumber(node, c, id, set) {
  const t = c.trial, wrap = el("div","number"), input = el("input");
  input.type = "number";
  input.step = c.kind === "f32" ? "any" : "1";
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
const paths = new Map(), unidentified = new Map();
let data, controls, raw, tab = "Quick Settings", sub = "", selected, selectedNode;
const changed = id => changes.has(id);
const value = id => changes.get(id) ?? controls[id].current;
const {blocked, group: groupKey, createFilters, cloneFilters, toggleFilter, toggleCategory,
  dropTechnicalFilters, clearFilters: emptyFilters,
  activeFilterCount, filterChipLabel, FILTER_LABELS, searchContext, composeRows, normalFilterOptions,
  developerFilterOptions, isAdvancedRow, isChildOf, subtabHasAdvanced, isGroupHeading, hiddenBySectionView,
  sectionChrome, subsRowHidden, withAdvancedEntries, advancedViewOf, homeSection} = MenuState;
let filterState = createFilters(), filterPanelOpen = false, hiddenMatches = 0;
let children = new Map(), sectionView = "main", sectionTabsActive = false, openedEntry = "";
// Links are navigation shortcuts only. They select no record and assign no value.
const shortcuts = {
  S028:"O051", S080:"O074", S088:"S089", S123:"S128", S142:"O007", "S160-more":"S162",
  "S051-more":"S053", "S066-vehicle":"S068", "S224-more":"S217",
  "O235-config":"O236", "S328-advancedmotion":"O200",
  S184:"S185", S194:"S195", S314:"O099",
  "KB-movement-more":"KB-move-sprint", "KB-combat-more":"KB-weapon-previous-weapon",
  "KB-vehicle-more":"KB-ground-move-move-forward","KB-overlay-more":"KB-backpack-drop",
  "KB-ping-more":"KB-spectate-down","KB-menu-more":"KB-shortcuts-dismiss-menus"
};
function jump(page, id) {
  const find = () => {
    const home = expanded && !page.rid.startsWith("S") && !page.extra && extraPaths.get(id) || page;
    return mainPages().find(p => p.tab === home.tab && p.rid === home.rid && (!id || p.ids.includes(id))) ||
      (id && mainPages().find(p => p.tab === home.tab && p.ids.includes(id)));
  };
  let target = find();
  // A link to a hidden row turns Hidden settings on rather than landing somewhere else.
  if (!target && !expanded) {
    expanded = true;
    render();
    target = find();
    if (!target) expanded = false;
    $("hiddenSettings").checked = expanded;
  }
  page = target || page;
  if (id && page.ids.includes(id)) variants.set(variantKey(page),id);
  sectionView = advancedViewOf(page) || "main";
  go(page.tab,page.subtab, {keepSectionView: sectionView !== "main"});
  const row = Array.from($("list").children).find(n => n.dataset.rid === page.rid &&
    (!id || n.dataset.id === id));
  row?.focus();
  row?.scrollIntoView({block:"center"});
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
function go(next, nextSub = "", {keepSectionView = false} = {}) {
  tab = next;
  sub = nextSub;
  if (!keepSectionView) sectionView = "main";
  // Search and filters both cover every page, so choosing a page leaves them.
  $("search").value = "";
  filterState = emptyFilters();
  render();
}
// The flask list and the star list are separate. Both are saved with the app's own data, never in the players folder.
const marked = (kind, page, id) => MenuState.isPinned(kind === "star" ? quickIds : pins, page, id);
function toggleMark(kind, page, id) {
  const on = !marked(kind, page, id), before = {pins, stars}, star = kind === "star";
  const ids = on ? [MenuState.pinKey(page, id)] : [...new Set([id, ...page.ids])];
  const rows = () => Array.from($("list").querySelectorAll(".row"));
  const same = n => n.dataset.rid === page.rid && n.dataset.id === id;
  const at = rows().findIndex(same);
  if (star) stars = MenuState.star(stars, ids, on);
  else pins = on ? [...pins, ...ids] : pins.filter(key => !ids.includes(key));
  render(true);
  const next = rows(), row = next.find(same) || next[Math.min(at, next.length - 1)];
  (row?.querySelector("." + kind) || $("list")).focus({preventScroll:true});
  const list = star ? "Quick Settings" : "Experimental";
  pinSaves = pinSaves.then(() => api(star ? "stars" : "pins", star ? {ids, starred:on} : {ids, pinned:on},
    "The " + list + " list could not be saved.")).catch(error => {
    // Put back only the settings this click touched. Later clicks have their own save.
    const restore = (now, was) => [...now.filter(key => !ids.includes(key)), ...was.filter(key => ids.includes(key))];
    if (star) stars = {...stars, added:restore(stars.added, before.stars.added),
      removed:restore(stars.removed, before.stars.removed)};
    else pins = restore(pins, before.pins);
    render(true);
    modal(list + " list not saved", error.message, [button("Close", () => $("dialog").close(), "primary")]);
  });
}
function markButtons(page, id) {
  const marks = el("span", "marks");
  marks.append(markButton("star", page, id), markButton("flask", page, id));
  return marks;
}
function markButton(kind, page, id) {
  const on = marked(kind, page, id), ns = "http://www.w3.org/2000/svg";
  const b = button("", event => {event.stopPropagation(); toggleMark(kind, page, id);}, "pin " + kind + (on ? " on" : ""));
  b.title = (on ? "Remove from " : "Add to ") + (kind === "star" ? "Quick Settings" : "Experimental");
  b.setAttribute("aria-label", b.title + ": " + page.label);
  b.setAttribute("aria-pressed", String(on));
  const svg = document.createElementNS(ns, "svg"), line = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  line.setAttribute("d", kind === "star" ? starIcon : icons[trialTab]);
  svg.append(line);
  b.append(svg);
  return b;
}
function nav() {
  $("tabs").replaceChildren();
  for (const name of Object.keys(icons)) {
    if (!developer && name === rawTab) continue;
    const b = button(name, () => go(name), tab === name && !$("search").value && !activeFilterCount(filterState) ? "active" : "");
    if (name === trialTab) b.classList.add("trial");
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
  const c = controls[id], locked = blocked(page);
  const navigation = !page.variants && (children.has(groupKey(page)) || shortcuts[page.rid]);
  renderInspector($("inspect"), {page, id, c, locked, navigation, developer});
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
  const destination = mainPages().find(p => p.rid === shortcuts[page.rid]);
  node.tabIndex = 0;
  node.dataset.id = id || "";
  node.dataset.rid = page.rid;
  const name = el("div","name");
  name.append(el("span","nameText",page.label));
  let context = [];
  if (developer) {
    if (page.parent) context.push(page.parent);
    if ((blocked(page) || page.evidence === "inferred") && (page.variants ||
        !(children.has(groupKey(page)) || shortcuts[page.rid]))) context.push(evidence(page));
    if (c && (page.variants > 1 || page.evidence === "raw" || blocked(page))) {
      context.push(stamp(c));
      if (page.variants > 1 && c.name !== page.label) context.push(c.name);
    }
  } else {
    context = page.parent ? [page.parent] : [];
    if (page.ids.length > 1 && id !== page.ids[0]) context.push(Display.variant(page,id,controls));
  }
  if (context.length && !developer) name.append(el("div","meta",context.join(" · ")));
  const rowTags = developer ? tagNames(page,id).map(tag) : [];
  if (rowTags.length) {
    const line = el("div","tags");
    line.title = tagNames(page,id).map(n => MenuState.TAGS[n].label).join(", ");
    line.append(...rowTags);
    name.append(line);
  }
  if (developer && c?.trial && enabled) {
    node.classList.add("trialField");
    const guide = [Display.rangeSource(c.trial),rangeText(c.trial)].filter(Boolean).join(" · ");
    const note = el("div","meta guide",guide);
    note.title = guide;
    name.append(note);
  }
  if (context.length && developer) {
    const text = context.join(" · ");
    const note = el("div","meta context",text);
    note.title = text;
    name.append(note);
  }
  if (id) node.append(markButtons(page, id));
  node.append(name);
  const focus = () => showDetail(page,id,node);
  const openLink = page.role === "advancedEntry" ? () => {
    sectionView = page.view || "advanced";
    openedEntry = page.rid;
    render();
    $("closeAdvanced").focus({preventScroll:true});
  } : !page.variants && destination ? () => jump(destination) : null;
  // The whole bar is one control, so it needs no button of its own.
  if (openLink) {
    node.classList.add("linkRow");
    if (page.role === "advancedEntry") node.classList.add("advancedEntry");
    node.setAttribute("role","button");
    node.setAttribute("aria-label",page.label);
    const mark = el("span","chevron","›");
    mark.setAttribute("aria-hidden","true");
    node.append(mark);
    node.onclick = openLink;
    node.onkeydown = e => {
      if (e.target !== node || e.repeat || (e.key !== "Enter" && e.key !== " ")) return;
      e.preventDefault();
      openLink();
    };
    node.addEventListener("focusin", focus);
    return {node, focus};
  }
  node.onclick = focus;
  node.addEventListener("focusin", focus);
  node.onkeydown = e => {
    if (e.target === node && e.key === "Enter") node.querySelector("button:not(.pin),select,input[type=number]")?.focus();
  };
  function set(v) {
    if (v === c.current) changes.delete(id);
    else changes.set(id, v);
    node.classList.toggle("dirty",changed(id));
    for (const sibling of $("list").querySelectorAll(".row")) {
      if (sibling !== node && sibling.dataset.id === id) {
        const alias = mainPages().find(p => p.rid === sibling.dataset.rid && p.ids.includes(id));
        const linked = alias || raw.find(p => p.ids[0] === id);
        if (!linked) continue;
        const next = control(linked,id).node;
        for (const name of ["child","parent"]) next.classList.toggle(name, sibling.classList.contains(name));
        sibling.replaceWith(next);
      }
    }
    update();
    focus();
  }
  function select(options) {
    const input = el("select");
    for (const [token,label] of options)
      input.add(new Option(developer ? label : readableValue(id,token,page), token));
    input.value = value(id);
    input.onchange = () => set(input.value);
    node.append(input);
  }
  if (page.keybindSlots) {
    const slots=el("div","bindingSlots");
    for (const caption of ["Primary","Secondary"]) {
      const cell=el("span","bindingSlot");
      cell.append(el("span","bindingCaption",caption),el("span","bindingUnknown","Unknown"));
      cell.setAttribute("aria-label",caption+" binding: not decoded");
      slots.append(cell);
    }
    node.append(slots);
  } else if (!c || !developer && blocked(page)) {
    // A header directly above its own settings needs no status text.
    if (page.role !== "header" || !children.has(groupKey(page)))
      node.append(el("span","value muted",Display.roles[page.role]?.[0] ||
        (developer && page.variants ? "Unavailable" : "In game")));
  }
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
    const options = c.trial.supplement ? c.domain.slice(7).split(", ").map(x => [x,x]) : [];
    for (const x of c.trial.choices) options.push([x,x]);
    for (const x of [c.current,c.donor,c.incoming?.value]) {
      if (x != null && !options.some(([v]) => v === x)) options.push([x,x]);
    }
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
  } else if (["enum","string","text"].includes(c.kind) || c.domain.startsWith("one of ")) {
    const options = c.domain.slice(7).split(", ").map(t => [t,t]);
    if (!options.some(pair => pair[0] === c.current)) options.unshift([c.current, c.current]);
    if (c.incoming && !options.some(pair => pair[0] === c.incoming.value))
      options.push([c.incoming.value, "Preset · " + c.incoming.value]);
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
  for (const input of node.querySelectorAll("select,input,button:not(.pin)")) {
    input.setAttribute("aria-label",page.label + (developer && page.variants > 1 && c ? " " + stamp(c) : ""));
  }
  node.classList.toggle("dirty", changed(id));
  return {node, focus};
}
function currentFilterOptions() {
  const pages = currentPages.length ? currentPages : (data?.pages || []);
  return developer ? developerFilterOptions(pages, controls || {}) : normalFilterOptions(pages);
}
const rowContext = () => searchContext({developer, expanded, experimentalEnabled:enabled, favorites:data.favorites,
  quickIds, changes});
// Rows for a set of filters. They cover every page, like search. Tags also cover hidden rows and records
// with no menu row, so a tag never comes back empty because of a display switch.
function filterRows(filters, query, wide = MenuState.coversHidden(filters)) {
  const pages = wide ? allPages : currentPages;
  const linked = new Set(pages.filter(p => !blocked(p)).flatMap(p => p.ids));
  let source = pages;
  if (developer || filters.sets.tag?.length) {
    const rest = raw.filter(p => !linked.has(p.ids[0]));
    source = [...pages, ...(developer ? rest :
      rest.map(p => ({...p, tab:"Not in the menu", section:"", label:showName(p.ids[0])})))];
  }
  return composeRows({query, filters, sourcePages:source, searchPages:developer ? pages : source,
    raw:developer ? raw : [], controls, pickId:picked,
    ctx:rowContext()})
    .filter(row => row.page.role !== "advancedEntry");
}
// The slim row above results. It exists only while a filter is on.
function renderFilterBar(shown) {
  const active = activeFilterCount(filterState), host = $("filterChips");
  const count = shown.toLocaleString("en-US") + (shown === 1 ? " setting" : " settings");
  $("filterBar").hidden = !active;
  $("resultCount").textContent = active ? count : "";
  $("filterActive").hidden = !active;
  $("filterActive").textContent = active || "";
  $("filterToggle").setAttribute("aria-label", active ? "Filters, " + active + " on" : "Filters");
  const matches = $("filterPanel").querySelector(".filterMatches");
  if (matches) matches.textContent = active ? count : "";
  hiddenMatches = active && !expanded && !MenuState.coversHidden(filterState) ?
    Math.max(0, filterRows(filterState, $("search").value.trim().toLowerCase(), true).length - shown) : 0;
  const note = $("filterPanel").querySelector(".hiddenNote");
  if (note) note.textContent = hiddenMatches ? hiddenMatches.toLocaleString("en-US") +
    " more in hidden settings. Turn on Hidden settings to include them." : "";
  host.replaceChildren();
  for (const [group, values] of Object.entries(filterState.sets)) {
    for (const value of values) {
      const chip = button(filterChipLabel(group, value), () => {
        const at = Array.from(host.children).indexOf(chip);
        setFilters(toggleFilter(filterState, group, value));
        (host.children[Math.min(at, host.children.length - 1)] || $("filterToggle")).focus({preventScroll:true});
      }, "filterChip" + (group === "tag" ? " tagChip" : ""));
      if (group === "tag") chip.style.setProperty("--tag", MenuState.TAGS[value].color);
      chip.setAttribute("aria-label", "Remove filter: " + filterChipLabel(group, value));
      const mark = el("span", "", "×");
      mark.setAttribute("aria-hidden", "true");
      chip.append(mark);
      host.append(chip);
    }
  }
}
function renderFilterPanel() {
  const panel = $("filterPanel"), scroll = panel.scrollTop;
  const focused = panel.contains(document.activeElement) ? document.activeElement.dataset.key : null;
  panel.hidden = !filterPanelOpen;
  $("filterToggle").setAttribute("aria-expanded", String(filterPanelOpen));
  if (!filterPanelOpen) return panel.replaceChildren();
  const options = currentFilterOptions(), picked = group => filterState.sets[group] || [];
  const inTab = (tab, value) => value === tab || value.startsWith(tab + "|");
  function choices(values, isOn, toggle) {
    const list = el("div","filterOptions");
    for (const opt of values) {
      const label = el("label","filterOption"), input = el("input");
      input.type = "checkbox";
      input.dataset.key = opt.group + ":" + opt.value;
      input.checked = isOn(opt.value);
      input.onchange = () => setFilters(toggle(filterState, opt.value));
      label.append(input, document.createTextNode(opt.label));
      if (opt.color) {
        label.classList.add("tagChip");
        label.style.setProperty("--tag", opt.color);
        label.title = opt.meaning;
        label.append(el("span","filterCount",opt.count.toLocaleString("en-US")));
      }
      list.append(label);
    }
    return list;
  }
  function section(title, ...content) {
    const box = el("fieldset","filterGroup");
    box.append(el("legend","label",title), ...content);
    return box;
  }
  const head = el("div","filterHead");
  head.append(el("strong","","Filters"), el("span","filterMatches"));
  const order = Object.keys(icons), categories = options.filter(o => o.group === "category");
  const tabs = categories.filter(o => !o.value.includes("|"))
    .sort((a,b) => order.indexOf(a.value) - order.indexOf(b.value));
  const isOn = value => picked("category").some(v => value.includes("|") ? v === value : inTab(value, v));
  // Pages stay out of sight until their category is chosen.
  const narrowed = tabs.filter(t => isOn(t.value)).flatMap(t => {
    const pages = categories.filter(o => o.value.startsWith(t.value + "|"));
    if (pages.length < 2) return [];
    const box = el("div","filterPages");
    box.setAttribute("role","group");
    box.setAttribute("aria-label",t.label + " pages");
    box.append(el("span","meta",t.label), choices(pages.map(o => ({...o, label:o.value.split("|")[1]})), isOn, toggleCategory));
    return [box];
  });
  const plain = group => section(FILTER_LABELS[group], choices(options.filter(o => o.group === group),
    value => picked(group).includes(value), (state, value) => toggleFilter(state, group, value)));
  // Each count is what that tag returns with the other groups and the search as they are.
  const query = $("search").value.trim().toLowerCase();
  for (const opt of options) if (opt.group === "tag")
    opt.count = filterRows({sets:{...filterState.sets, tag:[opt.value]}}, query).length;
  const status = plain("status"), tagged = plain("tag");
  status.append(el("p","meta hiddenNote"));
  tagged.append(el("p","meta","Includes hidden settings and records with no menu row."));
  panel.replaceChildren(head, section(FILTER_LABELS.category, choices(tabs, isOn, toggleCategory), ...narrowed),
    plain("device"), status, tagged);
  if (developer) {
    panel.append(el("p","filterDivider","Developer details"));
    for (const group of ["store","scope","type","confidence","access"]) panel.append(plain(group));
    for (const [group, hint] of [["record","Exact record ID"],["descriptor","Key, A or B value"]]) {
      const input = el("input","textInput");
      input.type = "search";
      input.placeholder = hint;
      input.dataset.key = group;
      input.value = picked(group)[0] || "";
      input.setAttribute("aria-label",FILTER_LABELS[group]);
      input.onchange = () => {
        const next = cloneFilters(filterState), text = input.value.trim();
        delete next.sets[group];
        if (text) next.sets[group] = [text];
        // Leave the panel in place: rebuilding it here would drop the control being tabbed to.
        filterState = next;
        render(true);
      };
      panel.append(section(FILTER_LABELS[group], input));
    }
  }
  panel.scrollTop = scroll;
  if (focused) Array.from(panel.querySelectorAll("input")).find(n => n.dataset.key === focused)?.focus({preventScroll:true});
}
function openFilters(open, refocus = false) {
  filterPanelOpen = open;
  renderFilterPanel();
  if (open) {
    render(true);
    $("filterPanel").querySelector("input")?.focus({preventScroll:true});
  } else if (refocus) $("filterToggle").focus({preventScroll:true});
}
function setFilters(next) {
  filterState = next;
  if (filterPanelOpen) renderFilterPanel();
  render(true);
}
function render(keep = false) {
  const query = $("search").value.trim().toLowerCase(), list = $("list");
  const scroll = list.scrollTop, prev = selected;
  nav();
  $("experimental").checked = enabled;
  const layout = all => withAdvancedEntries(MenuState.present(MenuState.visible(data.pages,data.extras,all,controls)
    .filter(p => all || p.role !== "offmenu"),controls,enabled));
  currentPages = layout(expanded);
  allPages = layout(true);
  const homes = [...allPages, ...data.pages, ...data.extras];
  const inQuick = p => p.tab === "Quick Settings";
  currentPages = MenuState.quick(currentPages,homes,data.favorites,stars,raw);
  const quickRows = currentPages.filter(inQuick);
  quickIds = quickRows.flatMap(p => p.ids);
  const nameRaw = list => {if (!developer) for (const p of list) if (p.evidence === "raw") p.label = showName(p.ids[0]);};
  nameRaw(quickRows);
  // Filters that search hidden settings see the same Quick Settings page.
  allPages = [...currentPages.filter(inQuick), ...allPages.filter(p => !inQuick(p))];
  children=MenuState.groupCounts(currentPages);
  // A parent names its group only on the view that lists its children.
  const heads=MenuState.groupHeads(currentPages.filter(p => !sectionTabsActive ||
    (advancedViewOf(p) || "main") === sectionView || !p.parent && !advancedViewOf(p)));
  const visible = mainPages();
  const pinned = tab === trialTab ? MenuState.pinnedPages(pins, trialTab, [visible, homes, raw]) : null;
  if (pinned) nameRaw(pinned.pages);
  const pages = pinned ? pinned.pages : tab === rawTab ? raw : visible.filter(p => p.tab === tab);
  const filterActive = activeFilterCount(filterState);
  const flatQuick=tab==="Quick Settings";
  const subs = flatQuick || pinned ? [""] : [...new Set(pages.map(p => p.subtab))];
  if (!subs.includes(sub)) sub = subs[0];
  const showCount = query || filterActive;
  const browse = !query && !filterActive;
  const tabPages = visible.filter(p => p.tab === tab);
  sectionTabsActive = browse && !flatQuick && subtabHasAdvanced(tabPages, tab, sub);
  const chrome = sectionChrome({query, filterActive, tab, sub, view: sectionView, sectionTabsActive});
  $("title").textContent = chrome.title;
  $("trialBar").hidden = !(pinned && browse);
  $("trialBar").parentNode.classList.toggle("trialHead", !!pinned && browse);
  $("closeAdvanced").hidden = !chrome.close;
  $("closeAdvanced").setAttribute("aria-label", "Close " + chrome.sectionLabel + " Advanced");
  $("subs").replaceChildren();
  $("subs").hidden = chrome.advanced || subsRowHidden({showCount, subCount: subs.length});
  if (!showCount && subs.length > 1) for (const t of subs) {
    const pick = button(t || "General", () => {sub=t; sectionView="main"; render();}, t === sub ? "active" : "");
    if (t === sub) pick.setAttribute("aria-current", "page");
    $("subs").append(pick);
  }
  list.replaceChildren();
  if (!query && tab==="Keyboard & Mouse" && sub==="Keybinds")
    list.append(el("p","muted footnote",MenuState.keybindNote(data.keybinds)));
  const unresolvedFavorites = !query && !developer && flatQuick ?
    (data.favorites || []).reduce((n,list)=>n+(list.unresolved || 0),0) : 0;
  if (unresolvedFavorites) list.append(el("p","muted footnote",
    unresolvedFavorites + " saved favorite" + (unresolvedFavorites===1 ? "" : "s") +
    " could not be linked to a verified record."));
  if (browse && pinned?.missing && pinned.pages.length) list.append(el("p","muted footnote",
    pinned.missing + " saved setting" + (pinned.missing === 1 ? " is" : "s are") + " not in this config."));
  const ctx = rowContext();
  const composed = filterActive ? filterRows(filterState, query) : composeRows({query, filters: filterState,
    sourcePages: pages, searchPages: visible, raw: developer ? raw : [], controls, ctx, pickId: picked});
  let group, above = null, header = null, first, preferred, shown = 0;
  const jumpMenu = $("jumpSection"), headings = [];
  jumpMenu.replaceChildren(new Option("Jump to section",""));
  // The heading the next row sits under. Empty until the section shows one.
  let under = "", listed = false;
  const addHeading = (node, kind) => {
    list.append(node);
    under = kind;
    if (!listed && browse && !pinned && (expanded || tab === "Keyboard & Mouse" && sub === "Keybinds")) {
      jumpMenu.add(new Option(node.textContent, String(headings.length)));
      headings.push(node);
    }
    listed = true;
  };
  for (const {page, id} of composed) {
    if (!browse && page.role === "advancedEntry") continue;
    if (browse && !flatQuick && page.subtab !== sub) continue;
    if (sectionTabsActive && hiddenBySectionView(page, sectionView, heads)) continue;
    shown++;
    const heading = !browse ? path(page) : page.role === "advancedEntry" ? group : homeSection(page);
    if (group !== heading) {
      group = heading;
      above = header = null;
      under = "";
      listed = false;
    }
    if (!page.parent) above = page;
    if (sectionTabsActive && isGroupHeading(page, sectionView, heads)) {
      // Developer details lists each saved version, but a header is named once.
      if (header?.dataset.rid === page.rid) continue;
      // It replaces the section title rather than sitting right below it.
      const label = el("h3","group groupHead",page.label);
      label.dataset.rid = page.rid;
      label.tabIndex = -1;
      addHeading(label, "group");
      header = label;
      continue;
    }
    if (!under || under === "group" && !page.parent) addHeading(el("h3","group",group || "Settings"), "section");
    const row = control(page, id);
    // A setting above its own indented settings carries the accent. A plain heading needs none.
    if (isChildOf(page, above)) {
      row.node.classList.add("child");
      if (header?.classList.contains("row")) header.classList.add("parent");
    } else if (!page.parent) header = row.node;
    list.append(row.node);
    first ||= row.focus;
    if (keep && prev?.id === id && prev.page.rid === page.rid && prev.page.tab === page.tab &&
        prev.page.subtab === page.subtab) preferred = row.focus;
  }
  if (query && !filterActive) $("title").append(el("span","titleCount",shown.toLocaleString("en-US")));
  fitRowTags();
  renderFilterBar(shown);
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
    list.append(el("p","empty",browse && pinned && !pins.length ?
      "No Experimental settings yet. Use the flask on a setting to add it here." :
      browse && pinned ? "None of your saved settings exist in this config. They stay saved." :
      browse && flatQuick ? "No Quick Settings yet. Use the star on a setting to add it here." :
      hiddenMatches ? "No listed settings match. " + hiddenMatches.toLocaleString("en-US") +
        " more in hidden settings. Turn on Hidden settings to include them." :
      "No matching settings. Try another filter or search."));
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
  const p = place(id);
  const context = developer ? needsTrial(id,after) && "Experimental edit" : [p?.tab,p?.subtab,p?.extra && p.section,
    p?.extra && c.confidence === "candidate" && "Candidate",p?.ids.length > 1 && Display.variant(p,id,controls),
    needsTrial(id,after) && "Experimental"].filter(Boolean).join(" · ");
  if (context) label.append(el("div","meta",context));
  if (developer) {
    const more = el("details","changeDetails");
    more.append(el("summary","meta","Developer details"),
      developerDetails(p || raw.find(r => r.ids[0] === id), id, after));
    label.append(more);
  }
  row.append(label,el("span","value",readableValue(id,before) + " → " + readableValue(id,after)));
  if (removable) row.append(button("Undo", () => {undo(id); review();}));
  $("changes").append(row);
  return row;
}
function review() {
  const frame = $("dialog");
  frame.classList.add("configFlow");
  frame.style.setProperty("--list-height", Math.min(6, Math.max(1, changes.size)) * 72 + "px");
  frame.style.setProperty("--detail-height", developer ? "125px" : "0px");
  const hasTrial = [...changes].some(([id,v]) => needsTrial(id,v));
  modal("Review changes", hasTrial ?
    "Includes experimental edits. Game acceptance is untested." : live() ?
    "Generate config verifies your settings. Only Swap installs them." : changes.size ?
    "Check your changes before generating a private copy. Your original settings stay unchanged." :
    "Generate a copy of your current settings without any changes.",
    [button("Generate config",build,"primary")]);
  for (const [id, next] of changes) showChange(id,controls[id].current,next,true);
}
let flow = MenuState.flow(), generation = 0, panelStatus, swapGauge, restoreMeta = null;
const wait = ms => new Promise(done => setTimeout(done, ms));
async function api(path, body, fallback = "The editor did not respond.") {
  const response = await fetch(path, body === undefined ? {cache:"no-store"} :
    {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) {
    const note = answer.error || (response.status === 403
      ? "The editor rejected that request. Restart the editor, then reload this page."
      : fallback);
    throw Object.assign(Error(note), {status:response.status});
  }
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
  if (flow.view !== "editing") return;
  send({type:"verify"});
  const start = Date.now();
  try {
    const request = changes.size ? MenuState.request(controls,changes,enabled) : {original:true};
    // Offline ZIPs need an output trial. Live settings remain in memory until Swap.
    const trial = live() ? null : await api("build", request);
    const {job} = await api("verify", trial ? {trial:trial.trial} : {changes:request});
    if (!job) throw Error("Verification did not start.");
    const done = await follow(job);
    if (!done) return;
    if (done.status !== "done" || done.result?.ok !== true) {
      const failed = done.result?.checks?.find(c => !c.ok);
      throw Error(done.error || failed?.detail || failed?.label || "Verification failed.");
    }
    if (!trial && done.result.preview !== job) throw Error("The verified preview is missing.");
    // Give the progress bar time to reach its final state even for a very quick job.
    if (!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      await wait(Math.max(160, 420 - (Date.now() - start)));
    }
    send({type:"verified", id:job, panel:MenuState.panel(trial || done.result, data.live)});
  } catch (error) {
    send({type:"failed", error:error.message});
    let message = error.message;
    if (!developer) {
      for (const id of changes.keys()) {
        message = message.replaceAll(id,showName(id)).replaceAll(controls[id].key,showName(id));
      }
    }
    const retry = button("Review changes",review,"primary");
    modal("Verification failed",message,[retry]);
    retry.focus();
  }
}
function restoreTrial(p) {
  return restoreMeta && restoreMeta.trial === p.trial;
}
function swapPanel(p) {
  const restoring = restoreTrial(p);
  const swap = button("Swap", () => restoring ? confirmRestoreSwap(p) : swapConfig(p), "primary");
  swap.disabled = !p.can_swap;
  const back = button("Back to settings", () => send({type:"back"}), "quiet");
  const transfer = p.preview ? button("Share config", () => shareDialog(p)) :
    button("Download config", () => downloadConfig(p.trial,transfer), live() ? "" : "primary");
  modal(restoring ? "Restoration trial ready" : "Config ready", restoring ?
    "A private restoration trial was generated from the archived players folder. Your active settings stay unchanged until you swap." :
    p.preview && !p.changes.length ? "Your current settings have been verified. You can share them without swapping." :
    p.preview ? "Your settings have been verified. Swap archives your current players folder, installs the new config and checks every file." :
      "Your private copy has been verified. The original ZIP is unchanged.",
    [back, transfer, ...(live() && (restoring || p.changes.length) ? [swap] : [])]);
  if (restoring) {
    $("changes").append(el("p","panelNote",
      "Installing this trial restores the archived players folder as it was saved. Swap asks for confirmation before anything is installed."));
    if (restoreMeta.label) $("changes").append(facts([["Backup", restoreMeta.label],
      ["Archive", restoreMeta.archive]]));
    for (const warning of restoreMeta.warnings || []) $("changes").append(el("p","panelNote pending", warning));
  }
  if (developer) $("changes").append(facts([["Trial", p.trial], ["Generated players folder", p.players],
    ["Change log", p.changes_txt], ["Active players folder", p.live]]));
  if (developer && p.game_flags > 0) {
    $("changes").append(el("p","muted footnote", p.game_flags + " game-written flag" +
      (p.game_flags === 1 ? "" : "s") + (p.preview ? " will be noted in CHANGES.txt on Swap" : " in CHANGES.txt")));
  }
  if (p.reason && live()) $("changes").append(el("p","panelNote pending", p.reason));
  panelStatus = el("p","status");
  panelStatus.setAttribute("role","status");
  $("changes").append(panelStatus, el("div","label",
    p.changes.length + (p.changes.length === 1 ? " change" : " changes") + (developer ? " · " + p.stores + " stores checked" : "")));
  for (const item of p.changes) showChange(item.id,item.before,item.stored,false);
  back.focus();
}
function confirmRestoreSwap(p) {
  const keep = button("Cancel", () => swapPanel(p));
  modal("Install restored backup?",
    "Swap archives the active players folder, installs the restored backup and checks every file. " +
    "Other account folders stay unchanged.",
    [keep, button("Swap", () => swapConfig(p), "primary")]);
  keep.focus();
}
async function swapConfig(p) {
  send({type:"swap"});
  try {
    await follow((await api("swap", p.preview ? {preview:p.preview} : {trial:p.trial})).job);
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
  const note = el("p","status");
  const open = button("Open folder", async () => {
    open.disabled = true;
    try {
      await api("open", {active:true});
      say(note,"Opened the active players folder.","ok");
    } catch (error) {
      say(note,error.message,"bad");
    } finally { open.disabled = false; }
  });
  modal("Config swapped successfully", "Your new config is active. Your previous settings are in the archive.",
    [button("Close app", closeApp), open, back]);
  $("changes").append(note);
  $("changes").append(facts([["Archive", result.archive], ["Change log", result.changes_txt],
    ["Active players folder", result.players]]));
  back.focus();
}
function backToSettings() {
  send({type:"back"});
  retrieve(() => api("reload", {}));
}
let exitPosted = false, browserPage = null;
function registerBrowserPage() {
  if (typeof crypto === "undefined" || !crypto.randomUUID) return;
  browserPage = crypto.randomUUID();
  api("browser-open", {page:browserPage}).catch(() => {});
}
function postDeparture() {
  if (exitPosted || !browserPage) return;
  exitPosted = true;
  try {
    fetch("browser-depart", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({page:browserPage}), cache:"no-store", keepalive:true}).catch(() => {});
  } catch (_) {}
}
async function closeApp() {
  send({type:"close"});
  let note = null;
  try {
    await api("shutdown", {});
    exitPosted = true;
  } catch (error) {
    // A dropped connection means the server already stopped.
    if (error.status) note = "The editor did not confirm it stopped: " + error.message +
      " Close the editor tab again or end the COD26-Editor process.";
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
  const on = s.view === "verifying";
  if (!on && prev.view !== "verifying") return;
  $("layer").hidden = !on;
  for (const node of $("dialog").children) node.inert = on && node !== $("layer");
  $("dialog").setAttribute("aria-labelledby", on ? "layerTitle" : "dialogTitle");
  if (on) {
    gauge($("layerGauge"), s.job, "Checking settings…");
    if (prev.view !== "verifying") $("layer").focus();
  }
}
function paint(prev) {
  const s = flow, view = s.view, entered = view !== prev.view;
  paintBoot(s, prev);
  $("close").hidden = MenuState.busy(s) || view === "swapped";
  $("dialog").classList.toggle("done", view === "swapped");
  $("hero").hidden = view !== "swapped";
  paintLayer(s, prev);
  $("dialog").classList.toggle("configReady", view === "swapPanel" && !!s.panel?.preview);
  if (view === "swapPanel" && entered) swapPanel(s.panel);
  if (view === "swapPanel" && panelStatus) {
    panelStatus.textContent = s.notice?.text || "";
    panelStatus.className = "status " + (s.notice?.tone || "");
  }
  if (view === "swapping") {
    if (entered) {
      $("dialog").classList.remove("configFlow");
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
  if (view === "editing" && ["swapPanel","confirmSwitch"].includes(prev.view) && $("dialog").open) $("dialog").close();
}
function load(next) {
  data = next;
  controls = data.controls;
  pins = [...(data.pins || [])];
  stars = {added:[], removed:[], seeds:[], ...data.stars};
  variants.clear();
  extraPaths.clear();
  for (const p of data.extras) for (const id of p.ids) extraPaths.set(id,p);
  enabled = false;
  changes.clear();
  paths.clear();
  children.clear();
  sectionView = "main";
  selected = selectedNode = null;
  children=MenuState.groupCounts(data.pages);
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
  unidentified.clear();
  for (const p of raw) if (controls[p.ids[0]].confidence === "unidentified") unidentified.set(p.ids[0], unidentified.size + 1);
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
  const trialCount = Object.values(controls).filter(c => c.trial).length;
  if (developer && trialCount) $("scope").append(el("div","pending", trialCount + " trial signatures"));
  render();
}
const restoreArchiveNote = "Restore your as-is backup with no exempt settings.";
const selectiveImportNote = "Shared files, external ZIPs and folders you choose yourself stay on Import.";
function modePick(title, detail, click, tone) {
  const pick = button("", click, "modePick " + tone);
  pick.append(el("strong","",title), el("span","meta",detail));
  return pick;
}
function importModes() {
  const list = el("div","choices");
  list.append(
    modePick("Importing shared settings?", "Import automatically ignores user and machine specific settings, additional exclusions may be selected.", importDialog, "importMode"),
    modePick("Restoring a personal config?", restoreArchiveNote, restoreBackupDialog, "restoreMode"));
  modal("Import", "");
  $("changes").append(list);
}
function restoreKind(entry) {
  return /^before swap/i.test(entry.label || "") ? "Before-swap archive" : "Named backup";
}
function currentAccount() {
  return String(data?.live?.account || "");
}
function otherAccounts(accounts) {
  const current = currentAccount();
  return (accounts || []).map(String).filter(id => id && id !== current);
}
function restoreEligible(preview) {
  if (!preview || preview.eligible === false || preview.restorable === false) return false;
  return !preview.source || ["local_archive", "archive", "backup", "before_swap"].includes(preview.source);
}
function unavailableRestore(entry, reason) {
  return {archive:entry.id, label:archiveLabel(entry.label), created:entry.created, eligible:false,
    restorable:false, reason, checks:{}, local:true};
}
function archiveRestoreHint(entry) {
  const gate = entry.restore || entry.eligibility;
  if (gate?.eligible === false || entry.restore_eligible === false)
    return gate?.reason || entry.reason || "Restore unavailable";
  return "";
}
function restoreUnavailableReason(preview) {
  if (preview.source && !["local_archive", "archive", "backup", "before_swap"].includes(preview.source))
    return "Restore is for backups already in this editor's archive. " + selectiveImportNote;
  return preview.reason || "That backup is no longer in the archive.";
}
function restoreWarnings(preview, entry) {
  const warnings = [], others = preview.other_accounts || otherAccounts(preview.accounts || entry.accounts);
  if (others.length)
    warnings.push("Other account folders in this archive: " + others.map(id => MenuState.accountName("", id)).join(", ") +
      ". Those stay as they are on this PC.");
  for (const warning of preview.warnings || []) if (warning && !warnings.includes(warning)) warnings.push(warning);
  return warnings;
}
async function previewBackup(entry) {
  try {
    const preview = await api("restore-preview", {archive:entry.id}, "This backup could not be checked.");
    return {...preview, archive:preview.archive || entry.id, label:preview.label || archiveLabel(entry.label),
      created:preview.created || entry.created};
  } catch (error) {
    if (error.status === 404) return unavailableRestore(entry,
      "That backup is no longer in the archive.");
    throw error;
  }
}
async function waitRestoreJob(id) {
  for (let misses = 0;;) {
    let job;
    try {
      job = await api("job/" + encodeURIComponent(id));
      misses = 0;
    } catch (error) {
      if (error.status || ++misses > 20) throw error;
      await wait(150);
      continue;
    }
    if (job.status !== "running") return job;
    await wait(150);
  }
}
async function restoreBackupDialog() {
  if (!live()) {
    modal("Restore unavailable",
      "Restore needs the editor to have your live settings open. " + selectiveImportNote,
      [button("Back", importModes), button("Use Import", importDialog, "primary")]);
    return;
  }
  const note = el("p","status"), list = el("div","choices");
  modal("Restoring a personal config?",
    restoreArchiveNote + " A private restoration trial is generated first. Nothing is installed until you swap.",
    [button("Back", importModes), button("Use Import", importDialog)]);
  $("changes").append(el("div","label","Local archives"), list,
    el("p","muted footnote", selectiveImportNote), note);
  list.append(el("p","muted","Loading backups…"));
  try {
    const {archives} = await api("archives", {});
    if (!list.isConnected) return;
    list.replaceChildren(...archives.map(entry => {
      const pick = button(archiveLabel(entry.label), () => openRestorePreview(entry));
      pick.classList.add("archivePick");
      const flag = archiveRestoreHint(entry);
      pick.append(el("span","meta" + (/unavailable/i.test(flag) ? " archiveFlag" : ""),
        [created(entry.created), restoreKind(entry), flag].filter(Boolean).join(" · ")));
      return pick;
    }));
    if (!archives.length) list.append(el("p","muted","No local backups yet. Use Back up to save one. " + selectiveImportNote));
  } catch (error) {
    if (list.isConnected) list.replaceChildren(el("p","status bad", error.message));
  }
}
async function openRestorePreview(entry) {
  modal("Reading backup", "Preparing this archive. Nothing is installed until you swap.");
  try {
    showRestorePreview(await previewBackup(entry), entry);
  } catch (error) {
    modal("Restore unavailable", error.message + " " + selectiveImportNote,
      [button("Choose another", restoreBackupDialog), button("Use Import", importDialog, "primary")]);
  }
}
function showRestorePreview(preview, entry) {
  const eligible = restoreEligible(preview), warnings = restoreWarnings(preview, entry);
  const ack = checks(restoreArchiveNote, false);
  const generate = button("Generate restoration trial", () => confirmRestoreBackup(preview, entry), "primary");
  function refresh() {
    generate.disabled = !eligible || !ack.input.checked;
  }
  ack.input.onchange = refresh;
  modal(eligible ? "Restore this backup?" : "Restore unavailable",
    eligible ?
      "A restoration trial copies the archived players folder as it was saved. Your active settings stay unchanged until you swap." :
      restoreUnavailableReason(preview) + " " + selectiveImportNote,
    [button("Choose another", restoreBackupDialog),
      ...(eligible ? [generate] : [button("Use Import", importDialog, "primary")])]);
  $("changes").append(facts([
    ["Backup", preview.label || archiveLabel(entry.label)],
    ["Saved", created(preview.created || entry.created)],
    ["Kind", restoreKind(entry)]
  ]));
  if (changes.size && eligible) $("changes").append(el("p","panelNote pending",
    "Your " + changes.size + " pending change" + (changes.size === 1 ? "" : "s") +
    " will not be included. The restoration trial is built from the archived folder."));
  for (const warning of warnings) $("changes").append(el("p","panelNote pending", warning));
  if (eligible) $("changes").append(ack.label);
  refresh();
}
function confirmRestoreBackup(preview, entry) {
  const keep = button("Cancel", () => showRestorePreview(preview, entry));
  modal("Generate restoration trial?",
    "This creates a private restoration trial from the archived players folder. " + restoreArchiveNote +
    " Your active settings stay unchanged until you confirm Swap.",
    [keep, button("Generate trial", () => stageRestoreBackup(preview, entry), "primary")]);
  keep.focus();
}
async function stageRestoreBackup(preview, entry) {
  if (!restoreEligible(preview)) {
    showRestorePreview(preview, entry);
    return;
  }
  restoreMeta = null;
  send({type:"build"});
  modal("Generating restoration trial", "Copying the archived players folder into a private trial. Your active settings stay unchanged.");
  try {
    let answer = await api("restore-backup", {archive:entry.id}, "The restoration trial could not be generated.");
    if (answer.job != null) {
      const job = await waitRestoreJob(answer.job);
      if (job.status !== "done") throw Error(job.error || "The restoration trial could not be generated.");
      answer = job.result || {};
    }
    if (!answer.trial) throw Error("The restoration trial could not be generated.");
    restoreMeta = {trial:answer.trial, archive:entry.id, label:preview.label || archiveLabel(entry.label),
      warnings:restoreWarnings(preview, entry)};
    send({type:"built", panel:MenuState.panel(answer, data.live)});
  } catch (error) {
    send({type:"failed", error:error.message});
    modal("Restore unavailable", (error.status === 404 ?
      "That backup could not be staged from the archive." :
      error.message) + " " + selectiveImportNote,
      [button("Choose another", restoreBackupDialog), button("Use Import", importDialog, "primary")]);
  }
}
function start() {
  $("backup").onclick = backupDialog;
  $("share").onclick = () => shareDialog();
  $("shareClose").onclick = () => $("shareOverlay").close();
  $("import").onclick = importModes;
  $("experimental").onchange = () => {
    if ($("experimental").checked) confirmExperimental(); else disableExperimental();
  };
  $("hiddenSettings").onchange = () => {
    expanded = $("hiddenSettings").checked;
    render(true);
  };
  $("dev").onchange = () => {
    developer = $("dev").checked;
    $("scope").hidden = !developer;
    $("search").placeholder = developer ? "Search settings or field IDs" : "Search settings";
    if (!developer) filterState = dropTechnicalFilters(filterState);
    if (!developer && tab === rawTab) tab = "Quick Settings";
    render(true);
  };
  $("filterToggle").onclick = () => openFilters(!filterPanelOpen, true);
  $("clearFilters").onclick = () => {
    setFilters(emptyFilters());
    $("filterToggle").focus({preventScroll:true});
  };
  $("closeAdvanced").onclick = () => {
    sectionView = "main";
    render(true);
    ($("list").querySelector('.advancedEntry[data-rid="' + openedEntry + '"]') ||
      $("list").querySelector(".advancedEntry"))?.focus();
  };
  const inFilters = node => $("filterPanel").contains(node) || $("filterToggle").contains(node);
  document.addEventListener("pointerdown", e => {
    if (!filterPanelOpen || inFilters(e.target)) return;
    openFilters(false);
    // Focus follows the click. When nothing took it, hand it back to the button.
    document.addEventListener("pointerup", () => {
      if (document.activeElement === document.body) $("filterToggle").focus({preventScroll:true});
    }, {once:true});
  }, true);
  document.addEventListener("focusin", e => {
    if (filterPanelOpen && !inFilters(e.target)) openFilters(false);
  });
  $("search").oninput = () => render();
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
  const locked = () => MenuState.busy(flow) || flow.view === "swapped";
  $("dialog").addEventListener("cancel", e => {
    if (locked()) e.preventDefault();
  });
  $("dialog").addEventListener("close", () => {
    $("dialog").classList.remove("shareWide", "configFlow", "configReady");
    $("experimental").checked = enabled;
    if (["building","verifying","swapping","swapped"].includes(flow.view)) $("dialog").showModal();
    else if (flow.view === "swapPanel") send({type:"back"});
    else if (flow.view === "confirmSwitch") send({type:"cancel"});
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && locked()) {
      e.preventDefault();
    }
    if (e.key === "Escape" && filterPanelOpen && !$("dialog").open) {
      e.preventDefault();
      openFilters(false, true);
    }
    if (e.key === "/" && !e.target.matches("input,select") && !$("dialog").open && $("boot").hidden) {
      e.preventDefault(); $("search").focus();
    }
  }, true);
  window.addEventListener("resize", fitRowTags);
  window.addEventListener("beforeunload", e => {
    if (changes.size || flow.view === "swapping") {e.preventDefault(); e.returnValue = true;}
  });
  window.addEventListener("pagehide", e => {
    if (!e.persisted) postDeparture();
  });
  registerBrowserPage();
  paint({});
  retrieve(() => api("startup").catch(error => {
    if (error.status === 404) return {};
    throw error;
  }));
}
start();
