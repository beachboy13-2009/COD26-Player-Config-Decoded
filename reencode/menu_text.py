"""Private menu-order reading copy. The exact source identity remains on every assignment."""
from collections import defaultdict
import json


def render(state):
    controls = state["controls"]
    aliases = defaultdict(list)
    headings = {}
    used = set()
    lines = ["// COD26   /   Settings by menu",
             f"// {len(controls)} binary and native assignments   /   one line per exact record",
             "// Private reading copy. Use the offline editor for changes.",
             "// Names and menu links have separate confidence. Candidate names keep the field ID.",
             "// Quick Settings mirrors share a record. Look for their category under Also shown.",
             "// Values and bounds use stored units. October captions do not define token order.",
             "// Container data is covered in the complete twelve-store reference."]

    for page in state["pages"]:
        path = " / ".join(page[k] for k in ("tab", "subtab", "section", "parent") if page[k])
        for sid in page["ids"]:
            if page["evidence"] in ("candidate", "shared"):
                aliases[sid].append("Unresolved link [" + page["evidence"] + "]   " + path + " / " + page["label"])
            elif sid in headings:
                aliases[sid].append("Also shown   " + path + " / " + page["label"])
            else:
                headings[sid] = path, page
    previous = None
    for sid in dict.fromkeys([*headings, *controls]):
        c = controls[sid]
        heading, page = headings.get(sid, ("Additional records / " + c["file"], None))
        if heading != previous:
            lines.extend(["", "// " + "=" * 72, "// " + heading, "// " + "=" * 72])
            previous = heading
        if page:
            lines.append(f'// {page["label"]}   [{page["evidence"]}, {page["rid"]}]')
        name = c["name"]
        if c["confidence"] in ("candidate", "unidentified"):
            if c["confidence"] == "candidate":
                lines.append("// Candidate spelling   " + name)
            key = "Unknown_" + c["key"]
        else:
            key = name + "@" + c["key"].rsplit("@", 1)[1]
        value = c["current"]
        if c["kind"] in ("string", "enum", "text"):
            value = json.dumps(value, ensure_ascii=False)
        constraints = ("   /   " + c["domain"]) if c["domain"] else ""
        lines.append(f'{key} = {value}   // [{c["confidence"]}]   {c["access"]}{constraints}')
        section = f'   section {c["section"]}' if c["section"] else ""
        lines.append(f'//   {c["file"]}{section}   {c["key"]}   {c["kind"]}   A={c["a"]}   B={c["b"]}')
        lines.extend("//   " + alias for alias in aliases[sid])
        lines.append("")
        used.add(sid)
    if used != set(controls):
        raise ValueError("incomplete menu reference")
    return "\n".join(lines)
