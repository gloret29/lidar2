// Visserie en place, têtes cylindriques : pour les vues et les contrôles de collision.
include <lib.scad>
// vis dont l'assise est à l'origine, tige vers -z
module vis(l, d = 3, tete = 5.5, h = 3) { translate([0, 0, -l]) cylinder(d = d, h = l + 0.01); cylinder(d = tete, h = h); }
module vis_moteur() for (c = [[1, 1], [1, -1], [-1, -1]])
    translate([c[0] * nema_pitch / 2, c[1] * nema_pitch / 2, 0]) vis(8);
module vis_butee() {
    translate([-nema_pitch / 2, nema_pitch / 2, butee_t]) vis(12);
    translate([-(sw_x0 + sw_l + 1) + 4, 9, -platine_t / 2]) rotate([0, -90, 0]) vis(12);
}
module vis_micro() for (s = [-1, 1])
    translate([-(sw_x0 + sw_l / 2 + s * sw_hole_pitch / 2), -(butee_y + 1 - sw_button - sw_w + 2.6), butee_t + sw_h]) vis(8, 1.7, 3.8, 1.6);
module vis_boitier() for (p = postes) translate([p[0], p[1], z_joint + 3]) vis(16);
module vis_carte() for (p = pcb_trous) translate([p[0], p[1] + pcb_y, z_carte + pcb_t]) vis(8);
module vis_berceau() {          // tourne avec la tête
    translate([7.5, -12.5, 7]) rotate([0, 90, 0]) vis(16);
    translate([-7.5, -12.5, 7]) rotate([0, 90, 0]) cylinder(d = m3_nut_af / cos(30), h = m3_nut_h, $fn = 6);
}
module vis_lidar() for (t = [[-lidar_hole_y, lidar_side_hole_z], [lidar_hole_y, lidar_side_hole_z], [0, lidar_top_hole_z]])
    translate([plate_x - cradle_plate_t, t[0], optical_z - lidar_h / 2 + t[1]]) rotate([0, -90, 0]) vis(12, 2.5, 4.5, 2.5);
