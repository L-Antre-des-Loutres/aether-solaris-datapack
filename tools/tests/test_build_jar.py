import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from build_jar import build_jar, build_zip  # noqa: E402

VERSION = json.loads((REPO_ROOT / "fabric.mod.json").read_text(encoding="utf-8"))["version"]


def contents(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


class BuildTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_jar_contains_only_pack_files(self):
        jar = build_jar(REPO_ROOT, self.tmp)
        names = set(contents(jar))
        self.assertEqual(jar.name, f"aether-solaris-{VERSION}.jar")
        self.assertIn("fabric.mod.json", names)
        self.assertIn("pack.mcmeta", names)
        self.assertIn("data/cobblemon/starters/rlm.json", names)
        self.assertIn("assets/aether_solaris/lang/fr_fr.json", names)
        self.assertFalse([n for n in names if n.startswith(("tools/", "docs/", ".git", ".idea", "build/"))])
        self.assertFalse([n for n in names if "\\" in n])
        self.assertFalse([n for n in names if n.endswith(".bbmodel")])

    def test_zip_is_the_jar_without_the_mod_manifest(self):
        pack = build_zip(REPO_ROOT, self.tmp)
        self.assertEqual(pack.name, f"aether-solaris-{VERSION}.zip")
        expected = contents(build_jar(REPO_ROOT, self.tmp))
        del expected["fabric.mod.json"]
        self.assertEqual(contents(pack), expected)

    def test_release_version_replaces_the_one_of_the_manifest(self):
        jar = build_jar(REPO_ROOT, self.tmp, "9.8.7-beta.1")
        self.assertEqual(jar.name, "aether-solaris-9.8.7-beta.1.jar")
        self.assertEqual(json.loads(contents(jar)["fabric.mod.json"])["version"], "9.8.7-beta.1")

    def test_invalid_version_is_refused(self):
        for version in ("latest", "v1.2.3", "1.2", "1.2.3/x"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                build_zip(REPO_ROOT, self.tmp, version)


if __name__ == "__main__":
    unittest.main()
