"""Publie le zip et le jar d'une version sur Modrinth, puis met à jour le projet : description
et installation côté client et serveur.

Usage : python tools/modrinth_publish.py --version 1.2.3 [--type release|beta|alpha]
        [--files dossier] [--changelog fichier] [--body MODRINTH.md] [--dry-run]

Les réglages viennent de .github/publish.properties, le token de la variable
d'environnement MODRINTH_TOKEN. Une version déjà en ligne (même numéro, mêmes loaders)
est laissée telle quelle : on peut relancer sans créer de doublon.

--dry-run affiche ce qui serait envoyé, sans token et sans rien publier.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API = "https://api.modrinth.com/v2"
USER_AGENT = os.environ.get("USER_AGENT", "modrinth-publish-script")
REVIEW_NAG = "project cannot have required validation nags while in review"


class ApiError(Exception):
    def __init__(self, method: str, path: str, status: int, text: str):
        super().__init__(f"{method} {path} : HTTP {status} {text}")
        self.status, self.text = status, text


class Api:
    def __init__(self, token: str | None, base: str = API):
        self.token, self.base = token, base

    def call(self, method: str, path: str, body: bytes | None = None, content_type: str | None = None):
        headers = {"User-Agent": USER_AGENT}
        if self.token:
            headers["Authorization"] = self.token
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            text = error.read().decode("utf-8", "replace")
            raise ApiError(method, path, error.code, text) from None
        return json.loads(raw) if raw else None


def read_settings(path: Path) -> dict[str, str]:
    settings = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, _, value = line.partition("=")
            settings[key.strip()] = value.strip()
    return settings


def split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def multipart(data: dict, file: Path) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    mime = "application/java-archive" if file.suffix == ".jar" else "application/zip"
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="data"\r\n'
        f"Content-Type: application/json\r\n\r\n{json.dumps(data)}\r\n"
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{file.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode() + file.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def plan_versions(api: Api, settings: dict[str, str], version: str, kind: str,
                  files: Path, changelog: str) -> list[tuple[dict, Path]]:
    """Prépare les deux versions. Tout est vérifié ici, avant le premier envoi."""
    def dependencies(key: str, dependency_type: str) -> list[dict]:
        # Modrinth attend des ID de projets, pas des slugs.
        return [{"project_id": api.call("GET", f"/project/{slug}")["id"], "dependency_type": dependency_type}
                for slug in split(settings.get(key, ""))]

    common = dependencies("modrinth_required", "required") + dependencies("modrinth_optional", "optional")
    jar_only = dependencies("modrinth_jar_required", "required")
    plan = []
    for suffix, label, extra in (("zip", "Datapack", []), ("jar", "Fabric", jar_only)):
        file = files / f"aether-solaris-{version}.{suffix}"
        if not file.is_file():
            raise FileNotFoundError(f"fichier à publier introuvable : {file}")
        plan.append(({
            "project_id": settings["modrinth_id"],
            "name": f"{version} ({label})",
            "version_number": version,
            "version_type": kind,
            "changelog": changelog,
            "game_versions": split(settings["minecraft_versions"]),
            "loaders": split(settings[f"modrinth_{suffix}_loaders"]),
            "dependencies": common + extra,
            "featured": True,
            "status": "listed",
            "file_parts": ["file"],
            "primary_file": "file",
        }, file))
    return plan


def publish(api: Api, plan: list[tuple[dict, Path]]) -> None:
    project = plan[0][0]["project_id"]
    online = {(v["version_number"], frozenset(v["loaders"])) for v in api.call("GET", f"/project/{project}/version")}
    for data, file in plan:
        if (data["version_number"], frozenset(data["loaders"])) in online:
            print(f"::notice::{data['name']} est déjà sur Modrinth, rien n'est renvoyé")
            continue
        try:
            created = api.call("POST", "/version", *multipart(data, file))
        except ApiError as error:
            if REVIEW_NAG not in error.text:
                raise
            print(f"::warning::{data['name']} n'est pas publié : Modrinth examine le projet et refuse les "
                  "versions pour l'instant. Relancer le workflow une fois le projet validé.")
            continue
        print(f"{data['name']} publié : https://modrinth.com/project/{project}/version/{created['id']}")


def project_changes(settings: dict[str, str], body: Path) -> dict[str, str]:
    # Modrinth reporte client_side et server_side sur toutes les versions du projet.
    changes = {side: settings[f"modrinth_{side}"] for side in ("client_side", "server_side")}
    if body.is_file():
        changes["body"] = body.read_text(encoding="utf-8")
    else:
        print(f"::notice::pas de {body.name} dans cette version, la description ne change pas")
    return changes


def update_project(api: Api, project: str, changes: dict[str, str]) -> None:
    try:
        api.call("PATCH", f"/project/{project}", json.dumps(changes).encode(), "application/json")
    except ApiError as error:
        if error.status == 401:
            print("::error::le token Modrinth doit pouvoir écrire les projets (Write projects) "
                  "et les versions (Write versions)")
        raise
    print(f"projet mis à jour : client {changes['client_side']}, serveur {changes['server_side']}"
          + (", description" if "body" in changes else ""))


def main(argv: list[str] | None = None, base: str = API) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Publie le datapack sur Modrinth.")
    parser.add_argument("--version", required=True)
    parser.add_argument("--type", choices=("release", "beta", "alpha"), default="release")
    parser.add_argument("--files", type=Path, default=root / "build", help="dossier du zip et du jar")
    parser.add_argument("--changelog", type=Path, help="notes de version (Markdown)")
    parser.add_argument("--body", type=Path, default=root / "MODRINTH.md", help="description du projet")
    parser.add_argument("--settings", type=Path, default=root / ".github" / "publish.properties")
    parser.add_argument("--dry-run", action="store_true", help="affiche sans rien publier")
    args = parser.parse_args(argv)

    settings = read_settings(args.settings)
    project, token = settings.get("modrinth_id"), os.environ.get("MODRINTH_TOKEN")
    if not args.dry_run:
        if not project:
            print("::warning::modrinth_id est vide dans .github/publish.properties : rien n'est envoyé sur Modrinth")
            return 0
        if not token:
            print("::error::le secret MODRINTH_TOKEN est vide")
            return 1

    api = Api(None if args.dry_run else token, base)
    changelog = args.changelog.read_text(encoding="utf-8") if args.changelog else ""
    try:
        plan = plan_versions(api, settings, args.version, args.type, args.files, changelog)
        changes = project_changes(settings, args.body)
        if args.dry_run:
            for data, file in plan:
                print(f"{file.name} ({file.stat().st_size} octets)")
                print(json.dumps(data, indent=2, ensure_ascii=False))
            print("projet :", json.dumps(changes, indent=2, ensure_ascii=False))
            return 0
        publish(api, plan)
        update_project(api, project, changes)
    except (ApiError, OSError) as error:
        print(f"::error::{error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
