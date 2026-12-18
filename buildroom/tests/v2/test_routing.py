import json
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "connector"))
import server


class Routing(unittest.TestCase):
    def test_card_contract(self):
        catalog = (ROOT / "connector/guide.html").read_text()
        def data(key):
            return json.loads(catalog.split("const "+key+" = ")[1].split(";\n")[0])
        skills = server.Content(ROOT / "skills", "").skills()
        self.assertEqual(len(data("TOOLS")), len(skills))
        checks = [(r[1], phrase) for r in data("TOOLS") for phrase in [r[3], data("TOOLS_ES")[r[1]][0]]]
        checks += [(slug, phrase) for slug, *phrases in data("ENTRY") for phrase in phrases]
        for slug, phrase in checks:
            with self.subTest(phrase=phrase):
                result = server.find_sessions(phrase, skills, server.alike_groups(), server.need_rules(), skips=server.skip_rules())
                self.assertEqual(result[0]["skill"], "buildroom-"+slug)

if __name__ == "__main__":
    unittest.main()
