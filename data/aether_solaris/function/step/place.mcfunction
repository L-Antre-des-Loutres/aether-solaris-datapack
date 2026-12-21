# Exécutée par l'ancre, positionnée sur son bloc, une fois l'emprise chargée.
execute if score #rot aether_solaris matches 0 run function aether_solaris:generated/place_none
execute if score #rot aether_solaris matches 1 run function aether_solaris:generated/place_clockwise_90
execute if score #rot aether_solaris matches 2 run function aether_solaris:generated/place_clockwise_180
execute if score #rot aether_solaris matches 3 run function aether_solaris:generated/place_counterclockwise_90
gamerule spawnRadius 0
function aether_solaris:step/unforceload_footprint
function aether_solaris:step/unforceload_anchor with storage aether_solaris:data lot
scoreboard players set #state aether_solaris 3
