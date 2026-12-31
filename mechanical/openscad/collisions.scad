// Contrôle : l'intersection demandée doit être vide (voir ../tools/controle.sh)
use <assemblage.scad>
use <boitier.scad>
use <tour.scad>
use <butee.scad>
use <berceau.scad>
cas = 0;
psi = 0;
module tete() { rotate([0, 0, psi]) { berceau(); lidar(); } }
if (cas == 0) intersection() { tete(); union() { tour(); butee(); } }
if (cas == 1) intersection() { tete(); micro(); }          // attendu : poussoir seul, en butée
if (cas == 2) intersection() { tour(); union() { moteur(); carte(); butee(); } }
if (cas == 3) intersection() { boitier(); union() { carte(); tour(); moteur(); } }
if (cas == 4) intersection() { butee(); micro(); }
if (cas == 5) intersection() { moteur(); carte(); }
if (cas == 6) intersection() { berceau(); lidar(); }
