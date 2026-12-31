// ============================================================
//  0 — Coupon : à imprimer en premier
//  Rangée du bas : arbre moteur, 5,1 / 5,2 / 5,3 / 5,4 / 5,5 mm.
//  Rangée du haut : avant-trous de vis M3, 2,6 / 2,7 / 2,8 / 2,9 / 3,0 mm.
//  Le nombre d'encoches (1 à 5) repère la colonne.
// ============================================================
include <params.scad>
difference() {
    cube([62, 26, 8]);
    for (i = [0:4]) translate([7 + 12 * i, 0, -0.1]) {
        translate([0, 7, 0]) cylinder(d = nema_shaft_d + 0.1 * (i + 1), h = 9, $fn = 48);
        translate([0, 20, 0]) cylinder(d = 2.6 + 0.1 * i, h = 9, $fn = 48);
        for (k = [0:i]) translate([-4.5 + 2 * k, 12.5, 7.1]) cube([1, 3, 2]);
    }
}
