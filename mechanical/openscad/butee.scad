// ============================================================
//  3 — Butée et support du fin de course
//  Tenue par la vis moteur du coin (-X, +Y) et par une vis latérale.
//  Impression : sur la face d'arrêt (rotate([90, 0, 0])), sans support.
// ============================================================
include <lib.scad>

module butee() mirror([0, 1, 0]) {   // dessinée côté -Y, posée côté +Y
    x1 = butee_x;
    difference() {
        union() {
            translate([-x1, -20, 0]) cube([x1 - 10, 20 + butee_y, butee_t]);
            translate([-x1, -20, -platine_t]) cube([x1 - tour_ext - 0.2, 20 + butee_y, platine_t + 0.01]);
        }
        translate([0, 0, -20]) cylinder(d = hub_d + 5, h = 40);
        translate([-nema_pitch / 2, -nema_pitch / 2, -1]) cylinder(d = m3_clear, h = 10);
        // 3 mm seulement du côté du moteur : la M3 x 12 y garde 3 mm de prise,
        // et la vis du collier passe au-dessus
        translate([-50, -30, 3]) cube([60, 23, 5]);
        translate([-x1 - 1, -9, -platine_t / 2]) rotate([0, 90, 0]) {
            cylinder(d = m3_clear, h = 30);
            cylinder(d = m3_head_d + 0.6, h = 5);
        }
        for (s = [-1, 1])
            translate([-(sw_x0 + sw_l / 2 + s * sw_hole_pitch / 2),
                       butee_y - sw_trou_arret, -5]) cylinder(d = sw_hole_d, h = 20);
    }
}
butee();
