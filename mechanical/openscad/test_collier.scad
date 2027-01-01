// ============================================================
//  Essai du collier du berceau : le moyeu seul, avant d'imprimer
//  la pièce entière. Impression : tel quel, sans support.
// ============================================================
include <lib.scad>
use <berceau.scad>
translate([0, 0, -hub_z0]) intersection() {
    berceau();
    translate([-9.5, -25, 0]) cube([25, 50, hub_z1]);
}
