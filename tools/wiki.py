"""Génère le wiki GitHub : une page par personnage, en français et en anglais.

Usage : python tools/wiki.py <dossier du wiki>

L'histoire d'un personnage est écrite à la main dans docs/personnages/<id>.md (et
docs/en/personnages/<id>.md) ; son premier paragraphe sert de résumé sur l'accueil. Le nom, la
citation et les combats viennent des dresseurs <id>_1.json, <id>_2.json... et des fichiers de
langue : ils suivent donc le jeu. Son portrait est media/wiki/personnages/<id>.png (facultatif).

Les pages générées commencent par une marque et sont réécrites à chaque fois. Les autres pages du
wiki ne sont jamais modifiées. GitHub ignore les dossiers dans l'adresse des pages : une page
française et une page anglaise ne doivent jamais porter le même nom.
"""
import json
import re
import shutil
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINERS = REPO_ROOT / "data/aether_solaris/cobblemontrainers/trainers"
IMAGES = REPO_ROOT / "media/wiki/personnages"
WIKI_URL = "https://github.com/L-Antre-des-Loutres/aether-solaris-datapack/wiki"
SOLSTICE_WIKI_URL = "https://github.com/L-Antre-des-Loutres/cobblemon-solstice/wiki"
COBBLEMON_LANG_URL = ("https://gitlab.com/cable-mc/cobblemon/-/raw/1.8.4"
                      "/common/src/main/resources/assets/cobblemon/lang")
DEFAULT_PAGE = "Welcome to the "  # page d'accueil créée par GitHub


@dataclass(frozen=True)
class Language:
    code: str
    folder: str  # dossier des pages dans le wiki
    docs: str  # dossier des textes écrits à la main
    mark: str
    home: str  # nom de la page d'accueil
    page: str  # nom de la page d'un personnage
    solstice_page: str  # nom de la page d'un Pokémon sur le wiki de Cobblemon Solstice
    words: dict


FRENCH = Language(
    "fr_fr", ".", "docs", "<!-- Page générée automatiquement : les modifications faites ici seront perdues. -->",
    "Home", "{}", "{}", {
        "home": "Accueil", "characters": "Personnages",
        "intro": "Les histoires des personnages d'**Aether Solaris**, le datapack du modpack Cobblemon Aether Solaris.",
        "battles": "Ses combats", "battle": "Combat {}", "after": "Débloqué après une victoire contre {}.",
        "ref": "{} (combat {})", "pokemon": "Pokémon", "level": "Niveau", "moves": "Capacités", "quote": "« {} »", "solstice": "{} Solstice",
    })
ENGLISH = Language(
    "en_us", "en", "docs/en", "<!-- Automatically generated page: changes made here will be lost. -->",
    "English Wiki", "Story of {}", "Solstice {}", {
        "home": "Home", "characters": "Characters",
        "intro": "The stories of the characters of **Aether Solaris**, the datapack of the Cobblemon Aether Solaris modpack.",
        "battles": "Battles", "battle": "Battle {}", "after": "Unlocked by winning against {}.",
        "ref": "{} (battle {})", "pokemon": "Pokémon", "level": "Level", "moves": "Moves", "quote": "“{}”", "solstice": "Solstice {}",
    })
LANGUAGES = (FRENCH, ENGLISH)
MARKS = tuple(lang.mark for lang in LANGUAGES)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def download_texts(code: str) -> dict:
    """Noms officiels des Pokémon et des capacités, que le dépôt ne contient pas."""
    with urllib.request.urlopen(f"{COBBLEMON_LANG_URL}/{code}.json", timeout=60) as response:
        return json.load(response)


def url(page: str) -> str:
    return f"{WIKI_URL}/{page.replace(' ', '-')}"


def characters() -> dict[str, list[tuple[str, dict]]]:
    """Les combats de chaque personnage qui a une page, dans l'ordre : {id: [(id du dresseur, dresseur)]}."""
    found = {}
    for story in sorted((REPO_ROOT / FRENCH.docs / "personnages").glob("*.md")):
        battles = [(int(match[1]), path) for path in TRAINERS.rglob(f"{story.stem}_*.json")
                   if (match := re.fullmatch(re.escape(story.stem) + r"_(\d+)", path.stem))]
        if not battles:
            raise ValueError(f"aucun dresseur {story.stem}_1.json pour {story.name}")
        trainers = [(path.relative_to(TRAINERS).with_suffix("").as_posix(), read_json(path))
                    for _, path in sorted(battles)]
        # un combat sans équipe est encore en préparation : il n'est pas annoncé
        found[story.stem] = [(trainer_id, trainer) for trainer_id, trainer in trainers if trainer["team"]]
    return found


def pokemon_row(entry: str, trainer: dict, lang: Language, texts: dict) -> str:
    lines = entry.split("\n")
    # « Surnom (Espèce) (M) @ Objet » : seule l'espèce compte ici
    name = re.sub(r"\s*\([MF]\)$", "", lines[0].split("@")[0].strip())
    species = re.sub(r"^.*\((.+)\)$", r"\1", name)
    identify = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    label = texts[f"cobblemon.species.{identify(species)}.name"]
    if any(line.startswith("Aspects:") and "solstice" in line for line in lines):
        page = lang.solstice_page.format(label).replace(" ", "-")
        label = f"[{lang.words['solstice'].format(label)}]({SOLSTICE_WIKI_URL}/{page})"
    level = next((line.split(":")[1].strip() for line in lines if line.startswith("Level:")), trainer["battle"]["level"])
    moves = ", ".join(texts[f"cobblemon.move.{identify(line[1:])}"] for line in lines if line.startswith("-"))
    return f"| {label} | {level} | {moves} |"


def character_page(battles: list, story: str, image: str, lang: Language, texts: dict, numbers: dict) -> str:
    words = lang.words
    summary, _, body = story.strip().partition("\n\n")
    quote = texts[battles[0][1]["messages"]["greeting"]]
    parts = [summary, image, "> " + words["quote"].format(quote), body, f"## {words['battles']}"]
    for number, (_, trainer) in enumerate(battles, 1):
        parts.append(f"### {words['battle'].format(number)}")
        required = [words["ref"].format(texts[numbers[t][0]], numbers[t][1])
                    for t in trainer.get("requires", {}).get("defeated", [])]
        if required:
            parts.append(words["after"].format(", ".join(required)))
        parts.append("\n".join([f"| {words['pokemon']} | {words['level']} | {words['moves']} |", "| --- | --- | --- |"]
                               + [pokemon_row(entry, trainer, lang, texts) for entry in trainer["team"]]))
    return "\n\n".join(part for part in parts if part)


def build(texts_of=download_texts) -> dict[str, str]:
    """Toutes les pages du wiki : {chemin du fichier: contenu}."""
    people = characters()
    numbers = {trainer_id: (trainer["name"], number) for battles in people.values()
               for number, (trainer_id, trainer) in enumerate(battles, 1)}
    switch = " · ".join(f"[{name}]({url(lang.home)})" for name, lang in (("Français", FRENCH), ("English", ENGLISH)))
    pages = {}
    for lang in LANGUAGES:
        texts = texts_of(lang.code) | read_json(REPO_ROOT / f"assets/aether_solaris/lang/{lang.code}.json")
        words, home, menu = lang.words, [], []

        def add(name: str, content: str) -> None:
            path = (Path(lang.folder) / f"{name.replace(' ', '-')}.md").as_posix()
            pages[path] = f"{lang.mark}\n\n{content.strip()}\n"

        for person, battles in people.items():
            story = (REPO_ROOT / lang.docs / f"personnages/{person}.md").read_text(encoding="utf-8")
            name = texts[battles[0][1]["name"]]
            page = lang.page.format(name)
            picture = (IMAGES / f"{person}.png").is_file()
            image = f'<img src="{WIKI_URL}/images/{person}.png" alt="{name}" width="{{}}">' if picture else ""
            add(page, switch + "\n\n" + character_page(battles, story, image.format(260), lang, texts, numbers))
            summary = " ".join(story.strip().partition("\n\n")[0].split())
            thumbnail = f'<a href="{url(page)}">{image.format(120)}</a>' if picture else ""
            home.append(f"| {thumbnail} | **[{name}]({url(page)})**<br>{summary} |")
            menu.append(f"- [{name}]({url(page)})")
        add(lang.home, "\n\n".join([switch, words["intro"], f"## {words['characters']}",
                                    "\n".join(["| | |", "| :---: | --- |"] + home)]))
        add("_Sidebar", "\n\n".join([switch, f"[{words['home']}]({url(lang.home)})", f"**{words['characters']}**",
                                     "\n".join(menu)]))
        add("_Footer", (REPO_ROOT / lang.docs / "footer.md").read_text(encoding="utf-8"))
    return pages


def write(pages: dict[str, str], wiki: Path) -> None:
    for old in wiki.rglob("*.md"):
        if old.read_text(encoding="utf-8").startswith(MARKS):
            old.unlink()
    for name, content in pages.items():
        path = wiki / name
        if path.exists() and not path.read_text(encoding="utf-8").startswith(DEFAULT_PAGE):
            print(f"page écrite à la main, laissée telle quelle : {name}", file=sys.stderr)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    for image in IMAGES.glob("*.png"):
        (wiki / "images").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image, wiki / "images" / image.name)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    wiki = Path(sys.argv[1])
    pages = build()
    write(pages, wiki)
    print(f"{len(pages)} pages écrites dans {wiki}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
