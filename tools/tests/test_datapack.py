"""Cohérence statique du datapack : JSON valides, références existantes."""
import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA = REPO_ROOT / "data"
ASSETS = REPO_ROOT / "assets"


def resource_path(rid: str, folder: str, ext: str) -> Path:
    ns, _, path = rid.partition(":")
    return DATA / ns / folder / (path + ext)


class DatapackTest(unittest.TestCase):
    def test_all_json_parse(self):
        files = [*DATA.rglob("*.json"), *ASSETS.rglob("*.json")]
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

    def test_trainers(self):
        root = DATA / "aether_solaris/cobblemontrainers/trainers"
        trainers = {f.relative_to(root).with_suffix("").as_posix(): json.loads(f.read_text(encoding="utf-8"))
                    for f in root.rglob("*.json") if f.name not in ("category.json", "pack.json")}
        self.assertIn("rivals/theo_1", trainers)
        for trainer_id, trainer in trainers.items():
            with self.subTest(trainer=trainer_id):
                self.assertTrue(trainer["name"].strip())
                self.assertLessEqual(len(trainer["team"]), 6)
                # équipe à faire : le combat reste masqué du Battle Phone, puis « listed » est à retirer
                self.assertEqual(trainer.get("progress", {}).get("listed", True), bool(trainer["team"]))
                # un ID inconnu verrouille le dresseur pour toujours
                self.assertLessEqual(set(trainer.get("requires", {}).get("defeated", [])), set(trainers))
        # la forme passe par « Aspects: » : un suffixe Showdown (Turtwig-Solstice) n'est pas lu
        first = trainers["rivals/theo_1"]["team"][0].split("\n")
        self.assertTrue(first[0].startswith("Turtwig"))
        self.assertIn("Aspects: solstice", first)
        # sur l'épaule, la forme s'écrit comme pour /pokespawn, pas avec « Aspects: »
        self.assertEqual(trainers["rivals/theo_1"]["cosmetics"]["leftShoulder"], "turtwig solstice=true")

    def test_trainer_texts_are_translated(self):
        root = DATA / "aether_solaris/cobblemontrainers/trainers"
        used = set()
        for f in root.rglob("*.json"):
            content = json.loads(f.read_text(encoding="utf-8"))
            used |= {content[key] for key in ("name",) if key in content}
            used |= set(content.get("messages", {}).values())
            used |= {content["requires"]["message"]} if "message" in content.get("requires", {}) else set()
        self.assertTrue(used)
        for lang in ("fr_fr", "en_us"):
            texts = json.loads((ASSETS / f"aether_solaris/lang/{lang}.json").read_text(encoding="utf-8"))
            with self.subTest(lang=lang):
                self.assertEqual(set(texts), used)
                self.assertTrue(all(text.strip() for text in texts.values()))
                # un combat jouable ne doit plus avoir de dialogue à faire
                for f in root.rglob("theo_*.json"):
                    trainer = json.loads(f.read_text(encoding="utf-8"))
                    if trainer["team"]:
                        todo = [key for key in trainer["messages"].values() if texts[key].startswith("TODO")]
                        self.assertEqual(todo, [], f.stem)

    def test_battle_music_exists(self):
        """Une clé ou un fichier absent, et le combat est muet."""
        sounds = json.loads((ASSETS / "aether_solaris/sounds.json").read_text(encoding="utf-8"))
        used = set()
        for f in (DATA / "aether_solaris/cobblemontrainers/trainers").rglob("*.json"):
            music = json.loads(f.read_text(encoding="utf-8")).get("battle", {}).get("music")
            used |= {music} if music else set()
        self.assertEqual(used, {f"aether_solaris:{key}" for key in sounds})
        for key, sound in sounds.items():
            for entry in sound["sounds"]:
                with self.subTest(sound=key):
                    self.assertTrue(entry["stream"], "sans stream, tout le morceau est chargé en mémoire")
                    namespace, _, path = entry["name"].partition(":")
                    self.assertEqual((ASSETS / namespace / f"sounds/{path}.ogg").read_bytes()[:4], b"OggS")

    def test_trainer_model(self):
        """Du skin du dresseur aux os animés : une référence cassée donne un modèle de secours en jeu."""
        npcs = ASSETS / "aether_solaris/bedrock/npcs"
        resolver = json.loads((npcs / "variations/theo/0_theo.json").read_text(encoding="utf-8"))
        for f in (DATA / "aether_solaris/cobblemontrainers/trainers/rivals").glob("theo_*.json"):
            with self.subTest(trainer=f.stem):
                skin = json.loads(f.read_text(encoding="utf-8"))["skin"]
                self.assertEqual(skin, {"type": "model", "value": resolver["name"]})
        variation = resolver["variations"][0]
        self.assertTrue((ASSETS / variation["texture"].replace(":", "/")).is_file())
        geometry = json.loads((npcs / f"models/{variation['model'].partition(':')[2]}.json").read_text(encoding="utf-8"))
        bones = {bone["name"] for bone in geometry["minecraft:geometry"][0]["bones"]}
        # os attendus par Cobblemon Trainers pour la tenue du dresseur
        self.assertLessEqual({"head", "torso", "arm_right", "arm_left", "leg_right", "leg_left"}, bones)
        poser = (npcs / f"posers/{variation['poser'].partition(':')[2]}.json").read_text(encoding="utf-8")
        used = set(re.findall(r"q\.bedrock(?:_primary|_quirk)?\('(\w+)', '(\w+)'", poser))
        quirks = {(group, name) for group, names in re.findall(r"q\.bedrock_quirk\('(\w+)', q\.array\(([^)]*)\)", poser)
                  for name in re.findall(r"'(\w+)'", names)}
        self.assertTrue(used and quirks)
        used |= quirks
        for group, name in sorted(used):
            with self.subTest(animation=name):
                animations = json.loads((npcs / f"animations/{group}.animation.json").read_text(encoding="utf-8"))["animations"]
                animation = animations[f"animation.{group}.{name}"]
                self.assertLessEqual(set(animation["bones"]), bones)
                if (group, name) in quirks:  # ajouté à la pose : sans départ et retour à zéro, il y a un à-coup
                    for channel in (c for bone in animation["bones"].values() for c in bone.values()):
                        for key in (min(channel, key=float), max(channel, key=float)):
                            value = channel[key]
                            self.assertEqual(value["post"] if isinstance(value, dict) else value, [0, 0, 0])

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
