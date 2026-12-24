"""Run with Python 3.9+ from the decoder folder. No private files needed."""
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
from match_controls import match
from read_player import collect, MAIN, PM, TEXTS, parse, snapshot, val, make

def rec(num,scope,tag,value):
    return struct.pack("<IBHHBB",num,scope,1,2,tag,len(value))+value

def frame(*records):
    return b"\1"+b"".join(records)+bytes(4)

def capture(a,b,count):
    # The first string changes size. The switch below it moves. PM uses the same ID and a different type.
    raw=frame(rec(1,0,9,b"immediately\0" if a else b"off\0"),
              rec(2,1,1,bytes([not b])),rec(3,0,6,struct.pack("<i",count)))
    peer=frame(rec(2,1,9,b"on\0" if a else b"off\0"))
    line=b"1\n//\n// Audio\n\n// Demo switch\nExample@0;1;2 = "+(b"true" if a else b"false")+b" // options\n"
    return snapshot({MAIN:raw, PM:peer, TEXTS[0]:line},"Input")

class ReaderTests(unittest.TestCase):
    def test_cases(self):
        captures=[capture(a,b,i) for i,(a,b) in enumerate([(0,0),(0,0),(1,0),(0,1),(1,1),(0,0)])]
        result=match({"first":"101","second":"011","unknown":"110"},captures)
        rows=result["controls"]
        self.assertEqual(rows["first"]["status"],"ambiguous")
        self.assertEqual({x["file"] for x in rows["first"]["fields"]},{MAIN,PM,TEXTS[0]})
        self.assertEqual(rows["second"]["status"],"single candidate")
        self.assertEqual(rows["second"]["fields"][0]["values"],["true","true","true","false","false","true"])
        self.assertEqual(rows["unknown"]["status"],"no match")
        self.assertEqual(result["other_changes"][0]["pattern"],"drift")
        with self.assertRaises(ValueError):
            match({"first":"101","dup":"101"},captures)
        with self.assertRaises(ValueError):
            match({"none":"000"},captures)
        captures[2][MAIN][0]["00000002@1"]["A"]=4
        with self.assertRaises(ValueError):
            match({"second":"011"},captures)

    def test_text(self):
        r=capture(0,0,0)[TEXTS[0]][0]["Example@0"]
        self.assertEqual((r["group"],r["note"],r["hint"],r["value"]),("Audio","Demo switch","options","false"))
        for data in (b"1\nbad\n",b"1\nabc@0;3;4 = 1\nabc@0;3;4 = 2\n",bytes(64)):
            with self.assertRaises(ValueError):
                parse(TEXTS[0],data,"Input")

    def test_float(self):
        for x in (100.0,3.96,0.007,1.33333337,123456.78,-0.0,0.000001,0.89):
            packed=struct.pack("<f",x)
            r=parse(MAIN,frame(rec(33,0,8,packed)),"Input")[0]["00000021@0"]
            self.assertEqual(struct.pack("<f",float(val(r))),packed)

    def test_archive(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/"input.zip"
            with zipfile.ZipFile(path,"w") as z:
                z.writestr("a/"+MAIN,frame(rec(1,0,1,b"\0")))
                z.writestr("a/unrelated.txt","ignored")
            self.assertEqual(list(collect(path)["Input"]),[MAIN])
            out=path.with_suffix(".txt")
            with self.assertRaises(ValueError):
                make(path,out)
            self.assertFalse(out.exists())
            with zipfile.ZipFile(path,"a") as z:
                z.writestr("other/"+MAIN,frame(rec(1,0,1,b"\0")))
            with self.assertRaises(ValueError):
                collect(path)

if __name__=="__main__":
    unittest.main()
