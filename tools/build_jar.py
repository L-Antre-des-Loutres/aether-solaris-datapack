"""Assemble le datapack en deux fichiers au contenu identique :

- <id>-<version>.zip : datapack à poser dans le dossier datapacks/ d'un monde, et dans
  resourcepacks/ pour les textes (assets/) ;
- <id>-<version>.jar : mod Fabric sans code, à poser dans mods/.

Usage : python tools/build_jar.py [--version 1.2.3] [--root dossier] [--out dossier]

Par défaut, la version est celle de fabric.mod.json et les fichiers vont dans build/.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

PACK_FILES = ("pack.mcmeta", "LICENSE")
PACK_FOLDERS = ("assets", "data")
SOURCE_SUFFIXES = (".bbmodel",)  # projets Blockbench : le jeu ne lit que leur export
VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.+-]+)?")


def read_mod(repo_root: Path, version: str | None) -> dict:
    mod = json.loads((repo_root / "fabric.mod.json").read_text(encoding="utf-8"))
    if version is not None:
        mod["version"] = version
    if not VERSION_PATTERN.fullmatch(mod["version"]):
        raise ValueError(f"numéro de version invalide : {mod['version']} (attendu : 1.2.3)")
    return mod


def pack_files(repo_root: Path) -> list[Path]:
    content = sorted(path for folder in PACK_FOLDERS for path in (repo_root / folder).rglob("*")
                     if path.is_file() and path.suffix not in SOURCE_SUFFIXES)
    return [repo_root / name for name in PACK_FILES] + content


def write_pack(zf: zipfile.ZipFile, repo_root: Path) -> None:
    for path in pack_files(repo_root):
        zf.write(path, path.relative_to(repo_root).as_posix())


def build_zip(repo_root: Path, out_dir: Path, version: str | None = None) -> Path:
    repo_root, out_dir = Path(repo_root), Path(out_dir)
    mod = read_mod(repo_root, version)
    out_dir.mkdir(parents=True, exist_ok=True)
    pack = out_dir / f"{mod['id']}-{mod['version']}.zip"
    with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as zf:
        write_pack(zf, repo_root)
    return pack


def build_jar(repo_root: Path, out_dir: Path, version: str | None = None) -> Path:
    repo_root, out_dir = Path(repo_root), Path(out_dir)
    mod = read_mod(repo_root, version)
    out_dir.mkdir(parents=True, exist_ok=True)
    jar = out_dir / f"{mod['id']}-{mod['version']}.jar"
    with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("fabric.mod.json", json.dumps(mod, indent=2, ensure_ascii=False) + "\n")
        write_pack(zf, repo_root)
    return jar


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Construit le zip et le jar du datapack.")
    parser.add_argument("--version", help="version des fichiers (défaut : fabric.mod.json)")
    parser.add_argument("--root", type=Path, default=repo_root, help="dossier du datapack")
    parser.add_argument("--out", type=Path, default=repo_root / "build", help="dossier de sortie")
    args = parser.parse_args()
    print(build_zip(args.root, args.out, args.version))
    print(build_jar(args.root, args.out, args.version))
    return 0


if __name__ == "__main__":
    sys.exit(main())
