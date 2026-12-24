"""Evidence-limited annotations for the supplied COD25/26 snapshots.
An annotation belongs to one ID AND scope, within the specified store.
No entry asserts that a stored field controls another device.
"""
from identifiers import lookup
from option_registry import BY_ID

def annotate(key, kind, value, a, filename, section=1):
    match=lookup(filename,section,key,kind)
    if match:
        if key[:8] in BY_ID:
            return ("Profile","Identifier",match["name"],"Matching UI profile option. See option_registry.tsv.")
        return ("Profile","Candidate" if match["evidence"]=="lexical" else "Identifier",
                match["name"],"Historical or reconstructed spelling. See names.tsv for evidence.")
    if filename!="g.cod26.1.0.b" or section!=1:
        return ("Other","Unassigned","Unassigned field","Unknown schema for this ID.")

    if key=="86F953E6@1" and kind=="f32":
        return ("Sensitivity", "Matched", "Aim response curve slope scale", "Historical crosswalk only.")
    if kind == "string":
        s = str(value)
        groups = {"Input":("melee","tap","hold","press","buttons_","thumbstick","reload","mount","jump","ads_","on_release"),
                  "Camera":("third_person","hit_marker","vignette","dot_grid","border_","horizontal_line"),
                  "Movement":("sprint","slide_","mantle","movement_based","safe_jump"),
                  "Timing":("delay","instant","interpolated","immediately")}
        group = next((g for g, tokens in groups.items() if any(t in s for t in tokens)), "Other")
        return group, "Token", "Stored choice", "Literal value only. The control name is unassigned."
    if kind == "f32":
        return ("Other","Unassigned",f"Unassigned float · A={a}",
                "Included for coverage. Numeric resemblance alone cannot assign a function.")
    if kind.startswith("opaque"):
        return "Other","Unassigned","Opaque bytes","Retained without an assumed internal type."
    return "Other","Unassigned","Unassigned field","Type and value decoded. No reliable name."
