# Le site (emprise + marge) doit être entièrement dans le bon biome, avec la bonne surface.
execute unless function aether_solaris:step/site_loaded run return 0
execute store result score #site_ok aether_solaris run function aether_solaris:step/site_ok
function aether_solaris:step/site_unforceload
execute if score #site_ok aether_solaris matches 0 run return run function aether_solaris:step/reject_site
function aether_solaris:step/load_footprint
