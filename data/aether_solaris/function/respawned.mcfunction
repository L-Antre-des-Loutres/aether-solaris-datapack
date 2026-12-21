# Sans lit, le jeu fait réapparaître sur le toit : on renvoie à l'intérieur.
scoreboard players set @s aether_solaris.deaths 0
execute unless data entity @s SpawnX run function aether_solaris:arrive with storage aether_solaris:data spawn
