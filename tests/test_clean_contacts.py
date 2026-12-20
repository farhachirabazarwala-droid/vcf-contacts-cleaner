import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from clean_contacts import parse_vcf, clean, get, write_vcf

EXAMPLE = os.path.join(os.path.dirname(__file__), "..",
                       "examples", "messy-contacts.vcf")

class TestClean(unittest.TestCase):
    def setUp(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            self.cards = parse_vcf(f.read())
        self.cleaned, self.dups = clean(self.cards)

    def test_counts(self):
        self.assertEqual(len(self.cards), 5)
        self.assertEqual(len(self.cleaned), 3)
        self.assertEqual(len(self.dups), 2)

    def test_phone_formats_match(self):
        # +91 98765 43210 and 09876543210 are the same person
        aarav = [c for c in self.cleaned if get(c, "FN") == ["Aarav Shah"]]
        self.assertEqual(len(aarav), 1)
        self.assertEqual(len(get(aarav[0], "TEL")), 1)
        self.assertEqual(get(aarav[0], "EMAIL"), ["aarav@example.com"])

    def test_merge_keeps_all_fields(self):
        priya = [c for c in self.cleaned
                 if get(c, "EMAIL") == ["priya@example.com"]]
        self.assertEqual(len(priya), 1)
        self.assertEqual(len(get(priya[0], "TEL")), 1)

    def test_round_trip(self):
        again = parse_vcf(write_vcf(self.cleaned))
        self.assertEqual(len(again), 3)

if __name__ == "__main__":
    unittest.main()
