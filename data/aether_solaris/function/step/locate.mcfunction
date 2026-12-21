# Cherche le terrain préparé le plus proche de 0,0 avec une carte d'exploration.
scoreboard players add #timer aether_solaris 1
execute if score #timer aether_solaris matches 1200.. run return run function aether_solaris:fail
execute unless loaded 0 0 0 run return 0
scoreboard players set #found aether_solaris 0
execute positioned 0.0 0 0.0 run loot spawn 0 300 0 loot aether_solaris:locate_lot
execute as @e[type=minecraft:item,x=0,y=300,z=0,distance=..4,limit=1] run function aether_solaris:step/read_map
kill @e[type=minecraft:item,x=0,y=300,z=0,distance=..4]
forceload remove 0 0
execute if score #found aether_solaris matches 0 run return run function aether_solaris:fail
function aether_solaris:step/forceload_anchor with storage aether_solaris:data lot
scoreboard players set #timer aether_solaris 0
scoreboard players set #state aether_solaris 2
