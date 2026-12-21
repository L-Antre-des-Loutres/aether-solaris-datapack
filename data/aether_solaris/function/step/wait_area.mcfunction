# L'ancre est à l'origine du gabarit, dans le chunk indiqué par la carte : on la cherche
# dans ce chunk. 1er passage : on charge l'emprise du build ; ensuite on attend qu'elle soit prête.
scoreboard players add #timer aether_solaris 1
execute if score #timer aether_solaris matches 6000.. run return run function aether_solaris:fail
$execute positioned $(x) -64 $(z) positioned ~-8 ~ ~-8 as @e[type=minecraft:marker,tag=aether_solaris.anchor,dx=15,dy=448,dz=15,limit=1] at @s align xyz run function aether_solaris:step/at_anchor
