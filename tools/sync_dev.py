"""Recopie le datapack dans des mondes de développement.

Usage : python tools/sync_dev.py            (une fois)
        python tools/sync_dev.py --watch    (à chaque modification, Ctrl+C pour arrêter)

Les mondes sont listés dans tools/.dev_worlds (non committé), un chemin par ligne.
Le datapack y est posé dans datapacks/<id>/ ; ce dossier est un miroir du dépôt : ce
qu'on y modifie à la main est écrasé.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from build_jar import pack_files

REPO_ROOT = Path(__file__).resolve().parents[1]
WORLDS_FILE = REPO_ROOT / "tools" / ".dev_worlds"


def read_worlds(path: Path) -> list[Path]:
    if not path.is_file():
        return []
    lines = (line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines())
    return [Path(line) for line in lines if line and not line.startswith("#")]


def sync(repo_root: Path, world: Path) -> int:
    """Met le datapack du monde à l'identique du dépôt ; rend le nombre de fichiers changés."""
    if not (world / "level.dat").is_file():
        raise FileNotFoundError(f"pas un monde Minecraft : {world}")
    pack_id = json.loads((repo_root / "fabric.mod.json").read_text(encoding="utf-8"))["id"]
    target = world / "datapacks" / pack_id
    sources = {path.relative_to(repo_root): path for path in pack_files(repo_root)}
    changed = 0
    for relative, source in sources.items():
        copy = target / relative
        if copy.is_file() and copy.read_bytes() == source.read_bytes():
            continue
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, copy)
        changed += 1
    for path in sorted(target.rglob("*"), reverse=True):
        if path.is_file() and path.relative_to(target) not in sources:
            path.unlink()
            changed += 1
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    return changed


def sync_all(worlds: list[Path]) -> bool:
    ok = True
    for world in worlds:
        try:
            changed = sync(REPO_ROOT, world)
        except OSError as error:
            print(f"Échec : {error}", file=sys.stderr, flush=True)
            ok = False
            continue
        if changed:
            print(f"{time.strftime('%H:%M:%S')} {world.name} : {changed} fichier(s) mis à jour", flush=True)
    return ok


def snapshot() -> dict | None:
    try:
        stats = {path: path.stat() for path in pack_files(REPO_ROOT)}
    except FileNotFoundError:
        return None  # fichier supprimé pendant la lecture : on repasse au tour suivant
    return {path: (stat.st_mtime_ns, stat.st_size) for path, stat in stats.items()}


def watch(worlds: list[Path]) -> None:
    print("Surveillance du datapack (Ctrl+C pour arrêter)", flush=True)
    done = None
    while True:
        current = snapshot()
        if current is not None and current != done and sync_all(worlds):
            done = current
        time.sleep(2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Recopie le datapack dans les mondes de développement.")
    parser.add_argument("--watch", action="store_true", help="recopier à chaque modification")
    args = parser.parse_args()
    worlds = read_worlds(WORLDS_FILE)
    if not worlds:
        print(f"Aucun monde dans {WORLDS_FILE}")
        return 0
    if args.watch:
        try:
            watch(worlds)
        except KeyboardInterrupt:
            return 0
    return 0 if sync_all(worlds) else 1


if __name__ == "__main__":
    sys.exit(main())
