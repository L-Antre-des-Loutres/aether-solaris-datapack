"""Cohérence statique du datapack : JSON valides, références existantes."""
import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA = REPO_ROOT / "data"


def resource_path(rid: str, folder: str, ext: str) -> Path:
    ns, _, path = rid.partition(":")
    return DATA / ns / folder / (path + ext)


class DatapackTest(unittest.TestCase):
    def test_all_json_parse(self):
        files = list(DATA.rglob("*.json"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(f=str(f.relative_to(REPO_ROOT))):
                json.loads(f.read_text(encoding="utf-8"))

    def test_starter_categories(self):
        categories = [json.loads(f.read_text(encoding="utf-8")) for f in DATA.glob("*/starters/*.json")]
        by_name = {c["name"]: c for c in categories}
        self.assertEqual(len(by_name), len(categories), "le nom identifie la catégorie choisie")
        self.assertEqual(set(by_name), {"Cobblemon Royaume de Loutre Mer", "Solstice"})
        for c in categories:
            with self.subTest(category=c["name"]):
                self.assertTrue(c["displayName"].strip())
                self.assertTrue(c["pokemon"])
        self.assertTrue(all("solstice=true" in p.split() for p in by_name["Solstice"]["pokemon"]))

    def test_function_references_exist(self):
        refs = set()
        for f in DATA.rglob("*.mcfunction"):
            refs |= set(re.findall(r"function (aether_solaris:[a-z0-9_/]+)", f.read_text(encoding="utf-8")))
        for tag in (DATA / "minecraft/tags/function").glob("*.json"):
            refs |= {v for v in json.loads(tag.read_text(encoding="utf-8"))["values"]
                     if v.startswith("aether_solaris:")}
        self.assertIn("aether_solaris:load", refs)
        self.assertIn("aether_solaris:tick", refs)
        for ref in sorted(refs):
            with self.subTest(ref=ref):
                self.assertTrue(resource_path(ref, "function", ".mcfunction").is_file(), ref)

    def test_templates_exist(self):
        pool = json.loads((DATA / "aether_solaris/worldgen/template_pool/spawn_lot.json").read_text(encoding="utf-8"))
        locations = [e["element"]["location"] for e in pool["elements"]]
        self.assertEqual(locations, ["aether_solaris:lot"])
        refs = set(locations)
        for f in (DATA / "aether_solaris/function").rglob("*.mcfunction"):
            refs |= set(re.findall(r"place template (\S+)", f.read_text(encoding="utf-8")))
        self.assertGreater(len(refs), 1)
        for ref in sorted(refs):
            with self.subTest(ref=ref):
                self.assertTrue(resource_path(ref, "structure", ".nbt").is_file(), ref)

    def test_worldgen_links(self):
        structure_set = json.loads((DATA / "aether_solaris/worldgen/structure_set/spawn_lot.json").read_text(encoding="utf-8"))
        self.assertEqual(structure_set["structures"][0]["structure"], "aether_solaris:spawn_lot")
        structure = json.loads((DATA / "aether_solaris/worldgen/structure/spawn_lot.json").read_text(encoding="utf-8"))
        self.assertEqual(structure["biomes"], "#aether_solaris:has_structure/spawn_lot")
        self.assertTrue(resource_path(structure["start_pool"], "worldgen/template_pool", ".json").is_file())
        # rayon max + noyau d'adaptation du terrain (12) <= 128
        self.assertLessEqual(structure["max_distance_from_center"] + 12, 128)
        tag = json.loads((DATA / "aether_solaris/tags/worldgen/structure/spawn_lot.json").read_text(encoding="utf-8"))
        self.assertEqual(tag["values"], ["aether_solaris:spawn_lot"])
        loot = json.loads((DATA / "aether_solaris/loot_table/locate_lot.json").read_text(encoding="utf-8"))
        self.assertEqual(loot["pools"][0]["entries"][0]["functions"][0]["destination"], "aether_solaris:spawn_lot")
        # un repère écarté (site hors océan) ne doit jamais être rendu à nouveau par la carte
        self.assertTrue(loot["pools"][0]["entries"][0]["functions"][0]["skip_existing_chunks"])

    def test_ocean_biomes_without_frozen_ones(self):
        tag = json.loads((DATA / "aether_solaris/tags/worldgen/biome/has_structure/spawn_lot.json").read_text(encoding="utf-8"))
        values = tag["values"]
        self.assertIn("minecraft:ocean", values)
        self.assertIn("minecraft:deep_ocean", values)
        self.assertFalse([v for v in values if "frozen" in v])
        self.assertTrue(all(v.endswith("ocean") for v in values))

    def test_block_tags_used_by_the_site_check_exist(self):
        refs = set()
        for f in (DATA / "aether_solaris/function").rglob("*.mcfunction"):
            refs |= set(re.findall(r"#(aether_solaris:[a-z0-9_/]+) run return fail", f.read_text(encoding="utf-8")))
        refs.discard("aether_solaris:has_structure/spawn_lot")
        for ref in sorted(refs):
            with self.subTest(ref=ref):
                self.assertTrue(resource_path(ref, "tags/block", ".json").is_file(), ref)

    def test_ocean_lot_leaves_the_sea_untouched(self):
        structure = json.loads((DATA / "aether_solaris/worldgen/structure/spawn_lot.json").read_text(encoding="utf-8"))
        self.assertEqual(structure["terrain_adaptation"], "none")


if __name__ == "__main__":
    unittest.main()
