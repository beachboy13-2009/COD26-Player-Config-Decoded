"""Historical DLog interpretation on synthetic records, including schema drift."""
import unittest
from structures import inspect_profile


class DLogTests(unittest.TestCase):
    def decode(self, value, **overrides):
        row = dict(file="g.cod26.1.0.b", section=1, key="4772421C@0", kind="i32", tag="0x06",
                   length=4, A=6165, B=19513, value=value, raw_le=value.to_bytes(4, "little", signed=True).hex())
        return inspect_profile({**row, **overrides}, {}).get("historical_dlog")

    def test_single_and_combined(self):
        self.assertEqual(self.decode(0)["flags"], [])
        self.assertEqual(self.decode(1 << 2)["flags"], [dict(bit=2, group="Graphics")])
        low = self.decode((1 << 4) - 1)
        self.assertEqual([f["group"] for f in low["flags"]],
                         ["Keyboard & Mouse", "Controller / Gamepad Swap", "Graphics", "Audio"])
        self.assertEqual(low["confidence"], "historical candidate")
        self.assertEqual(len(self.decode(127)["flags"]), 7)
        self.assertEqual(self.decode(257)["unknown_mask"], 256)
        self.assertIsNone(self.decode(-1))

    def test_scope_and_signature(self):
        for field, other in dict(file="g.cod26.pm.1.0.b", section=2, key="4772421C@1",
                                 kind="word32", tag="0x07", length=8, A=0, B=1).items():
            self.assertIsNone(self.decode(1, **{field: other}), field)
