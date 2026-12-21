# Site refusé : on libère le repère et on cherche le suivant (la carte ne rend jamais deux fois le même).
function aether_solaris:step/unforceload_anchor with storage aether_solaris:data lot
scoreboard players add #attempts aether_solaris 1
scoreboard players set #footprint aether_solaris 0
execute if score #attempts aether_solaris matches 16.. run return run function aether_solaris:fail
scoreboard players set #timer aether_solaris 0
scoreboard players set #state aether_solaris 1
execute in minecraft:overworld run forceload add 0 0
