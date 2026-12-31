// ============================================================
//  2 — Tour moteur, qui ferme aussi le boîtier
//  Le moteur entre par le dessous, tenu par 4 vis M3 fraisées
//  (3 en M3x8, trous du moteur de 4 mm, la 4e, sous la butée, en M3x12 cylindrique).
//  Impression : RETOURNÉE, platine moteur sur le plateau, sans support.
// ============================================================
include <lib.scad>

module evase(e, dz, fin) {
    hull() {
        translate([0, 0, z_evase + dz]) linear_extrude(0.01, convexity = 6) contour_tour(e);
        translate([0, 0, z_joint + 3]) linear_extrude(0.01) contour_boitier(fin);
    }
}

module tour() {
    difference() {
        union() {
            translate([0, 0, z_evase - 1]) linear_extrude(-z_evase + 1, convexity = 6) contour_tour(paroi);
            evase(paroi, 0, paroi);
            translate([0, 0, z_joint]) linear_extrude(3.01) {
                contour_boitier(paroi);
                translate(postes[3]) circle(d = 9);
                translate([postes[3][0] - 4.5, postes[3][1]]) square([9, 6]);
            }
            // lèvre de centrage dans le boîtier
            translate([0, 0, z_joint - 2.5]) linear_extrude(4) difference() {
                contour_boitier(-0.3);
                for (p = postes) translate(p) circle(d = 10);
            }
        }
        // logement moteur, ouvert vers le bas
        translate([0, 0, z_joint]) linear_extrude(-z_joint - platine_t, convexity = 6) contour_tour(0);
        evase(0, -1.5, -2);
        translate([0, 0, z_joint - 5]) linear_extrude(8.02) contour_boitier(-2);
        // arbre et bossage
        translate([0, 0, -platine_t - 1]) cylinder(d = nema_boss_d + 0.8, h = platine_t + 2);
        for (x = [-1, 1], y = [-1, 1]) translate([x * nema_pitch / 2, y * nema_pitch / 2, 0]) {
            translate([0, 0, -platine_t - 1]) cylinder(d = m3_clear, h = platine_t + 2);
            if (x > 0 || y < 0) translate([0, 0, -1.8]) cylinder(d1 = m3_clear, d2 = 6.8, h = 1.81);
        }
        // vis latérale de la butée
        translate([-tour_ext - 1, 9, -platine_t / 2]) rotate([0, 90, 0]) cylinder(d = vis_plast, h = 12);
        // sortie du câble LiDAR et deux trous de collier
        translate([-6, -canal_y - 5, -21]) cube([12, 6, 9]);
        for (s = [-1, 1]) translate([s * 8.6 - 1, -canal_y - 5, -18.5]) cube([2, 6, 4]);
        // vis d'assemblage M3x16, par le dessus
        for (p = postes) translate([p[0], p[1], 0]) {
            translate([0, 0, z_joint - 5]) cylinder(d = m3_clear, h = 20);
            translate([0, 0, z_joint + 3]) cylinder(d = m3_head_d + 0.8, h = 40);
        }
        // aérations et passage des fils du fin de course
        for (s = [-1, 1], i = [-1:1]) translate([s * 34 - 7, i * 9 - 1.75, z_joint + 5]) cube([14, 3.5, 40]);
    }
}
tour();
