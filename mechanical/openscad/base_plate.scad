// ============================================================
//  01 — Plateau de base
//  Insert trépied 1/4"-20, support moteur, colonne, carte (dessous)
//
//  Impression : POSÉ À L'ENVERS (face supérieure sur le plateau),
//  bossage et entretoises vers le haut. Aucun support.
// ============================================================

include <lib.scad>

module base_plate() {
    difference() {
        union() {
            cylinder(d = plate_d, h = plate_t);
            translate([0, 0, -tripod_boss_h])
                cylinder(d = tripod_boss_d, h = tripod_boss_h);
            // entretoises de la carte
            for (x = [-1, 1], y = [-1, 1])
                translate([x * pcb_screw, y * pcb_screw, -pcb_standoff])
                    cylinder(d = 7.5, h = pcb_standoff);
        }

        // --- Insert laiton 1/4"-20, posé par le dessous ---
        translate([0, 0, -tripod_boss_h - 0.1])
            cylinder(d = insert_qtr_d, h = insert_qtr_l + 0.1);
        translate([0, 0, -tripod_boss_h - 0.1])
            cylinder(d1 = insert_qtr_d + 1.6, d2 = insert_qtr_d, h = 1.7);

        // --- Inserts M3 de la carte ---
        for (x = [-1, 1], y = [-1, 1])
            translate([x * pcb_screw, y * pcb_screw, -pcb_standoff - 0.1])
                cylinder(d = insert_m3_d, h = insert_m3_l + 0.1);

        // --- Vis du support moteur : têtes noyées dans la face inférieure ---
        for (a = mount_leg_angles)
            rotate([0, 0, a])
                translate([mount_leg_r, 0, -0.1]) {
                    cylinder(d = m3_clear, h = plate_t + 0.2);
                    cylinder(d = m3_head_d + 0.4, h = m3_head_h + 0.6);
                }

        // --- Fixation de la colonne : 4 x M3 ---
        for (i = [0:3])
            rotate([0, 0, 90 * i])
                translate([tower_bolt_circle / 2, 0, -0.1]) {
                    cylinder(d = m3_clear, h = plate_t + 0.2);
                    nut_pocket(h = m3_nut_h + 0.3);
                }

        // --- Passages de câbles, hors de la carte ---
        for (a = cable_angles)
            rotate([0, 0, a])
                translate([cable_r, 0, 0]) rotate([0, 0, 90])
                    cable_slot(len = 9, width = 6, h = plate_t);

        // --- Inserts M3 du boîtier (par le dessous) ---
        for (a = box_post_angles)
            rotate([0, 0, a])
                translate([box_post_r, 0, -0.1])
                    cylinder(d = insert_m3_d, h = insert_m3_l + 0.1);

        // --- Repère d'azimut zéro ---
        translate([plate_d / 2 - 6, -1.2, plate_t - 1])
            cube([8, 2.4, 1.2]);
    }
}

base_plate();
