"""Wiki : chaque personnage a sa page dans les deux langues, et les liens mènent quelque part."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

import wiki  # noqa: E402


class Names(dict):
    """Remplace les noms officiels de Cobblemon, téléchargés à la publication."""

    def __missing__(self, key):
        return key.removesuffix(".name").split(".")[-1]

    def __or__(self, other):
        return Names({**self, **other})


class WikiTest(unittest.TestCase):
    def setUp(self):
        self.pages = wiki.build(lambda code: Names())

    def test_every_rival_has_a_page_in_both_languages(self):
        rivals = {re.sub(r"_\d+$", "", f.stem) for f in (wiki.TRAINERS / "rivals").glob("*_*.json")}
        self.assertTrue(rivals)
        for docs in ("docs", "docs/en"):
            with self.subTest(docs=docs):
                self.assertEqual({f.stem for f in (REPO_ROOT / docs / "personnages").glob("*.md")}, rivals)

    def test_page_names_are_unique(self):
        names = [Path(path).name for path in self.pages if not Path(path).name.startswith("_")]
        self.assertEqual(len(names), len(set(names)))

    def test_links_and_images_exist(self):
        targets = {Path(path).stem for path in self.pages}
        for path, content in self.pages.items():
            for link in re.findall(re.escape(wiki.WIKI_URL) + r"/([^)\"]+)", content):
                with self.subTest(page=path, link=link):
                    if link.startswith("images/"):
                        self.assertTrue((wiki.IMAGES / link.removeprefix("images/")).is_file())
                    else:
                        self.assertIn(link, targets)

    def test_battles_follow_the_trainers(self):
        page = self.pages["Théo.md"]
        ready = [f for f in (wiki.TRAINERS / "rivals").glob("theo_*.json") if wiki.read_json(f)["team"]]
        self.assertEqual(page.count("### Combat "), len(ready), "un combat sans équipe n'est pas annoncé")
        self.assertIn("| [turtwig Solstice](", page)
        self.assertIn("Débloqué après une victoire contre Théo (combat 1).", page)
        self.assertIn("| luxio | 18 |", page)
        self.assertRegex(page, r"\| \[grotle Solstice\]\([^)]+\) \| 20 \|")

    def test_handwritten_pages_are_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Notes.md").write_text("à moi", encoding="utf-8")
            (folder / "Home.md").write_text("Welcome to the wiki!", encoding="utf-8")
            (folder / "Ancien.md").write_text(wiki.FRENCH.mark, encoding="utf-8")
            wiki.write(self.pages, folder)
            wiki.write(self.pages, folder)
            self.assertEqual((folder / "Notes.md").read_text(encoding="utf-8"), "à moi")
            self.assertEqual((folder / "Home.md").read_text(encoding="utf-8"), self.pages["Home.md"])
            self.assertFalse((folder / "Ancien.md").exists())
            self.assertTrue((folder / "images/theo.png").is_file())


if __name__ == "__main__":
    unittest.main()
