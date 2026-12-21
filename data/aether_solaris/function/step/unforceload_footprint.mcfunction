# Exécutée à l'ancre.
execute if score #rot aether_solaris matches 0 run function aether_solaris:generated/unforceload_none
execute if score #rot aether_solaris matches 1 run function aether_solaris:generated/unforceload_clockwise_90
execute if score #rot aether_solaris matches 2 run function aether_solaris:generated/unforceload_clockwise_180
execute if score #rot aether_solaris matches 3 run function aether_solaris:generated/unforceload_counterclockwise_90
