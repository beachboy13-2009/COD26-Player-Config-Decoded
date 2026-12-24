"""MW4 standard menu wiring. Links, roles and notes only: write access still comes from stage.RULES.
The editor and the import slots both use these pages. See STANDARD.md."""
import branches
from menu_paths import PAGES as DECODED

LOCAL = "g.cod26.1.0.l.txt:0:"
# Resolved relinks. A link resolves only to a record with the exact descriptors.
LINKS = {
    "S200": [LOCAL + "Brightness@0:f32:8382:7764"],
    "S215": [LOCAL + "HDRMinLum@0:f32:21772:7764", LOCAL + "HDRMaxLum@0:f32:52557:45613",
             LOCAL + "HDRGamma@0:f32:19890:21371"],
    "S223": None,
    "S224": ["s.1.0.cod26.txt:0:DxrDenoiser@0:enum:6377:7764"],
    "S230": None,
    "S242": None,
    "S284": [LOCAL + "VoiceInputDevice@0:enum:15420:7764",
             "s.1.0.cod26.txt:0:SoundInputDevice@0:text:2059:35888"],
    "S315": [LOCAL + "HUDHorizBound@0:f32:54363:21371", LOCAL + "HUDVertBound@0:f32:54363:21371"],
    "S316": ["g.cod26.pm.1.0.b:1:CCEFA249@0:string:22331:11445",
             "g.cod26.1.0.b:1:F9E81DF9@0:string:22331:11445"],
    "S317": ["g.cod26.1.0.b:1:CCEFA249@1:string:16029:7764"],
}
ROLES = {
    "header": "S028 S080 S081 S088 S106 S114 S123 S124 S142 S184 S194 S314 S353 S362",
    "action": "S029 S030 S107 S267 S286",
    "preset": "S026 S027 S100 S101 S203 S329",
    "account": "S278 S350 S351 S352 S354 S356",
    "keybind": "S031 S281",
    "device": "S265 S279",
    # Not shown in the MW4 menu. Only placement: access stays whatever the write rules give.
    "offmenu": "S003 S054 S077 S179 S214 S261 S299 S300 S301 S340 S355 S359 S360 S361 S368",
}
ROLE = {rid: role for role, rids in ROLES.items() for rid in rids.split()}
# Rows still NEEDS_FOLLOWUP. They keep their read-only, copy-only or in-game control.
PENDING = {
    "S001": "Weapon Mount Exit tokens other than medium are unproven.",
    "S187": "Weapon Mount Exit tokens other than medium are unproven.",
    "S002": "Mouse Wheel Delay values are not mapped to the in-game choices.",
    "S041": "Mantle Assist Angle tokens other than extra_tight are unproven.",
    "S151": "Mantle Assist Angle tokens other than extra_tight are unproven.",
    "S045": "Only the stored toggle token is proven.",
    "S046": "Only the stored toggle token is proven.",
    "S055": "Stored jump is On. The Off token is unproven.",
    "S165": "Stored jump is On. The Off token is unproven.",
    "S058": "Tactical Sprint tokens other than single_tap_sprint are unproven.",
    "S166": "Tactical Sprint tokens other than single_tap_sprint are unproven.",
    "S068": "Free Look tokens other than always are unproven.",
    "S073": "Only ads_melee is proven for the keyboard record.",
    "S074": "Tactical Stance Behavior tokens other than disabled are unproven.",
    "S175": "Tactical Stance Behavior tokens other than disabled are unproven.",
    "S076": "Dedicated melee tokens conflict between records. Kept read-only.",
    "S178": "Dedicated melee records stay read-only (hold_melee is protected).",
    "S079": "Weapon Mount Activation tokens other than ads_melee are unproven.",
    "S177": "Weapon Mount Activation tokens other than ads_melee are unproven.",
    "O078": "Mixed Boolean and text records. The in-game mapping is unproven.",
    "S189": "Mixed Boolean and text records. The in-game mapping is unproven.",
    "S082": "Hold, Mixed and Toggle map to two records in an unproven way.",
    "S087": "Two of the three Danger Ping tokens are unobserved.",
    "S092": "Delay values are not mapped to the in-game choices.",
    "S197": "Delay values are not mapped to the in-game choices.",
    "S093": "Ping Wheel Delay values are unmapped. Experimental edits only.",
    "S196": "Ping Wheel Delay values are unmapped. Experimental edits only.",
    "S096": "The MW4 button layout list is unconfirmed. A custom layout is active.",
    "S103": "No stored token for the swapped layout has been observed.",
    "S129": "A three-choice control over a Boolean record. Mapping unproven.",
    "S130": "Linear and Dynamic tokens are unobserved.",
    "S141": "Motion Sensor Function Behavior tokens other than disabled are unproven.",
    "O031": "Wall Jump Assist tokens other than off are unproven.",
    "O032": "Combat Roll Assist tokens other than off are unproven.",
    "S155": "Slide/Dive Behavior tokens other than slide_tap are unproven.",
    "S156": "Slide/Dive delay tokens other than medium are unproven.",
    "S163": "Auto Move Forward tokens other than none are unproven.",
    "S191": "Instant and After Zoom tokens are unknown.",
    "S198": "No MW4 declaration exists for the controller record.",
    "S236": "No record in the player stores.",
    "S238": "The stored megabyte value needs writer support.",
    "S244": "Low and High map to two records in an unproven way.",
    "S249": "Water Caustics and All map to two records in an unproven way.",
    "S252": "Narrow, Default and Wide would follow label order. Experimental edits only.",
    "S254": "Narrow and Default tokens are unobserved.",
    "S263": "Third-person tokens are unobserved.",
    "S276": "The candidate record does not fit the MW4 choices.",
    "S292": "Larger and Largest values are unproven.",
    "S308": "Larger and Largest values are unproven.",
    "S310": "Larger and Largest scale values are unproven.",
    "S311": "Larger and Largest values are unproven.",
    "S325": "Abbreviated and Icon Only tokens are unproven.",
    "S327": "Records disagree on which value means Never Disappear.",
    "S339": "The Larger token is unproven.",
    "S346": "Controller and Keyboard & Mouse values are unproven.",
    "S347": "My Chat Channels and Disabled tokens are unknown.",
    "O007": "Only the stored token is proven.",
    "O009": "No reviewed slider range.",
    "O010": "No reviewed slider range.",
    "O023": "No reviewed slider range.",
    "O024": "No reviewed slider range.",
    "O025": "Only the stored token is proven.",
    "O027": "No reviewed slider range.",
    "O028": "No reviewed slider range.",
    "O264": "The stored range of the Profanity Filter is unconfirmed.",
}


def link(text):
    file, section, key, kind, a, b = text.split(":")
    return file, int(section), key, kind, int(a), int(b)


def describe(page):
    rid = page["rid"]
    if rid in PENDING:
        return dict(page, role="pending", note=PENDING[rid])
    if rid in ROLE:
        return dict(page, role=ROLE[rid])
    return page


def wire():
    pages = {}
    for rid, (page, links) in DECODED.items():
        if rid in LINKS:
            links = [link(s) for s in LINKS[rid]] if LINKS[rid] is not None else links
            page = dict(page, evidence="name" if links else "none", variants=len(links))
        pages[rid] = (describe(page), links)
    return pages


PAGES = wire()


def extras(pages, controls):
    return [describe(p) for p in branches.extras(pages, controls)]
