from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/hbac"))
from kit_recipe import kit_preview


class SingleRecipeTest(unittest.TestCase):
    def test_preserves_full_name_program_and_multiple_hops(self):
        source = {"name": "Weißbier mit langem Namen", "style": {"name": "Weizen"}, "boilTime": 75,
                  "mash": {"steps": [{"stepTemp": 61.5, "stepTime": 29.5}] * 6},
                  "hops": [{"name": h, "use": "Boil", "time": 15, "amount": amt, "alpha": 5}
                           for h, amt in [("A", 27), ("B", 12)]]}
        item = kit_preview(source, "recipes", "source")["kit_record"]
        self.assertEqual(item["name"], source["name"])
        self.assertEqual(len(item["brew"]["rests"]), 6)
        self.assertEqual(item["brew"]["rests"][0]["temperature"], 61.5)
        self.assertEqual([h["amount"] for h in item["brew"]["boils"][0]["hops"]], [27, 12])
        self.assertFalse({"uuid", "revision"} & item.keys())

    def test_manual_sparge_is_not_a_device_rest(self):
        source = {"name":"A", "boilTime":60, "mash":{"steps":[
            {"stepTemp":62, "stepTime":30}, {"name":"Sparge", "stepTemp":78, "stepTime":1}]}}
        preview = kit_preview(source, "recipes", "s", 45, ["rest","manual_sparge"])
        self.assertEqual(preview["not_transferred"], ["Sparge"])
        self.assertEqual(len(preview["kit_record"]["brew"]["rests"]), 1)
