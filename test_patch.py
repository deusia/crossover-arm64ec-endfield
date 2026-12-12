"""Offline tests, including optional checks on a licensed local installation."""
import unittest
import os
from pathlib import Path
import patch


def target(pc, imm, bits):
    sign = 1 << (bits - 1)
    return pc + 4 * ((imm & (sign-1)) - (imm & sign))


class PatchTests(unittest.TestCase):
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):
            patch.transform(b"not the supported DLL")

    def test_reject_bad_branch(self):
        for dest in [-1048580, 3, 1048576]:
            with self.assertRaises(ValueError):
                patch.displacement(0, dest, 19)

    def test_native_runtime(self):
        dll = Path(os.getenv("CX_APP", str(patch.APP))) / patch.DLL
        if not dll.is_file():
            self.skipTest("Set CX_APP to test the local ARM Preview")
        before = dll.read_bytes()
        after = patch.transform(before)
        self.assertEqual(len(before), len(after))
        self.assertEqual(patch.digest(after), patch.FIXED)
        with self.assertRaises(ValueError):
            patch.transform(after)
        changed = {i for i in range(0, len(after), 4) if after[i:i+4] != before[i:i+4]}
        self.assertEqual(changed, set(patch.LOOKUPS) | {patch.WALK, patch.PAD, patch.PAD+4, patch.PAD+8})
        for pos in patch.LOOKUPS:
            self.assertEqual(patch.word(before, pos) & 1023, patch.word(after, pos) & 1023)
            self.assertEqual(patch.word(after, pos) >> 10, 0xd352b800 >> 10)
        at = lambda pc: patch.word(after, pc)
        self.assertEqual(target(patch.WALK, at(patch.WALK), 26), patch.PAD)
        self.assertEqual(at(patch.PAD) & 0xff00001f, 0xb4000000)
        self.assertEqual(target(patch.PAD, at(patch.PAD) >> 5, 19), patch.EXIT)
        self.assertEqual(at(patch.PAD+4), patch.word(before, patch.WALK))
        self.assertEqual(target(patch.PAD+8, at(patch.PAD+8), 26), patch.WALK+4)


if __name__ == "__main__":
    unittest.main()
