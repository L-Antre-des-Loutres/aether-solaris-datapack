import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from sync_dev import read_worlds, sync  # noqa: E402


class SyncTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "repo"
        self.world = Path(self._tmp.name) / "monde"
        (self.repo / "data/a").mkdir(parents=True)
        (self.repo / "fabric.mod.json").write_text(json.dumps({"id": "pack", "version": "1.0.0"}))
        for name in ("pack.mcmeta", "LICENSE", "data/a/un.json", "data/a/deux.json"):
            (self.repo / name).write_text(name)
        (self.world / "datapacks/autre").mkdir(parents=True)
        (self.world / "datapacks/autre/pack.mcmeta").write_text("autre")
        (self.world / "level.dat").write_bytes(b"")
        self.pack = self.world / "datapacks/pack"

    def files(self):
        return {p.relative_to(self.pack).as_posix() for p in self.pack.rglob("*") if p.is_file()}

    def test_mirrors_additions_changes_and_removals(self):
        self.assertEqual(sync(self.repo, self.world), 4)
        self.assertEqual(self.files(), {"pack.mcmeta", "LICENSE", "data/a/un.json", "data/a/deux.json"})
        self.assertEqual(sync(self.repo, self.world), 0)
        (self.repo / "data/a/un.json").write_text("change")
        (self.repo / "data/a/deux.json").unlink()
        self.assertEqual(sync(self.repo, self.world), 2)
        self.assertEqual((self.pack / "data/a/un.json").read_text(), "change")
        self.assertEqual(self.files(), {"pack.mcmeta", "LICENSE", "data/a/un.json"})

    def test_other_datapacks_are_left_alone(self):
        sync(self.repo, self.world)
        self.assertEqual((self.world / "datapacks/autre/pack.mcmeta").read_text(), "autre")

    def test_refuses_a_folder_that_is_not_a_world(self):
        (self.world / "level.dat").unlink()
        with self.assertRaises(FileNotFoundError):
            sync(self.repo, self.world)
        self.assertFalse(self.pack.exists())

    def test_worlds_file(self):
        listing = Path(self._tmp.name) / "mondes"
        self.assertEqual(read_worlds(listing), [])
        listing.write_text("# commentaire\n\nC:/un monde\n", encoding="utf-8")
        self.assertEqual(read_worlds(listing), [Path("C:/un monde")])


if __name__ == "__main__":
    unittest.main()
