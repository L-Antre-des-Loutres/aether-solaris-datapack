execute if score #rot aether_solaris matches 0 run return run function aether_solaris:generated/area_loaded_none
execute if score #rot aether_solaris matches 1 run return run function aether_solaris:generated/area_loaded_clockwise_90
execute if score #rot aether_solaris matches 2 run return run function aether_solaris:generated/area_loaded_clockwise_180
execute if score #rot aether_solaris matches 3 run return run function aether_solaris:generated/area_loaded_counterclockwise_90
return fail
