// ============================================================
//  05 — Entretoise entre le roulement haut et le berceau
//  Appuie sur la bague INTÉRIEURE (Ø12) et porte le poids de la tête.
//  Impression : debout.
// ============================================================

include <lib.scad>

module spacer() {
    difference() {
        cylinder(d = 11.8, h = hub_z0 - (bearing_hi_z + bearing_w));
        translate([0, 0, -0.1]) cylinder(d = shaft_d + fit_slide, h = 20);
    }
}

spacer();
