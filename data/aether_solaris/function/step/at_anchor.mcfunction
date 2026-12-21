# Exécutée par l'ancre, positionnée sur son bloc (niveau de la surface).
# #footprint : 0 charger les points du site, 1 vérifier le site, 2 attendre l'emprise puis poser.
execute if score #footprint aether_solaris matches 0 run return run function aether_solaris:step/load_site
execute if score #footprint aether_solaris matches 1 run return run function aether_solaris:step/check_site
execute if function aether_solaris:step/footprint_loaded run function aether_solaris:step/place
