# Premier chargement dans ce monde : on ne touche qu'aux mondes de moins de 30 s.
execute store result score #age aether_solaris run time query gametime
scoreboard players set #state aether_solaris -1
execute if score #age aether_solaris matches ..599 run function aether_solaris:start
