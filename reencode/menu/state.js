"use strict";
// Pure menu logic shared by the UI and the optional Node tests.
const MenuState = (() => {
  function blocked(page) {
    return ["candidate", "shared", "none"].includes(page.evidence);
  }
  function request(controls, changes, enabled = false) {
    const edits = {}, copies = [], experimental = {}, choices = {}, companions = {};
    for (const [id, value] of changes) {
      const c = controls[id];
      if (c?.access === "EDIT") {
        edits[id] = value;
        // An imported companion flag travels only while the setting keeps the imported value.
        if (c.companion && value === c.companion.value) Object.assign(companions, c.companion.flags);
      } else if (c?.access === "COPY ONLY" && c.incoming && value === c.incoming.value) choices[id] = c.incoming.record;
      else if (c?.access === "COPY ONLY" && c.donor !== null && value === c.donor) copies.push(id);
      else if (enabled && c?.trial) experimental[id] = value;
      else throw Error("Unsupported change. Review the selected record.");
    }
    const result = {edits, copies};
    if (Object.keys(choices).length) result.choices = choices;
    if (Object.keys(experimental).length) result.experimental = experimental;
    if (Object.keys(companions).length) result.companions = companions;
    return result;
  }
  function search(query, pages, raw) {
    const seen = new Set(), matched = new Set();
    const results = pages.filter(p => {
      if (!p.label.toLowerCase().includes(query)) return false;
      const key = [p.label, p.evidence, ...p.ids].join("|");
      if (!p.ids.length) return true;
      if (seen.has(key)) return false;
      seen.add(key);
      if (!blocked(p)) for (const id of p.ids) matched.add(id);
      return true;
    });
    return results.concat(raw.filter(p => !matched.has(p.ids[0]) && p.terms.includes(query)));
  }
  function visible(pages, extras, developer, expanded) {
    if (!expanded && developer) return pages;
    const byAnchor = new Map();
    for (const p of expanded ? extras : extras.filter(p => p.standard)) {
      if (!byAnchor.has(p.after)) byAnchor.set(p.after,[]);
      byAnchor.get(p.after).push(p);
    }
    return pages.filter(p => p.rid.startsWith("S")).flatMap(p => [p,...(byAnchor.get(p.rid) || [])]);
  }
  function group(page) {
    return JSON.stringify([page.tab, page.subtab, page.parent || page.label]);
  }
  function percent(job) {
    const step = Number(job?.step), total = Number(job?.total);
    if (!(total > 0) || !Number.isFinite(step)) return 0;
    return Math.floor(Math.min(1, Math.max(0, step / total)) * 100);
  }
  // Swap panel data comes from one build. Nothing but a new build replaces it.
  function panel(answer, live) {
    const players = answer.players || null, mode = live?.mode || "zip";
    const reason = mode !== "live" ? "This session was opened from a ZIP, so there is no active config to replace. " +
      "Start the editor in live mode to swap." : !players ? "This build has no generated players folder." :
      !live.can_swap ? "Swap is unavailable for this session." : "";
    return {trial:answer.trial, players, changes_txt:answer.changes_txt || null, stores:answer.stores,
      changes:answer.changes || [], live:live?.players || null, mode, can_swap:!reason,
      game_flags:Math.max(0, Number(live?.game_flags) || 0), reason};
  }
  // Account IDs are not recognizable, so a bare number is never the primary label.
  function accountName(label, id) {
    const text = String(label || "").trim();
    return text && !/^\d+$/.test(text) ? text : id != null || text ? "Account ending " + String(text || id).slice(-4) : "";
  }
  function account(live) {
    if (live?.mode !== "live") return {label:"", canSwitch:false};
    const accounts = Array.isArray(live.accounts) ? live.accounts : [];
    const chosen = accounts.find(a => a.selected);
    return {label:accountName(live.account_label || chosen?.label, live.account ?? chosen?.id) || "Live settings",
      canSwitch:accounts.length > 1};
  }
  function switchPrompt(drafts) {
    return drafts > 0 ? "Switching account discards your " + drafts + " draft change" + (drafts === 1 ? "" : "s") : null;
  }
  function localNote(c) {
    const gpu = {nvidia:"NVIDIA", amd:"AMD", intel:"Intel"}[c.vendor];
    const why = typeof c.why === "string" && c.why ? sentence(c.why.charAt(0).toUpperCase() + c.why.slice(1)) + " " : "";
    if (c.local === "game") return why + "Written by the game. Imports keep your value.";
    if (c.local === "player") return why + "Belongs to this player. Imports from another player keep your value.";
    return gpu ? gpu + " GPU feature. Imports from another PC apply it only on an " + gpu + " GPU." :
      c.vendor ? "Some choices need a GPU vendor. Imports from another PC apply them only on that vendor's GPU." :
      "Belongs to this PC. Imports from another PC keep your value.";
  }
  // What an import leaves alone, as [heading, text] rows. Names only, never the other config's values.
  function importNotes(result) {
    const list = (title, names) => Array.isArray(names) && names.length ?
      [[title + " (" + names.length + ")", names.join(", ")]] : [];
    const other = Math.max(0, Number(result?.other) || 0), match = result?.match;
    const held = (same, who, names, extra) => same ? "Same " + who + " — nothing held back" :
      "Different " + who + " — " + (Array.isArray(names) && names.length ? "kept " + names.length + " setting" +
        (names.length === 1 ? "" : "s") + " for this " + who + extra + ": " + names.join(", ") : "nothing held back");
    const gpu = {nvidia:"NVIDIA", amd:"AMD", intel:"Intel"}[match?.vendor];
    return [...(match ? [["This PC", held(match.pc, "PC", result?.held?.system, gpu ? " (" + gpu + " GPU)" : "")],
        ["This player", held(match.player, "player", result?.held?.player, "")]] : []),
      ...list("Kept: hardware, account and game-written values", result?.protected),
      ...list("Skipped, not usable in your config", result?.skipped),
      ...(other ? [["Not imported (" + other + ")", "Other records and files the editor does not import, such as " +
        "account data and keybinds. Yours stay as they are."]] : [])];
  }
  // Views: loading, choose, error, editing, confirmSwitch, building, swapPanel, verifying (over swapPanel),
  // swapping, swapped, closed. Unknown events return the same object.
  function flow() {
    return {view:"loading", job:null, choices:null, error:null, panel:null, notice:null,
      report:null, result:null, stopped:false, note:null};
  }
  const sentence = text => {
    const t = String(text).trim();
    return /[.!?]$/.test(t) ? t : t + ".";
  };
  function next(s, e) {
    const go = (view, extra) => ({...s, view, notice:null, ...extra});
    const fresh = e.type === "job" && (!s.job || e.job?.id == null || String(e.job.id) === String(s.job.id));
    const status = fresh ? e.job.status : null;
    switch (s.view + ":" + e.type) {
      case "loading:started": case "verifying:started": case "swapping:started":
        return {...s, job:{id:e.id, status:"running", step:0, total:0, label:""}};
      case "loading:job":
        if (!fresh) return s;
        if (status === "choose") return go("choose", {job:e.job, choices:e.job.choices || []});
        if (status === "error") return go("error", {job:e.job, error:e.job.error || "Settings could not be retrieved."});
        return {...s, job:e.job};
      case "loading:loaded":
        return go("editing", {job:null, choices:null, error:null});
      case "loading:failed":
        return go("error", {error:e.error});
      case "choose:account":
        return go("loading", {job:null, choices:null});
      case "error:retry":
        return go("loading", {job:null, error:null});
      case "editing:switch":
        return e.drafts > 0 ? go("confirmSwitch") : go("loading", {job:null, error:null});
      case "confirmSwitch:confirm":
        return go("loading", {job:null, error:null});
      case "confirmSwitch:cancel":
        return go("editing");
      case "editing:build":
        return go("building", {error:null});
      case "building:built":
        return go("swapPanel", {panel:e.panel, report:null, result:null});
      case "building:failed":
        return go("editing", {error:e.error});
      case "swapPanel:view":
        return {...s, notice:{text:"Opening the generated players folder…", tone:""}};
      case "swapPanel:opened":
        return {...s, notice:e.error ? {text:e.error, tone:"bad"} : {text:"Opened in File Explorer", tone:"ok"}};
      case "swapPanel:verify":
        return go("verifying", {job:null, report:null});
      case "verifying:job":
        if (!fresh || status === "running") return fresh ? {...s, job:e.job} : s;
        if (status === "done") return {...s, job:e.job, report:e.job.result || {ok:false, checks:[]}};
        return {...s, job:e.job, report:{ok:false, checks:[], error:e.job.error || "Verification stopped."}};
      case "verifying:failed":
        return {...s, report:{ok:false, checks:[], error:e.error}};
      case "verifying:close":
        return s.report ? go("swapPanel", {job:null, report:null}) : s;
      case "swapPanel:swap":
        return s.panel?.can_swap ? go("swapping", {job:null}) : s;
      case "swapping:job":
        if (!fresh || status === "running") return fresh ? {...s, job:e.job} : s;
        if (status === "done") return go("swapped", {job:null, result:e.job.result || {}});
        {
          // "Swap failed: …" errors already say whether the previous config was restored.
          const error = sentence(e.job.error || "Unknown error");
          return go("swapPanel", {job:null, notice:{text:"Swap did not complete. " + error +
            (/^Swap failed:/.test(error) ? "" : " The active players folder is unchanged."), tone:"bad"}});
        }
      case "swapping:failed":
        return go("swapPanel", {job:null, notice:{text:s.job ? "Lost contact with the editor during the swap. " +
          sentence(e.error) + " Check its console window before retrying." : "Swap did not start. " + sentence(e.error),
          tone:"bad"}});
      case "swapPanel:back":
        return go("editing", {panel:null});
      case "swapped:back":
        return go("loading", {job:null, panel:null, result:null});
      case "swapped:close": case "error:close":
        return go("closed", {job:null, stopped:false, note:null});
      case "closed:stopped":
        return {...s, stopped:true, note:e.note || null};
      default:
        return s;
    }
  }
  function busy(s) {
    return ["loading", "building", "swapping"].includes(s.view) || (s.view === "verifying" && !s.report) ||
      (s.view === "closed" && !s.stopped);
  }
  const table = Array.from({length:256}, (_, n) => {
    for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1;
    return n >>> 0;
  });
  function crc32(bytes) {
    let c = ~0;
    for (const b of bytes) c = table[(c ^ b) & 255] ^ (c >>> 8);
    return ~c >>> 0;
  }
  // Stored (uncompressed) ZIP parts for a chosen folder: [[relative path, Uint8Array]].
  function zip(entries) {
    const encode = new TextEncoder(), parts = [], central = [];
    let offset = 0;
    for (const [path, data] of entries) {
      const name = encode.encode(path), crc = crc32(data);
      const local = new DataView(new ArrayBuffer(30)), entry = new DataView(new ArrayBuffer(46));
      for (const [view, at] of [[local, 4], [entry, 6]]) {
        view.setUint16(at, 20, true);
        view.setUint16(at + 2, 0x800, true);
        view.setUint16(at + 8, 0x21, true);
        view.setUint32(at + 10, crc, true);
        view.setUint32(at + 14, data.length, true);
        view.setUint32(at + 18, data.length, true);
        view.setUint16(at + 22, name.length, true);
      }
      local.setUint32(0, 0x04034b50, true);
      entry.setUint32(0, 0x02014b50, true);
      entry.setUint16(4, 20, true);
      entry.setUint32(42, offset, true);
      parts.push(local, name, data);
      central.push(entry, name);
      offset += 30 + name.length + data.length;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, entries.length, true);
    end.setUint16(10, entries.length, true);
    end.setUint32(12, central.reduce((n, p) => n + p.byteLength, 0), true);
    end.setUint32(16, offset, true);
    return [...parts, ...central, end];
  }
  return {blocked, request, search, visible, group, percent, panel, accountName, account, switchPrompt, importNotes, localNote,
    flow, next, busy, crc32, zip};
})();
if (typeof module !== "undefined") module.exports = MenuState;
