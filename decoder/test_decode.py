"""Synthetic tests. No player files required."""
import tempfile
import struct
import unittest
import zlib
from pathlib import Path
from decode import read
from isolate import isolate


def rec(num,scope,tag,value):
    return struct.pack("<IBHHBB",num,scope,1,2,tag,len(value))+value


def profile(*records):
    return bytes([1])+b"".join(records)+bytes(4)


class Tests(unittest.TestCase):
    def test_sections(self):
        src=profile(rec(3,0,11,bytes(8)),rec(4,0,9,b"wide\0"))+profile(rec(4,1,8,struct.pack("<f",1.5)))
        r,n=read("g.cod26.1.0.b",src,"Input")
        self.assertEqual((n,len(r),r[-1]["value"],r[-1]["offset"]),(2,3,1.5,52))
        self.assertEqual(r[0]["raw_le"],"00"*8)
        self.assertEqual(r[1]["value"],"wide")
        self.assertNotEqual(r[1]["key"],r[2]["key"])

    def test_bad(self):
        r=rec(4,0,8,bytes(4))
        for bad in [bytes(40),profile(r)[:-1],profile(r,r),profile(rec(4,0,12,b"x")),profile(rec(4,0,9,b"x"))]:
            with self.assertRaises((ValueError,struct.error)):
                read("g.cod26.1.0.b",bad,"Input")

    def test_marker(self):
        rows,_=read("g.cod25.1.0.m",bytes(2),"Input")
        self.assertEqual(rows[0]["value"],0)
        with self.assertRaises(ValueError):
            read("g.cod25.1.0.m",bytes([0,1]),"Input")

    def test_container(self):
        body=b"vs"+bytes([8])+bytes(500)
        blob=struct.pack("<4sIII",b"lddc",2,len(body),zlib.crc32(body))+body
        entries,_=read("favoritesettings.cod26.2.cdb",blob,"Input")
        self.assertEqual(len(entries),66)
        with self.assertRaises(ValueError):
            read("favoritesettings.cod26.2.cdb",blob[:-1]+bytes([3]),"Input")

    def test_reversible(self):
        with tempfile.TemporaryDirectory() as root:
            paths=[]
            for j,v in enumerate([1.0,1.1,1.0]):
                p=Path(root)/str(j)/"g.cod26.1.0.b"
                p.parent.mkdir()
                p.write_bytes(profile(rec(123,1,8,struct.pack("<f",v)),rec(414,0,6,struct.pack("<i",j))))
                paths.append(p)
            output=isolate(paths)
            self.assertEqual([r["key"] for r in output["reversible"]],["0000007B@1"])
            self.assertEqual(output["other_changes"],["0000019E@0"])


if __name__=="__main__":
    unittest.main()
