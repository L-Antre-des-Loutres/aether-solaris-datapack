# Aether Solaris

Aether Solaris est un datapack open source pour Cobblemon, créé pour le modpack **Cobblemon Aether Solaris**. Il ajoute une ville de départ sur l'océan et de nouveaux starters.

## Fonctionnalités

- **Le Paradis Æther** : chaque nouveau monde commence dans une ville posée sur l'océan
- **Starters Royaume de Loutre Mer** : Feunnec, Carapuce et Germignon, dans leur forme RLM
- **Starters Solstice** : Tortipouss, Otaquin et Gruikui, dans leur forme de Solstice
- **Mondes existants préservés** : la ville n'est posée que dans les mondes tout neufs

## Prérequis

- Minecraft 1.21.1
- [Cobblemon](https://modrinth.com/mod/cobblemon)

Pour profiter de tout le contenu :

- [Cobblemon RLM](https://modrinth.com/mod/cobblemon-rlm) et [Cobblemon Solstice](https://modrinth.com/mod/cobblemon-solstice) : les formes des starters, qui gardent sinon leur forme normale
- [Cobblemon Trainers](https://modrinth.com/mod/khlinTrc), [Mega Trainers](https://modrinth.com/mod/cobblemon-mega-trainers) et [Cobblemon League Screen](https://modrinth.com/mod/cobblemon-league-screen) : le dresseur et l'écran de ligue de la ville, dont les blocs manquent sinon

## Installation

Installe **un seul** des deux fichiers de la [dernière version](https://github.com/L-Antre-des-Loutres/aether-solaris-datapack/releases) :

- **Avec Fabric** (conseillé) : place `aether-solaris-<version>.jar` dans `mods/`, avec Cobblemon et Fabric API. Le datapack est actif dans tous les mondes. En multijoueur, installe-le sur le serveur et sur chaque client.
- **En datapack** : ajoute `aether-solaris-<version>.zip` sur l'écran de création du monde, ou dans `world/datapacks/` avant le premier démarrage d'un serveur. Chaque joueur le place aussi dans `resourcepacks/` et l'active, sinon les textes des dresseurs s'affichent sous forme de clés.

Ajouté à un monde existant, le datapack n'apporte que les starters. Pour retrouver la ville : `/locate structure aether_solaris:spawn_lot`.

## Documentation

Les histoires des personnages sont sur le [wiki](https://github.com/L-Antre-des-Loutres/aether-solaris-datapack/wiki).

La construction, les réglages du spawn, les tests et la publication sont décrits dans le [guide de développement](docs/DEVELOPPEMENT.md).

## Licence

Ce projet est sous [licence MIT](LICENSE).

## Contributeurs

- [matheo-1712](https://github.com/matheo-1712)
