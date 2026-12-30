// ============================================================
//  06 — Boîtier sous le plateau (cuvette)
//  Abrite la carte vissée sous le plateau. Ouvertures USB-C côté -X.
//  Repère d'assemblage : z = 0 sur la face supérieure du plateau.
//
//  Impression : fond sur le lit. Supports dans les ouvertures USB inutiles.
// ============================================================

include <lib.scad>

module box_shape(extra = 0) {
    offset(r = extra)
        intersection() {
            circle(r = box_in_r);
            square(2 * box_in_half, center = true);
        }
}

module enclosure() {
    z0 = -plate_t - box_h;
    // face composants de la carte (composants vers le bas)
    comp_z = -plate_t - pcb_standoff - pcb_t;
    difference() {
        union() {
            difference() {
                translate([0, 0, z0]) linear_extrude(box_h) box_shape(box_wall);
                translate([0, 0, z0 + box_floor]) linear_extrude(box_h) box_shape();
            }
            for (a = box_post_angles)
                rotate([0, 0, a])
                    translate([box_post_r, 0, z0]) cylinder(d = 7.5, h = box_h);
        }
        // bossage trépied
        translate([0, 0, z0 - 0.1]) cylinder(d = tripod_boss_d + 1, h = box_floor + 0.2);
        // vis M3 par le dessous, têtes noyées (M3 x 16)
        for (a = box_post_angles)
            rotate([0, 0, a])
                translate([box_post_r, 0, z0 - 0.1]) {
                    cylinder(d = m3_clear, h = box_h + 0.2);
                    cylinder(d = m3_head_d + 0.4, h = box_h - 11);
                }
        // USB-C : ALIM (carte y = -6) puis PROG (carte y = +17)
        for (y = [6, -17])
            translate([-box_in_half - box_wall - 1, y - 6.5, comp_z - 1.6 - 4])
                cube([box_wall + 2, 13, 8]);
        // aérations sous le pilote moteur
        for (i = [-2:2])
            translate([-2 + i * 5 - 1, 19, z0 - 0.1]) cube([2, 18, box_floor + 0.2]);
    }
}

enclosure();
