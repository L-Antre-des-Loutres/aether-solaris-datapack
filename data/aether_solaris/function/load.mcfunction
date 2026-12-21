# Au chargement du datapack. #state : 1 localise, 2 attend la zone, 3 terminé,
# -1 monde existant ignoré, -2 échec.
scoreboard objectives add aether_solaris dummy
scoreboard objectives add aether_solaris.deaths deathCount
execute unless score #state aether_solaris matches -2147483648..2147483647 run function aether_solaris:init
