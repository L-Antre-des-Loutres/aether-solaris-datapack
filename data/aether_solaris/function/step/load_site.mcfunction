# L'orientation de l'ancre donne la rotation du repère : #rot 0 none, 1 cw90, 2 180, 3 ccw90.
execute store result score #yaw aether_solaris run data get entity @s Rotation[0]
scoreboard players operation #yaw aether_solaris += #c360 aether_solaris
scoreboard players operation #yaw aether_solaris %= #c360 aether_solaris
scoreboard players set #rot aether_solaris 0
execute if score #yaw aether_solaris matches 46..135 run scoreboard players set #rot aether_solaris 1
execute if score #yaw aether_solaris matches 136..225 run scoreboard players set #rot aether_solaris 2
execute if score #yaw aether_solaris matches 226..314 run scoreboard players set #rot aether_solaris 3
function aether_solaris:step/site_forceload
scoreboard players set #footprint aether_solaris 1
