// ============================================================
//  Scanner 3D LiDAR — paramètres partagés
//  Toutes les cotes sont en millimètres.
//
//  Repère d'assemblage : z = 0 sur la face SUPÉRIEURE du plateau
//  de base. L'axe de rotation (lacet psi) est l'axe Z.
// ============================================================

// Finesse de facettisation adaptative : les petits perçages restent
// légers, les grands diamètres restent lisses.
$fa = 4;
$fs = 0.6;

// ------------------------------------------------------------
//  Ajustements d'impression
//  À recalibrer sur votre imprimante avec mechanical/openscad/
//  test_fits.scad avant d'imprimer les pièces définitives.
// ------------------------------------------------------------
fit_press = 0.15;   // serré   : roulement — encoche 5 du coupon (delta +0,15 → Ø22,15)
fit_slide = 0.45;   // glissant: tige — encoche 4 (delta +0,10 → Ø8,45)
fit_free = 0.50;    // libre   : dégagements

// ------------------------------------------------------------
//  Roulement 608ZZ
// ------------------------------------------------------------
bearing_od = 22;
bearing_id = 8;
bearing_w = 7;

// ------------------------------------------------------------
//  Arbre vertical (tige acier rectifiée Ø8 h6)
// ------------------------------------------------------------
shaft_d = 8;
// Longueur utile : de l'accouplement (z 65) au sommet du moyeu (z 180).
// Ne PAS dépasser 180 : au-delà, la tige pénètre dans le corps du LD19.
shaft_len = 115;

// ------------------------------------------------------------
//  Moteur NEMA 17 (17HS4401)
// ------------------------------------------------------------
nema_body = 42.3;
nema_len = 40;       // longueur du corps (marge : 38 mm réels)
nema_pitch = 31;     // entraxe carré des 4 vis M3
nema_boss_d = 22;    // bossage de centrage
nema_boss_h = 2;
nema_shaft_d = 5;
nema_shaft_l = 24;

// ------------------------------------------------------------
//  Accouplement flexible 5 mm -> 8 mm (type mâchoires / araignée)
// ------------------------------------------------------------
coupler_d = 19;
coupler_l = 25;

// ------------------------------------------------------------
//  LiDAR — STL-19P / FHL-LD19P (LDROBOT, 3 oreilles de fixation)
//  Câble vers le bas au montage sur le berceau.
//  ATTENTION : lidar_optical_offset à VÉRIFIER au pied à coulisse.
//  Voir docs/calibration.md § « Mesure du décalage optique ».
//  Perçage : datasheet STL-19P § 5.1, vue de la face de fixation.
//  Repère : bord des 2 oreilles + connecteur ZH1.5T = bas du berceau.
//  Corps 38,59 × 38,59 ; envergure 54 ; longueur hors-tout 46,29.
//  3 × Φ2,5 通孔, lamage capteur Φ4,46 × 2 (pas sur le berceau).
// ------------------------------------------------------------
lidar_w = 54;                  // envergure Y (2 oreilles)
lidar_h = 46.29;               // longueur Z hors-tout (oreille simple comprise)
lidar_body = 38.59;            // côté du corps, hors oreille simple
lidar_thk = 34.8;              // profondeur X
lidar_optical_offset = 22;     // plan de balayage / face de fixation  <-- À VÉRIFIER
lidar_screw_d = 2.8;           // M2,5 traversant, jeu impression
lidar_hole_y = 23.4;           // 46,8 / 2
// Entraxe vertical paire câble → oreille simple = 31,92 (pas 38,59 = corps)
lidar_hole_span_z = 31.92;
lidar_top_hole_z = 42.69;      // oreille simple, depuis le bord câble
lidar_side_hole_z = lidar_top_hole_z - lidar_hole_span_z;  // 10,77
lidar_cable_w = 16;            // passage nappe : fente dans platine + rebord
lidar_cable_h = 14;            // hauteur depuis le bas du footprint

// ------------------------------------------------------------
//  Visserie M3
// ------------------------------------------------------------
m3_clear = 3.4;
m3_head_d = 6.2;
m3_head_h = 3.2;
m3_nut_af = 5.6;   // entreplat
m3_nut_h = 2.7;

// ------------------------------------------------------------
//  Insert laiton 1/4"-20 UNC (fixation trépied)
// ------------------------------------------------------------
insert_qtr_d = 8.4;
insert_qtr_l = 13;

// ------------------------------------------------------------
//  Plateau de base
// ------------------------------------------------------------
plate_d = 130;
plate_t = 8;
tripod_boss_d = 30;
tripod_boss_h = 19.6;    // dépasse de 0,6 mm sous le boîtier
tower_bolt_circle = 106;   // hors du cône : têtes de vis accessibles

// ------------------------------------------------------------
//  Colonne à roulements  (z local = 0 sur la face inférieure,
//  qui repose sur la face supérieure du plateau)
// ------------------------------------------------------------
tower_flange_d = 118;
tower_flange_t = 6;
tower_base_d = 96;
tower_top_d = 34;
tower_cone_top_z = 100;   // fin du cône
tower_total_h = 133;      // hauteur totale
tower_cavity_d = 62;      // dégagement moteur (diagonale NEMA 17 = 59.8 mm)
tower_cavity_top_z = 42;
tower_throat_d = 26;      // dégagement accouplement (Ø19)
tower_throat_z = 78;

bearing_lo_z = 82;        // face inférieure du roulement bas
bearing_hi_z = 122;       // face inférieure du roulement haut
bearing_relief_d = 23.5;   // au-dessus du roulement haut : passage
bearing_shoulder_d = 19.8; // entre les roulements : appui des bagues extérieures

// ------------------------------------------------------------
//  Berceau LiDAR  (cotes en repère d'assemblage global)
// ------------------------------------------------------------
hub_d = 18;
hub_z0 = 140;
hub_z1 = 180;
hub_top_d = 12;          // rétreint pour limiter l'occultation au nadir
web_z0 = 176;
web_z1 = 188;
web_hw = 7;              // demi-largeur en Y
plate_x = -22;           // face de fixation du LiDAR (= -lidar_optical_offset)
cradle_plate_t = 7;
optical_z = 205;         // hauteur du centre optique  => centre du nuage

// ------------------------------------------------------------
//  Carte électronique v1.0 (voir carte/) et boîtier sous plateau
//  Repère carte -> scanner : x inchangé, y inversé, composants vers le bas.
// ------------------------------------------------------------
pcb_half = 48;            // demi-côté du circuit (96 x 96, coins coupés)
pcb_t = 1.6;
pcb_hole_d = 32;          // passage du bossage trépied
pcb_screw = 33.5;         // vis M3 en (+-33,5 ; +-33,5)
pcb_standoff = 4;         // sous le plateau : laisse passer les soudures
box_h = 19;               // hauteur sous le plateau
box_floor = 2;
box_wall = 2;
box_in_half = 55;         // demi-côté intérieur
box_in_r = 63;            // rayon intérieur sur les diagonales
box_post_r = 59;
box_post_angles = [58, 135, 225, 302];
cable_angles = [35, -35]; // passages de câbles plateau + colonne
cable_r = 56.5;

insert_m3_d = 4.2;        // insert laiton M3 à chaud
insert_m3_l = 5.5;

// ------------------------------------------------------------
//  Support moteur (vissé par la face avant du NEMA 17)
// ------------------------------------------------------------
mount_t = 4;
mount_d = 57;
mount_leg_d = 7.5;
mount_leg_r = 25.5;
mount_leg_angles = [90, 180, 270];   // la face à 0° reste libre : connecteur

// ------------------------------------------------------------
//  Microrupteur de fin de course (20 x 10 x 6,4 mm, contact NF)
// ------------------------------------------------------------
sw_l = 20;                // radial
sw_w = 10;                // sens d'actionnement
sw_h = 6.4;               // épaisseur (axe des vis)
sw_hole_pitch = 9.5;
sw_hole_d = 1.8;          // avant-trou pour vis M2
sw_button = 1.2;          // dépassement du poussoir libre
sw_z0 = 135.5;            // face d'appui du microrupteur
buttress_top = 143;       // ne rien mettre plus haut : les oreilles passent à 144
