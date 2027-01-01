// Vue d'ensemble (visualisation). psi : rotation de la tête, 0 = en butée, 182 = fin de balayage.
include <lib.scad>
use <boitier.scad>
use <tour.scad>
use <butee.scad>
use <berceau.scad>
use <visserie.scad>
psi = 0;
plan = true;
eclate = 0;

module moteur() {
    translate([-nema_body / 2, -nema_body / 2, -platine_t - nema_len]) cube([nema_body, nema_body, nema_len]);
    translate([0, 0, -platine_t]) cylinder(d = nema_boss_d, h = 2);
    translate([0, 0, -platine_t]) intersection() {   // arbre en D, méplat vers +X comme le trou du berceau
        cylinder(d = nema_shaft_d, h = nema_shaft_l);
        translate([-5, -5, 0]) cube([5 + nema_meplat, 10, 40]);
    }
    translate([-8.5, -nema_body / 2 - 8, -platine_t - nema_len]) cube([17, nema_body / 2 + 8, 11]);
}
module carte() {
    translate([0, pcb_y, z_carte]) {
        linear_extrude(pcb_t) difference() {
            square([pcb_l, pcb_w], center = true);
            translate(pcb_encoche) translate([0, -20]) square([30, 20]);
        }
        // pièces de la carte v2.3, cotes des fiches fournisseur
        for (y = [-3.8, -29.2]) translate([-38.1, y - 1.25, pcb_t]) cube([56.2, 2.5, 8.5]);   // J10, J11
        translate([-41.5, -30.5, pcb_t + 11]) cube([69, 28, 5]);       // ESP32, broches comprises
        for (y = [17, 4.3]) translate([-2.2, y - 1.25, pcb_t]) cube([20.4, 2.5, 8.5]);        // U1A, U1B
        translate([-2.5, 3, pcb_t + 8.5]) cube([21, 15.5, 16.5]);      // TMC2209 et radiateur
        translate([-31.9, 21, pcb_t]) cube([61.5, 10.8, 14.1]);        // borniers
        translate([27.3, 2.4, pcb_t]) cube([14.9, 9.5, 10.8]);         // prise 12 V
        translate([-10.6, 10.1, pcb_t]) cube([6.8, 6.8, 8]);           // C1
        translate([-39.5, 1.5, pcb_t]) cube([21, 16, 14]);             // MPU6050
        translate([18.8, 2.5, pcb_t]) cube([7.8, 11.7, 11]);           // convertisseur 5 V
    }
}
// microrupteur ; levier au repos, ou enfoncé quand le volet est en butée
module micro(libre = false) mirror([0, 1, 0]) translate([-sw_x0, butee_y - sw_trou_arret, butee_t]) {
    linear_extrude(sw_h) polygon([[0, -sw_trou_bas], [-sw_l, -sw_trou_bas], [-sw_l, sw_w - sw_trou_bas - 0.7],
        [-10.5, sw_w - sw_trou_bas - 0.7], [-9.8, sw_w - sw_trou_bas], [0, sw_w - sw_trou_bas]]);
    for (x = [2.3, 11.1, 18.1]) translate([-x - 0.4, -sw_trou_bas - 3.7, sw_h / 2 - 1.6]) cube([0.8, 3.8, 3.2]);
    y = libre ? sw_levier_libre - 0.3 : sw_trou_arret - 0.35;
    translate([0, 0, (sw_h - 4) / 2]) linear_extrude(4) polygon([[-3.6, 7.7], [-3.6, 7.95], [-sw_levier, y + 0.3], [-sw_levier, y]]);
}
module lidar() {
    translate([plate_x, -lidar_w / 2, optical_z - lidar_h / 2]) cube([lidar_thk, lidar_w, lidar_h]);
}
module assemblage() {
    translate([0, 0, -2 * eclate]) color("#666a70") boitier();
    translate([0, 0, -1.4 * eclate]) { color("#1b7f3a") carte(); color("silver") vis_carte(); }
    color("#4a90d9") tour();
    translate([0, 0, 0.15 * eclate]) color("silver") { vis_moteur(); vis_boitier(); }
    translate([0, 0, -0.7 * eclate]) color("#404448") moteur();
    translate([0, 0, 0.3 * eclate]) { color("#c0392b") butee(); color("#222222") micro(); color("silver") { vis_butee(); vis_micro(); } }
    translate([0, 0, eclate]) rotate([0, 0, psi]) {
        color("#e8a33d") berceau();
        color("silver") { vis_berceau(); vis_lidar(); }
        color("#2b2f33") translate([eclate, 0, 0]) lidar();
        if (plan) color([1, 0.25, 0.25, 0.18]) translate([0, 0, optical_z]) rotate([0, 90, 0])
            cylinder(d = 220, h = 0.6, center = true);
    }
}
assemblage();
