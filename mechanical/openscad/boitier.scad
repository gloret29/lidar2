// ============================================================
//  1 — Boîtier : carte électronique, trépied, prises
//  Impression : fond sur le plateau, sans support.
// ============================================================
include <lib.scad>

z_dessus = z_carte + pcb_t;      // face composants

module boitier() {
    difference() {
        union() {
            difference() {
                translate([0, 0, z_fond]) linear_extrude(z_joint - z_fond) contour_boitier(paroi);
                translate([0, 0, z_fond + fond]) linear_extrude(200) contour_boitier();
            }
            intersection() {
                union() for (p = postes) translate([p[0], p[1], z_fond]) cylinder(d = 9, h = z_joint - z_fond);
                translate([0, 0, z_fond]) linear_extrude(200)
                    union() { contour_boitier(paroi); translate([-45, -60]) square([20, 21]); }
            }
            for (t = pcb_trous)
                translate([t[0], t[1] + pcb_y, z_fond]) cylinder(d = 7, h = fond + entretoise);
            translate([0, 0, z_fond]) cylinder(d = 18, h = insert_qtr_l + 2);
        }
        translate([0, 0, z_fond - 0.1]) cylinder(d = insert_qtr_d, h = insert_qtr_l + 0.1);
        for (p = postes) translate([p[0], p[1], z_joint - 16]) cylinder(d = vis_plast, h = 17);
        for (t = pcb_trous)
            translate([t[0], t[1] + pcb_y, z_carte - 12]) cylinder(d = vis_plast, h = 13);
        // l'angle vif de la carte toucherait l'arrondi intérieur du boîtier
        translate([-pcb_l / 2, pcb_y - pcb_w / 2, z_carte - 1]) cylinder(d = 2.4, h = 60);
        // prises USB de l'ESP32 (côté -X), axe à 14,2 mm au-dessus de la carte :
        // barrette 8,5 + plastique des broches 2,5 + module 1,6 + demi-prise 1,6
        translate([-int_x - paroi - 1, pcb_y - 16.5 - 12.5, z_dessus + 8.5]) cube([paroi + 2, 25, 11.5]);
        // prise ronde 12 V (côté +X) : l'embout du câble entre dans la paroi
        translate([int_x - 1, pcb_y + 7, z_dessus + 6.5]) rotate([0, 90, 0]) cylinder(d = 13, h = paroi + 2);
        // aérations (côté -Y)
        for (i = [-2:4]) translate([i * 9 - 1.25, -int_y - paroi - 1, z_dessus + 4]) cube([2.5, paroi + 2, 15]);
    }
}
boitier();
