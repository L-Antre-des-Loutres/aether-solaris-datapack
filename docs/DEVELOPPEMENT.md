# Développement

Python 3.10 ou plus récent, sans bibliothèque supplémentaire.

## Construire le zip et le jar

```bash
python tools/build_jar.py
```

Les deux fichiers sont écrits dans `build/`.

## Garder un monde de développement à jour

Lister les mondes dans `tools/.dev_worlds` (non committé), un chemin par ligne, puis :

```bash
python tools/sync_dev.py --watch
```

Le datapack est recopié dans leur dossier `datapacks/` à chaque modification (sans
`--watch` : une seule fois). Rouvrir le monde pour charger les changements.

## Ajouter un dresseur

Un dresseur est un fichier JSON lu par Cobblemon Trainers
([guide du format](https://github.com/matheo-1712/cobblemon-trainers/blob/master/docs/DATAPACK.md)),
dans `data/aether_solaris/cobblemontrainers/trainers/`. Les rivaux sont dans `rivals/`,
un fichier par combat : `theo_1.json` est la première équipe de Théo, `theo_2.json` la
suivante, débloquée par une victoire sur la première (`requires.defeated`).

Les combats de `theo_3.json` (niveau 30) à `theo_10.json` (niveau 100) sont prêts, sauf leur
équipe et leurs dialogues. Pour en finir un : remplir `team`, écrire ses répliques à la place
des `TODO` dans les deux fichiers de langue, puis retirer `"progress": { "listed": false }`,
qui le masque dans le Battle Phone. Le wiki ne l'annonce qu'une fois l'équipe remplie. Chaque
combat demande une victoire sur le précédent : les terminer dans l'ordre.

Dans `theo_1.json`, Tortipouss est assis sur son épaule (`cosmetics.leftShoulder`, à partir
de Cobblemon Trainers 2.6.1 ; une version plus ancienne ne l'affiche pas). La forme s'y
écrit comme pour `/pokespawn` : `turtwig solstice=true`.

Ses textes sont des clés, à traduire dans `assets/aether_solaris/lang/fr_fr.json` **et**
`en_us.json` : le jeu choisit selon la langue du joueur. Minecraft ne lit pas `assets/`
dans `datapacks/` : pour voir les textes dans un monde de développement, mettre aussi le
zip construit dans `resourcepacks/` et l'activer.

La musique de combat est `battle.music`, une clé de `assets/aether_solaris/sounds.json`. Le
fichier est un `.ogg` stéréo dans `sounds/battle_music/`. Le mod le rejoue dès qu'il finit :
le couper à la fin d'une boucle, pas sur un fondu.

### Modèle et animations de Théo

Dans `assets/aether_solaris/` :

- `bedrock/npcs/models/theo.bbmodel` : le projet Blockbench, avec texture et animations.
  C'est lui qu'on modifie ; il n'est pas mis dans le zip ni le jar ;
- `bedrock/npcs/models/theo.geo.json` et
  `bedrock/npcs/animations/aether_solaris_theo.animation.json` : ses exports (modèle
  Bedrock, animations), les seuls lus par le jeu. Les refaire après chaque changement ;
- `textures/npcs/theo.png` : la texture ;
- `bedrock/npcs/posers/theo.json` : quelle animation jouer et quand. Une nouvelle
  animation n'est jouée que si elle y est ajoutée.

Garder les noms des os et l'UV en mode « Box UV ». Après un changement, reconstruire le
zip, le remettre dans `resourcepacks/`, puis F3+T.

Théo est toujours de bonne humeur et plein d'énergie. Hors combat, il se balance (`idle`) et
fait au hasard, toutes les 5 à 11 secondes, un geste de la ligne `quirks` du poser : `hop`,
`wave`, `stretch` ou `jog`. En combat, il ne danse pas : pose de garde calme (`idle_battle`),
aucun geste au hasard, pieds au sol dans `send_out`, `recall` et `command`. Il ne saute qu'à
la fin (`win`, `lose`). `pump` et `jab` sont dans le projet, mais aucune pose ne les joue.

Pour animer sans casser le modèle :

- tourner `body`, pas `torso`, sinon le buste se décale des jambes ; faire sauter `body` aussi ;
- garder la main gauche sous l'épaule : Tortipouss y est assis ;
- un geste de `quirks` s'ajoute à la pose de base : il commence et finit à zéro ;
- dans `send_out`, garder le lâcher à 1,6 seconde : le jeu fait partir la Ball à ce moment-là.

Les premières animations venaient de l'exemple `custom_model` de Cobblemon Trainers (CC0).

Pour essayer un dresseur en jeu :

```
/reload
/cobblemontrainers spawn aether_solaris:rivals/theo_1
```

## Wiki des personnages

Une page par personnage, en français et en anglais, produite par `tools/wiki.py` :

- l'histoire s'écrit dans `docs/personnages/<id>.md` et `docs/en/personnages/<id>.md` ; le
  premier paragraphe sert de résumé sur l'accueil ;
- le nom, la citation et les combats viennent de `<id>_1.json`, `<id>_2.json`… et des
  fichiers de langue : rien à recopier ;
- le portrait, facultatif, est `media/wiki/personnages/<id>.png`.

Pour relire les pages avant de publier :

```bash
mkdir -p build/wiki && python tools/wiki.py build/wiki
```

À chaque modification sur `master`, GitHub Actions met le wiki à jour. Ne pas modifier ces
pages sur le site : elles sont réécrites. La première fois, créer une page d'accueil dans
l'onglet **Wiki** du dépôt : GitHub ne crée le wiki qu'à ce moment-là.

## Changer le biome

Liste des biomes : `data/aether_solaris/tags/worldgen/biome/has_structure/spawn_lot.json`.
Actuellement tous les océans sauf les océans gelés (icebergs, surface en glace).

Sur l'océan, le repère ne modifie pas le terrain (`"terrain_adaptation": "none"`
dans `data/aether_solaris/worldgen/structure/spawn_lot.json`). Pour un biome terrestre,
remettre `"beard_box"` (terrain aplani autour du build) et prévoir des fondations
(`foundation_depth` ci-dessous).

## Changer le build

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

## Tests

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

## Publier une version

Sur GitHub, **Releases → Draft a new release**, créer un tag `vX.Y.Z` puis publier.
GitHub Actions construit le zip et le jar, les publie sur Modrinth et les joint à la
release. La version vient du tag ; celle de `fabric.mod.json` ne sert qu'aux
constructions locales.

- Le texte de la release devient les notes de version sur Modrinth.
- La case **pre-release** publie une bêta (une alpha si le tag contient `alpha`).
- `MODRINTH.md` remplace la description du projet : la modifier ici, pas sur le site.
- Toutes les versions sont déclarées à installer côté client et côté serveur
  (`modrinth_client_side` et `modrinth_server_side` dans `.github/publish.properties`).

Pour reprendre une release déjà publiée : **Actions → release → Run workflow**, avec
son tag et la plateforme. Une version déjà sur Modrinth n'est pas envoyée deux fois.

### Activer Modrinth

1. Copier l'ID du projet Modrinth dans `modrinth_id`, dans `.github/publish.properties`.
   Tant qu'il est vide, seule la release GitHub est complétée.
2. Créer un [token Modrinth](https://modrinth.com/settings/pats) qui peut lire et
   écrire les projets (*Read/Write projects*), et lire, créer et écrire des versions
   (*Read/Create/Write versions*).
3. L'ajouter sur GitHub, dans **Settings → Secrets and variables → Actions**, sous le
   nom `MODRINTH_TOKEN`. Ne jamais l'écrire dans un fichier du dépôt.

Les dépendances et les versions de Minecraft se règlent dans le même fichier. Pour voir
ce qui serait envoyé, sans rien publier (après avoir construit le zip et le jar) :

```bash
python tools/modrinth_publish.py --version 0.1.0 --dry-run
```

## Fonctionnement du spawn

À la création d'un monde, le jeu marque des emplacements (repères invisibles) dans
les biomes choisis. Au premier chargement, le datapack prend celui qui est le plus
proche du centre du monde, charge la seule zone du build, l'y pose une seule fois,
y place le point d'apparition et y envoie chaque nouveau joueur. Après une mort
sans lit, on revient au point d'apparition.

## Limites connues

- La vérification du site se fait sur une grille de points : une île plus petite
  que l'écart entre deux points (32 blocs) pourrait passer entre les mailles.
- Le build est orienté au hasard d'un monde à l'autre.
- Au retour de l'End sans lit, le jeu fait réapparaître sur le toit.
