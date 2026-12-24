from identifiers import CATEGORIES, OPTIONS, profile_id
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from descriptors import fold, xxh64, defaults
from reference import MAIN, PM, PROFILES, TEXTS, EXTRA, build, export, compare, parse_text
from structures import SERIES, relatives
from decode import read
from test_reader import rec, frame


class ReferenceTests(unittest.TestCase):
    def test_folds(self):
        self.assertEqual(xxh64(b""),0xef46db3751d8e999)
        self.assertEqual(xxh64(b"abc"),0x44bc2cf5ad770999)
        self.assertEqual(xxh64(bytes(range(32))),0xcbf59c5116ff32b4)
        for v,h in [(bytes(1),48403),(b"\1",20945),(bytes(4),7764),
                    (b"\xfa\0\0\0",58861),(bytes(16),12810),
                    (b"buttons_default\0",39783),(b"\0\0\x80?",21371)]:
            self.assertEqual(fold(v),h)
        self.assertNotEqual(fold(bytes.fromhex('1032547698badcfe'+'00'*8)),12810)

    def test_types(self):
        self.assertEqual(defaults(dict(kind="string",B=43096,value="off"))[0]["value"],2)
        self.assertEqual(defaults(dict(kind="i32",B=12800,value=3,raw_le="03000000"))[0]["value"],-2)
        self.assertEqual(defaults(dict(kind="f32",B=7081,value=0,raw_le="00000000"))[0]["value"],0.15)

    def test_schemas(self):
        # Same ID in two sections. Only the first has dictionary support.
        a=frame(rec(0xBBB0F415,1,8,bytes(4)))
        rows,sec=read(MAIN,a+a,"Input")
        self.assertEqual(sec,2)
        self.assertEqual(rows[0]["evidence"],"Identifier")
        self.assertEqual(rows[1]["evidence"],"Unassigned")
        self.assertEqual(read(PM,a,"Input")[0][0]["evidence"],"Unassigned")
        self.assertEqual(len(SERIES),65)
        self.assertEqual(SERIES["1CDFF0FD@0"][1],10)
        r=relatives([dict(section=1,key=k) for k in ["71618A92@1","FE942404@1"]])
        self.assertEqual(r["71618A92"][0]["suffix"],"gpad")

    def test_text_and_drift(self):
        raw=b"\xef\xbb\xbf1\r\n// Note\r\nA B@1;1;2 = 3 // 0 to 4\r\n"
        a=parse_text("g.cod25.1.0.l.txt0",raw,"Input")
        self.assertEqual(a[0]["limits"],[0,4])
        self.assertEqual(a[0]["offset"],raw.index(b"3"))
        b=[dict(a[0],A=5)]
        diff=compare(a,b)
        self.assertEqual(diff["value_changes"],0)
        self.assertEqual(diff["changes"][0]["changes"]["A"],[1,5])

    def test_legacy_and_defaults(self):
        from evidence import MENUS,LINKS
        from identifiers import profile_id, option_id
        self.assertEqual(profile_id("DedicatedMeleeSlotBehaviorGpad"),"94A393E2")
        self.assertEqual(profile_id("DedicatedMeleeSlotBehaviorKBM"),"60F29094")
        self.assertEqual(MENUS["D950645C"][0]["key"],"TabletStickSensitivityMultiplier")
        self.assertEqual(LINKS[option_id("telemetry_gpu_time")]["name"],"DisplayTelemetryGpuTime")
        data=b"1\nExample@0;46255;143 = 100 // 10 to 100\n"
        options=parse_text(TEXTS[-1],data,"Input")[0]["default_candidates"]
        self.assertEqual([(o["value"],o["within_printed_range"]) for o in options],[(10,True),(129,False)])

    def test_schema_projection(self):
        import layouts
        self.assertFalse(layouts.colors(bytes(129),[]))
        self.assertFalse(layouts.favorites(bytes(519),[]))
        self.assertFalse(layouts.presets(bytes(1020),[]))
        buf=bytearray(519)
        buf[19:27]=int(layouts.FAVORITES_ARCHIVE,16).to_bytes(8,"little")
        buf[-1]=0x81
        rows=[{} for _ in range(66)]
        result=layouts.favorites(buf,rows)
        self.assertEqual([rows[i]["list"] for i in (5,20,35,50)],result["lists"])
        self.assertTrue(result["console_has_been_read"])
        self.assertFalse(result["pc_has_been_read"])
        self.assertEqual(result["other_tail_bits"],32)

    @unittest.skipUnless(os.getenv("COD26_PACK"),"set COD26_PACK to the original private ZIP")
    def test_original_pack(self):
        src=Path(os.environ["COD26_PACK"])
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"
            meta=export(src,out)
            with self.assertRaises(ValueError):
                export(src,out)
            from validate_export import validate
            self.assertEqual(validate(src,out),(125,len(meta["rows"])))
            self.assertEqual(len(meta["files"]),125)
            self.assertEqual(sum("section" in r for r in meta["rows"]),10852)
            self.assertEqual(sum(r["kind"]=="text" and r["set"]=="Live" and r["file"] in TEXTS for r in meta["rows"]),238)
            live=[r for r in meta["rows"] if r["set"]=="Live" and r["file"] in PROFILES]
            self.assertEqual(len(live),953)
            self.assertGreaterEqual(meta["profile_identifier_matches"],900)
            self.assertGreaterEqual(sum("profile_options" in r for r in live),547)
            self.assertEqual(sum(r["name_status"]=="verified" for r in live),11)
            legacy_profiles=[r for r in meta["rows"] if "section" in r and r["set"]=="Live" and "cod25" in r["file"]]
            self.assertGreaterEqual(sum(r["identifier_match"] for r in legacy_profiles),1806)
            self.assertEqual({r["kind"] for r in live if r["field_id"]=="96645C63" and r["identifier_match"]},{"bool","i32"})
            mains = {}
            for row in meta["rows"]:
                if row["file"] in (MAIN, "g.cod25.1.0.b0", "g.cod25.1.0.b1") and row.get("section") == 1:
                    mains.setdefault((row["set"], row["file"]), []).append(row)
            self.assertEqual(len(mains), 11)
            for source, rows in mains.items():
                with self.subTest(source=source):
                    ids = [r["field_id"] for r in rows]
                    mid = ids.index("62DA0D11")
                    self.assertEqual(ids[mid-1:mid+2], ["361FE50C","62DA0D11","8AD3AEBF"])
                    self.assertEqual(tuple(rows[mid][k] for k in ("scope","kind","A","B")),
                                     (1, "bool", 57752, 48403))
                    for left, right, count in [("C52E0613", "09853B86", 4), ("40EA8D9E", "6B8A3BF8", 21)]:
                        first, last = ids.index(left), ids.index(right)
                        self.assertLess(first, last)
                        block = [r for r in rows[first:last+1] if r["identifier_match"]]
                        labels = [r["name"].upper().replace("_", "") for r in block]
                        self.assertEqual(labels, sorted(labels))
                        self.assertGreaterEqual(sum(r["name"].startswith(("callout_splash_", "splashes_"))
                                                    for r in block), count)
                    for ident, kind, a, b in [("BB87574C","bool",57752,20945),
                                               ("99721E2B","i32",53673,11445),
                                               ("5002CB52","bool",57752,20945),
                                               ("D127D5ED","i32",60079,7764)]:
                        row = rows[ids.index(ident)]
                        self.assertTrue(row["identifier_match"])
                        self.assertEqual((row["scope"], row["kind"], row["A"], row["B"]), (0, kind, a, b))
                    if source[1] == MAIN:
                        self.assertLess(ids.index("A5CDF37E"), ids.index("FC8711C1"))
                        self.assertLess(ids.index("FC8711C1"), ids.index("4BBF56C8"))
            # KioskFavoriteItems is a separate 16-element profile array. Try four
            # literal encodings before inferring a relation to the menu ID lists.
            menu_sets, kiosk_lists = set(), set()
            for (cohort, name), rows in mains.items():
                kiosk = tuple(r["value"] & 0xffffffff for r in rows
                              if (r.get("name") or "").lower().startswith("kioskfavoriteitems"))
                self.assertEqual(len(kiosk), 16)
                kiosk_lists.add(kiosk)
                store = EXTRA[0] if name == MAIN else EXTRA[0].replace("26","25")
                tokens = frozenset(r["value"][2:] for r in meta["rows"] if r["set"] == cohort
                                   and r["file"] == store and r["kind"] == "u64 token"
                                   and int(r["value"], 16))
                self.assertTrue(tokens)
                menu_sets.add(tokens)
                projected = set()
                for token in tokens:
                    hi, lo = divmod(int(token, 16), 1 << 32)
                    projected.update((hi, lo, hi ^ lo, int(profile_id(OPTIONS[token]["option"]), 16)))
                self.assertTrue(projected.isdisjoint(kiosk))
            self.assertEqual((len(menu_sets), len(kiosk_lists)), (3, 1))
            self.assertTrue(all(len(r["default_candidates"])>=1 for r in live))
            self.assertLessEqual(sum(r["name_status"]=="unidentified" for r in live),259)
            self.assertGreaterEqual(sum(r["identifier_match"] for r in live),692)
            self.assertEqual(sum("decimal_suffix_series" in r["structural"] for r in live),65)
            self.assertTrue(all(r["field_id"]+"@"+str(r["scope"])==r["key"] for r in live))
            self.assertEqual(json.loads((out/"COD26-Field-Map.json").read_text(encoding="utf-8"))["current"],"Live")
            by={(d["before"],d["file"]):d for d in meta["history"] if d["after"]=="Live"}
            self.assertEqual(by["Oct",MAIN]["changed_offsets"],860)
            self.assertEqual(by["Oct",MAIN]["shared"],910)
            self.assertTrue(by["Oct",MAIN]["stable_order"])
            self.assertEqual(by["Dec12",MAIN]["value_changes"],7)
            self.assertEqual(by["Dec12",TEXTS[-1]]["value_changes"],11)
            c={d["file"]:d for d in meta["containers"] if d["set"]=="Live"}
            self.assertEqual(c[EXTRA[0]]["identified"],17)
            self.assertEqual(c[EXTRA[0]]["list_size"],15)
            self.assertEqual(c[EXTRA[0]]["blocks"]["favorites"]["matched"],28)
            self.assertEqual(c[EXTRA[1]]["identified"],63)
            self.assertEqual(c[EXTRA[1]]["quality_flags_candidate"]["offset"],837)
            legacy=c[EXTRA[1].replace("26","25")]
            self.assertEqual(legacy["identified"],129)
            slots = [r for r in meta["rows"] if r["kind"] == "u64 token" and int(r["value"], 16)]
            self.assertEqual(len(slots), 838)
            self.assertEqual(len({r["value"] for r in slots}), 162)
            self.assertTrue(all(r["evidence"] == "Option ID" and
                                r["option"] == OPTIONS[r["value"][2:]]["option"] for r in slots))
            for item, count in [(c[EXTRA[1]], 17), (legacy, 18)]:
                ids = set(item["token_locations"])
                self.assertFalse(ids - OPTIONS.keys())
                self.assertEqual(len(ids & CATEGORIES.keys()), count)
            for row in meta["rows"]:
                if row["kind"] == "u64 token" and row["value"][2:] in CATEGORIES:
                    self.assertEqual(row["evidence"], "Option ID")
                    self.assertEqual(row["option"], OPTIONS[row["value"][2:]]["option"])
                    self.assertIn("profile_candidate", row)
                    self.assertEqual(row["profile_candidate"]["evidence"], "candidate")
            self.assertEqual(legacy["flags_candidate"][1]["offset"],219)
            self.assertNotIn("0000000000000001",legacy["token_locations"])
            self.assertEqual(len(c[EXTRA[2]]["palette_candidates"]),12)
            palette=c[EXTRA[2]]["color_fields"]
            self.assertEqual(len(palette),34)
            self.assertEqual(sum(f.get("equal",False) for f in palette),24)
            self.assertEqual(sum(f["width"] for f in palette),91)
            self.assertEqual(c[EXTRA[3]]["payload_bytes"],0)
            digest={r["file"]:r["sha256"] for r in meta["files"] if r["set"]=="Live"}
            with zipfile.ZipFile(src) as z:
                for info in z.infolist():
                    path=info.filename.replace(chr(92),"/")
                    if "live/players/" in path:
                        self.assertEqual(digest[path.split("/")[-1]],hashlib.sha256(z.read(info)).hexdigest())


if __name__=="__main__":
    unittest.main()
