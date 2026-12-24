"""Only synthetic data is embedded. Set COD26_PACK for original-archive tests."""
import copy
import io
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import zipfile
import zlib

from stage import (read_snapshot,inspect,stage,parse_store,patch_store,identity,payload,load_sheet,
                   verify_zip,write_bundle,FILES,TEXTS,PROFILES,EXTRA,MAX)

MAIN=PROFILES[0]


def frame(*items):
    return bytes([1])+b"".join(items)+bytes(4)


def item(number,tag,data,a=0,b=0,scope=1):
    return struct.pack("<IBHHBB",number,scope,a,b,tag,len(data))+data


def container(n):
    body=b"vs\x08"+bytes(n-19)
    return struct.pack("<4sIII",b"lddc",2,len(body),zlib.crc32(body))+body


def example():
    timing=item(0xB47BE3AB,9,b"delayed\0",63094,11445)
    x=item(0x3FBBBA5C,8,struct.pack("<f",2.5),158,50711)
    unknown=item(0x123,11,b"ABC123!?")
    rows={n:frame(timing,unknown,x)+frame(timing)+frame() for n in PROFILES}
    rows.update({n:b"\xef\xbb\xbf1\r\n// note\r\nVolume@0;14317;21371 = 0.500000 // 0.000000 to 1.000000\r\n"
               b"ConfigCloudStorageEnabled@0;57752;20945 = false\r\n" for n in TEXTS})
    rows.update(dict(zip(EXTRA,[container(n) for n in [519,1020,129]]+[b"codk"+bytes(5)])))
    return rows


def find(sheet,n,k):
    return next(e for e in sheet["controls"] if e["file"]==n and e["key"]==k)


def alternate(r):
    if r["kind"]=="bool":
        return r["current"]=="false"
    if r["kind"] in ("string","enum","text"):
        return next(c for c in r["domain"][7:].split(", ") if c!=r["current"])
    lo,hi=map(float,r["domain"].split(" to "))
    x=lo if float(r["current"])!=lo else hi
    return int(x) if r["kind"]=="i32" else x


class Synthetic(unittest.TestCase):
    def test_noop_and_resize(self):
        src=example()
        plan=inspect(src)
        self.assertEqual(stage(src,plan)[0],src)
        find(plan,MAIN,"B47BE3AB@1")["new"]="interpolated"
        find(plan,MAIN,"3FBBBA5C@1")["new"]=1.75
        changed,report=stage(src,plan)
        self.assertEqual(len(report["changes"]),2)
        self.assertEqual({n for n in src if src[n]!=changed[n]},{MAIN})
        rows,sections=parse_store(MAIN,changed[MAIN])
        self.assertEqual(sections,3)
        self.assertEqual([r["value"] for r in rows],["interpolated",b"ABC123!?".hex(),1.75,"delayed"])
        self.assertEqual(changed[MAIN][11],len("interpolated")+1)
        self.assertEqual(rows[1]["offset"],parse_store(MAIN,src[MAIN])[0][1]["offset"]+5)
        self.assertEqual(src,example())

    def test_text_fidelity(self):
        src=example()
        plan=inspect(src)
        self.assertFalse(any("cloud" in e["key"].lower() for e in plan["controls"]))
        find(plan,TEXTS[-1],"Volume@0")["new"]=0.25
        out,_=stage(src,plan)
        self.assertEqual(out[TEXTS[-1]],src[TEXTS[-1]].replace(b"0.500000",b"0.250000"))
        self.assertEqual(out[TEXTS[0]],src[TEXTS[0]])

    def test_invalid(self):
        src=example()
        for key,value in [("3FBBBA5C@1",True),("3FBBBA5C@1",float("nan")),("3FBBBA5C@1",4.1),
                          ("3FBBBA5C@1",2.5),("B47BE3AB@1","bad\0"),("B47BE3AB@1","unknown")]:
            plan=inspect(src)
            find(plan,MAIN,key)["new"]=value
            with self.assertRaises(ValueError):
                stage(src,plan)
        plan=inspect(src)
        find(plan,TEXTS[-1],"Volume@0")["new"]=0.3333333
        with self.assertRaises(ValueError):
            stage(src,plan)
        with self.assertRaises(ValueError):
            payload(dict(kind="string"),"x"*255)

    def test_tampering(self):
        src=example()
        plan=inspect(src)
        for k,v in [("key","ConfigCloudStorageEnabled@0"),("domain","0 to 999"),
                    ("file",PROFILES[1]),("section",2),("current","5")]:
            bad=copy.deepcopy(plan)
            bad["controls"][0][k]=v
            with self.assertRaises(ValueError):
                stage(src,bad)
        bad=copy.deepcopy(plan)
        bad["controls"].append(bad["controls"][0])
        with self.assertRaises(ValueError):
            stage(src,bad)
        stale=dict(src)
        stale[MAIN]=stale[MAIN].replace(b"ABC123!?",b"ABd123!?")
        with self.assertRaises(ValueError):
            stage(stale,plan)
        src[MAIN]=src[MAIN].replace(struct.pack("<H",158),struct.pack("<H",160))
        self.assertFalse(any(r["key"]=="3FBBBA5C@1" for r in inspect(src)["controls"]))

    def test_zip_guard(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"out.zip"
            src=example()
            data,report=stage(src,inspect(src))
            write_bundle(p,data,report)
            self.assertEqual(read_snapshot(p)[1],src)
            with self.assertRaises(FileExistsError):
                write_bundle(p,data,report)
            with zipfile.ZipFile(p,"a") as z:
                z.writestr("alt/"+MAIN,data[MAIN])
            with self.assertRaises(ValueError):
                verify_zip(p,data,report)
            with self.assertRaises(ValueError):
                read_snapshot(p)
            sheet=Path(tmp)/"x.json"
            sheet.write_text('{"new":0,"new":1}')
            with self.assertRaises(ValueError):
                load_sheet(sheet)

    def test_bad_lengths_and_types(self):
        with self.assertRaises(ValueError):
            parse_store(MAIN,b"\1"+bytes(MAX))
        with self.assertRaises(ValueError):
            payload(dict(kind="i32"),1.2)
        with self.assertRaises(ValueError):
            payload(dict(kind="opaque8"),"aa"*8)
        with self.assertRaises(ValueError):
            parse_store(EXTRA[0],container(519)[:-1]+b"\1")


@unittest.skipUnless(os.environ.get("COD26_PACK"),"set COD26_PACK to a private original research ZIP")
class PrivateArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=Path(os.environ["COD26_PACK"])
        cls.current=read_snapshot(cls.pack,"Live")[1]
        cls.earlier=read_snapshot(cls.pack,"Dec12")[1]

    def test_full_noop(self):
        with self.assertRaises(ValueError):
            read_snapshot(self.pack)
        for src in (self.earlier,self.current):
            out,report=stage(src,inspect(src))
            self.assertEqual(src,out)
            self.assertFalse(report["changes"])
            self.assertEqual(report["source"],report["output"])

    def test_held_out_main(self):
        # Offline format proof only. Reconstruct the entire later main store
        # in memory using seven observed payloads, including non-control rows.
        # The CLI never exposes arbitrary payload edits.
        for a,b in ((self.earlier,self.current),(self.current,self.earlier)):
            first,_=parse_store(MAIN,a[MAIN])
            last,_=parse_store(MAIN,b[MAIN])
            edits={}
            for old,r in zip(first,last):
                self.assertEqual(identity(old),identity(r))
                if old["raw_le"]==r["raw_le"]:
                    continue
                raw=struct.pack("<I",r["value"]) if r["kind"]=="word32" else payload(r,r["value"])
                edits[identity(r)]=raw
            self.assertEqual(len(edits),7)
            self.assertEqual(patch_store(MAIN,a[MAIN],edits),b[MAIN])

    def test_every_edit_separately(self):
        src=self.current
        spec=inspect(src)
        self.assertEqual(len(spec["controls"]),507)
        for e in spec["controls"]:
            with self.subTest(file=e["file"],key=e["key"]):
                e["new"]=alternate(e)
                out,log=stage(src,spec)
                e["new"]=None
                self.assertEqual([n for n in FILES if src[n]!=out[n]],[e["file"]])
                self.assertEqual([item["key"] for item in log["changes"]],[e["key"]])
                self.assertTrue(log["reverse_verified"])

    def test_combined_and_reread(self):
        src=self.current
        plan=inspect(src)
        for r in plan["controls"]:
            r["new"]=alternate(r)
        data,report=stage(src,plan)
        self.assertEqual(len(report["changes"]),len(plan["controls"]))
        self.assertTrue(all(data[n]==src[n] for n in EXTRA))
        with TemporaryDirectory() as tmp:
            bundle=Path(tmp)/"test.zip"
            write_bundle(bundle,data,report)
            verify_zip(bundle,data,report)
            self.assertEqual(read_snapshot(bundle)[1],data)
            from reference import export
            from validate_export import validate
            out=Path(tmp)/"check"
            export(bundle,out)
            self.assertEqual(validate(bundle,out)[0],12)
