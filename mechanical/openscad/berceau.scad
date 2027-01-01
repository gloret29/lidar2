// ============================================================
//  4 — Berceau LiDAR, serré directement sur l'arbre moteur
//  Impression : debout, moyeu sur le plateau, sans support.
// ============================================================
include <lib.scad>

lidar_bottom = optical_z - lidar_h / 2;
dos = plate_x - cradle_plate_t;
z_pied = 42;
z_haut = lidar_bottom + lidar_h + 3;
demi = 29;

module berceau() mirror([0, 1, 0]) {   // volet et collier dessinés côté +Y, posés côté -Y
    difference() {
        union() {
            translate([0, 0, hub_z0]) cylinder(d = hub_d, h = hub_z1 - hub_z0);
            // oreilles de serrage
            translate([-7.5, 4, hub_z0]) cube([15, 13, 12]);
            // volet : sa face appuie sur le poussoir puis sur la butée
            translate([-volet_r, butee_y, hub_z0]) cube([volet_r - 3, 6, 8.5]);
            // bras vers la platine, derrière le plan de balayage
            hull() {
                translate([-9, -8, 14.5]) cube([9, 16, hub_z1 - 14.5]);   // côté fixe seulement
                translate([dos, -16, z_pied]) cube([cradle_plate_t, 32, 9]);
            }
            // platine du LiDAR
            translate([dos, 0, 0]) rotate([90, 0, 90]) linear_extrude(cradle_plate_t)
                polygon([[-16, z_pied], [16, z_pied], [demi, z_pied + 14], [demi, z_haut],
                         [-demi, z_haut], [-demi, z_pied + 14]]);
            // rebord de centrage
            translate([plate_x - 1, -(lidar_w / 2 + 2.5), lidar_bottom - 2.5])
                cube([3.5, lidar_w + 5, lidar_h + 5]);
        }
        // passage des vis du moteur à tête cylindrique (5,5 x 3) : le volet les
        // enjambe par une arche, et garde son appui au plateau et sur la butée
        difference() {
            cylinder(r = 25.5, h = 4.5);
            translate([0, 0, -1]) cylinder(r = 18, h = 7);
        }
        // arbre moteur et collier
        // trou en D : le méplat de l'arbre est pris par la mâchoire mobile (+X)
        intersection() {
            cylinder(d = nema_shaft_d + fit_arbre, h = nema_shaft_l - platine_t + 2, $fn = 48);
            translate([-5, -5, -1]) cube([5 + nema_meplat + fit_arbre / 2, 10, 40]);
        }
        // fente sur toute la hauteur, prolongée derrière l'arbre : il reste une
        // charnière de 4 mm, et toute la mâchoire +X se referme quand on serre
        translate([-0.75, -5, 0]) cube([1.5, 25, 30]);
        translate([-8, 12.5, 7]) rotate([0, 90, 0]) cylinder(d = m3_clear, h = 16);
        // écrou : son passage entame le volet, sinon il ne peut pas entrer
        translate([-volet_r - 1, 12.5, 7]) rotate([0, 90, 0]) cylinder(d = (m3_nut_af + 0.2) / cos(30), h = volet_r + 1 - 4.8, $fn = 6);
        // logement du LiDAR
        translate([plate_x, -lidar_w / 2 - 0.25, lidar_bottom - 0.25]) cube([5, lidar_w + 0.5, lidar_h + 0.5]);
        for (t = [[-lidar_hole_y, lidar_side_hole_z], [lidar_hole_y, lidar_side_hole_z], [0, lidar_top_hole_z]])
            translate([dos - 1, t[0], lidar_bottom + t[1]]) rotate([0, 90, 0])
                cylinder(d = lidar_screw_d, h = 12);
        // passage de la nappe
        translate([dos - 1, 0, 0]) rotate([90, 0, 90]) linear_extrude(cradle_plate_t + 6) hull() {
            translate([-lidar_cable_w / 2, z_pied + 12]) square([lidar_cable_w, 1]);
            translate([0, lidar_bottom + lidar_cable_h]) circle(d = lidar_cable_w);
        }
        // collier de maintien du câble
        for (s = [-1, 1]) translate([dos - 1, s * 11 - 1.4, z_pied + 13]) cube([cradle_plate_t + 2, 2.8, 5]);
    }
}
berceau();
