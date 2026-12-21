# Aether Solaris

Datapack du modpack **Cobblemon Aether Solaris** (Fabric, Minecraft 1.21.1). Il ajoute :

- **un spawn** : chaque nouveau monde commence au Paradis Æther, une ville sur l'océan ;
- **des starters** : les formes Royaume de Loutre Mer et Solstice dans l'écran de choix.

## Prérequis

| Mod | Utilité |
| --- | --- |
| [Cobblemon](https://modrinth.com/mod/cobblemon) | Starters et blocs du spawn |
| [Cobblemon RLM](https://modrinth.com/mod/cobblemon-rlm) | Formes des starters Royaume de Loutre Mer |
| [Cobblemon Solstice](https://modrinth.com/mod/cobblemon-solstice) | Formes des starters Solstice |
| [Cobblemon Trainers](https://modrinth.com/mod/cobblemon-trainers) | Générateur de dresseurs du spawn |
| Cobblemon Megatrainers | Dresseur Méga-Blizzaroi de ce générateur |
| Cobblemon League Screen | Écran de ligue du spawn |

Sans Cobblemon RLM ou Solstice, leurs starters apparaissent sous leur forme normale.
Les blocs d'un mod absent manquent dans le spawn.

## Installation

Chaque [release](https://github.com/L-Antre-des-Loutres/aether-solaris-datapack/releases)
contient deux fichiers, avec le même contenu. En installer **un seul** :

- **`aether-solaris-<version>.jar`** (conseillé) : à poser dans `mods/`, avec Fabric API.
  Le datapack est actif dans tous les mondes ;
- **`aether-solaris-<version>.zip`** : datapack à ajouter à l'écran de création du monde,
  ou dans `world/datapacks/` **avant** le premier démarrage d'un serveur. Ajouté plus
  tard, il n'apporte que les starters, pas le spawn.

## Les starters

| Catégorie | Starters (niveau 10) | Fichier |
| --- | --- | --- |
| Royaume de Loutre Mer | Feunnec, Carapuce et Germignon, forme RLM | `rlm.json` |
| Solstice | Tortipouss et Otaquin, forme Solstice | `solstice.json` |

Chaque fichier de `data/cobblemon/starters/` est une catégorie de l'écran de choix ;
`order` règle leur ordre d'affichage.

## Le spawn

On commence l'aventure au **Paradis Æther**, une ville posée **sur l'océan**.

À la création d'un monde, le jeu marque des emplacements (repères invisibles) dans
les biomes choisis. Au premier chargement, le datapack prend celui qui est le plus
proche du centre du monde, charge la seule zone du build, l'y pose une seule fois,
y place le point d'apparition et y envoie chaque nouveau joueur. Après une mort
sans lit, on revient au point d'apparition.

- Seuls les mondes tout neufs sont concernés : un monde déjà existant n'est
  jamais modifié (son spawn ne bouge pas).
- Si aucun terrain n'est trouvé, le spawn reste normal et un message le signale.
- `/locate structure aether_solaris:spawn_lot` retrouve l'emplacement.

### Limites connues

- La vérification du site se fait sur une grille de points : une île plus petite
  que l'écart entre deux points (32 blocs) pourrait passer entre les mailles.
- Le build est orienté au hasard d'un monde à l'autre.
- Au retour de l'End sans lit, le jeu fait réapparaître sur le toit.

## Développement

Python 3.10 ou plus récent, sans bibliothèque supplémentaire.

### Construire le zip et le jar

```bash
python tools/build_jar.py
```

Les deux fichiers sont écrits dans `build/`.

### Garder un monde de développement à jour

Lister les mondes dans `tools/.dev_worlds` (non committé), un chemin par ligne, puis :

```bash
python tools/sync_dev.py --watch
```

Le datapack est recopié dans leur dossier `datapacks/` à chaque modification (sans
`--watch` : une seule fois). Rouvrir le monde pour charger les changements.

### Changer le biome

Liste des biomes : `data/aether_solaris/tags/worldgen/biome/has_structure/spawn_lot.json`.
Actuellement tous les océans sauf les océans gelés (icebergs, surface en glace).

Sur l'océan, le repère ne modifie pas le terrain (`"terrain_adaptation": "none"`
dans `data/aether_solaris/worldgen/structure/spawn_lot.json`). Pour un biome terrestre,
remettre `"beard_box"` (terrain aplani autour du build) et prévoir des fondations
(`foundation_depth` ci-dessous).

### Changer le build

Le build actuel vient de `tools/source/paradis-aether.litematic`.

1. Mettre le nouveau fichier Litematica dans `tools/source/` (une seule région,
   au plus 256 chunks à charger, soit environ 224 x 224 blocs) et indiquer son
   chemin dans `tools/spawn_base.json`. `tools/source/base.litematic` sert aux tests :
   le garder.
2. Régler `tools/spawn_base.json` (coordonnées comptées depuis le coin du build
   une fois les couches vides retirées) :
   - `ground_layer` : couche du build posée au niveau du bloc de surface (sol ou
     eau) ; les couches du dessous sont enterrées. `-1` : le build est posé juste
     au-dessus de la surface sans la remplacer (cas de l'océan) ;
   - `spawn` : `[x, y, z]` du bloc où l'on apparaît (2 blocs d'air, un bloc
     solide dessous) ;
   - `spawn_yaw` : direction du regard en degrés (180 = vers le nord du build) ;
   - `foundation_depth` : profondeur max d'un talus en escalier comblé sous le
     build (vide et eau seulement), utile sur terrain en pente. `0` sur l'océan ;
   - `ground_blocks` : blocs du terrain d'origine copiés avec le build (eau, algues…),
     pas reposés au niveau du sol et en dessous : le terrain du monde reste ;
   - `exclude_entities` : entités à ne pas recopier, par exemple les Pokémon
     sauvages (`cobblemon:pokemon`) présents lors de la copie ;
   - `empty_containers` : `true` vide coffres et tonneaux (restes de chantier) ;
   - `site_check` : avant la pose, une grille de points (tous les `step` blocs) sur
     l'emprise du build et `margin` blocs autour doit être dans un biome de la liste,
     avec `surface_block` à la surface et de l'air au-dessus (`#aether_solaris:sea_surface` :
     eau, algues, herbes marines, bulles). Sinon le repère est écarté et le suivant
     est essayé, jusqu'à 16 fois ; au-delà, le spawn reste normal. Actuellement :
     marge 48, pas 32, soit un build entouré d'au moins 48 blocs d'océan.

   Les blocs de bedrock aux deux coins du Paradis Æther sont des repères de
   sélection : ils sont gardés.
3. Régénérer puis reconstruire le zip et le jar :

```bash
python tools/convert_spawn_base.py
```

```bash
python tools/build_jar.py
```

Le convertisseur avertit si le build contient des blocs de mods ou vient d'une
version plus récente que 1.21.1. Un build d'une version plus ancienne garde sa
version : le jeu met à jour ses blocs et ses panneaux au chargement. Les fichiers de `data/aether_solaris/structure/` et
`data/aether_solaris/function/generated/` sont régénérés : ne pas les éditer à la main.

### Tests

```bash
python -m unittest discover -s tools/tests -v
```

Test sur un vrai serveur 1.21.1 (nécessite `tools/.server/server.jar` et
`tools/.server/eula.txt`, non committés) :

```bash
python tools/server_test.py --java <chemin vers java.exe> --seed rlm-1
```

Options : `--biome minecraft:the_void` (biome introuvable) et `--existing-world`
(monde déjà existant).

### Publier une version

Sur GitHub, **Releases → Draft a new release**, créer un tag `vX.Y.Z` puis publier.
GitHub Actions construit le zip et le jar et les joint à la release. La version vient
du tag ; celle de `fabric.mod.json` ne sert qu'aux constructions locales.

Pour compléter une release déjà publiée : **Actions → release → Run workflow**, avec
son tag.

## Licence

[Otter's Den Open License](LICENSE), par L'Antre des Loutres.
