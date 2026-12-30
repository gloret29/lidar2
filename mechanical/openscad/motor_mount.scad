// ============================================================
//  04 — Support moteur
//  Se visse sur la face avant du NEMA 17 (4 x M3 à tête fraisée),
//  puis ses trois pieds se vissent au plateau par le dessous.
//  Repère local : z = 0 sur la face supérieure du plateau.
//
//  Impression : retourné, plateau du support sur le lit. Sans support.
// ============================================================

include <lib.scad>

module motor_mount() {
    difference() {
        union() {
            translate([0, 0, nema_len]) cylinder(d = mount_d, h = mount_t);
            for (a = mount_leg_angles)
                rotate([0, 0, a])
                    translate([mount_leg_r, 0, 0])
                        cylinder(d = mount_leg_d, h = nema_len + 0.01);
        }
        // bossage de centrage et arbre
        translate([0, 0, nema_len - 0.1]) cylinder(d = nema_boss_d + 0.8, h = mount_t + 0.2);
        // vis dans la face avant du moteur
        for (x = [-1, 1], y = [-1, 1])
            translate([x * nema_pitch / 2, y * nema_pitch / 2, nema_len - 0.1]) {
                cylinder(d = m3_clear, h = mount_t + 0.2);
                translate([0, 0, mount_t - 1.7]) cylinder(d1 = m3_clear, d2 = 6.6, h = 1.81);
            }
        // inserts en pied
        for (a = mount_leg_angles)
            rotate([0, 0, a])
                translate([mount_leg_r, 0, -0.1])
                    cylinder(d = insert_m3_d, h = insert_m3_l + 0.1);
    }
}

motor_mount();
