scoreboard players set #state aether_solaris -2
execute in minecraft:overworld run forceload remove 0 0
execute if score #footprint aether_solaris matches 1 in minecraft:overworld run function aether_solaris:step/release_site with storage aether_solaris:data lot
execute if score #footprint aether_solaris matches 2 in minecraft:overworld run function aether_solaris:step/release_footprint with storage aether_solaris:data lot
execute if data storage aether_solaris:data lot.x in minecraft:overworld run function aether_solaris:step/unforceload_anchor with storage aether_solaris:data lot
