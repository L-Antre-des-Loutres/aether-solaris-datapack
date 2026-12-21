execute if score #state aether_solaris matches 1 in minecraft:overworld run function aether_solaris:step/locate
execute if score #state aether_solaris matches 2 in minecraft:overworld run function aether_solaris:step/wait_area with storage aether_solaris:data lot
execute if score #state aether_solaris matches 3 as @e[type=minecraft:player,tag=!aether_solaris.arrived] run function aether_solaris:arrive with storage aether_solaris:data spawn
execute if score #state aether_solaris matches 3 as @e[type=minecraft:player,scores={aether_solaris.deaths=1..}] run function aether_solaris:respawned
execute if score #state aether_solaris matches -2 as @a[tag=!aether_solaris.warned] run function aether_solaris:warn
