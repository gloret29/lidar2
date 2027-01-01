// ============================================================
//  Scanner 3D LiDAR, version économique — paramètres partagés (mm)
//
//  z = 0 : dessus de la platine moteur. L'axe Z est l'axe du moteur,
//  qui est aussi l'axe de rotation : le berceau serre l'arbre moteur.
//  Pose de repos (tête en butée) : dos du berceau côté -X.
//  Le balayage tourne ensuite dans le sens ANTIHORAIRE vu de dessus :
//  c'est le sens que suppose la transformation (docs/geometry.md). Le
//  sens inverse donnerait un nuage en miroir.
// ============================================================
$fa = 4;
$fs = 0.6;

// ---- Ajustements (à régler avec test_ajustements.scad)
fit_arbre = 0.30;    // alésage du berceau sur l'arbre de 5 mm, serré ensuite par une vis
vis_plast = 2.8;     // avant-trou : une vis M3 y taille son filet dans le plastique
paroi = 2.4;

// ---- Moteur NEMA 17 (StepperOnline 17HE15-1504S)
nema_body = 42.3;
nema_len = 38;
nema_pitch = 31;
nema_boss_d = 22;
nema_shaft_d = 5;
nema_meplat = 2.0;    // du centre au méplat : 4,5 - 2,5 (fiche moteur), sur les 20 mm du bout
nema_shaft_l = 24;   // depuis la face avant : 23,5 réels, 0,5 de marge

// ------------------------------------------------------------
//  LiDAR — STL-19P / FHL-LD19P (LDROBOT, 3 oreilles de fixation)
//  Câble vers le bas au montage sur le berceau.
//  22,2 mm = base de la partie ronde (12,8 sous le sommet), PAS le plan laser (27,2).
//  Voir docs/calibration.md § « Mesure du décalage optique ».
//  Perçage : datasheet STL-19P § 5.1, vue de la face de fixation.
//  Repère : bord des 2 oreilles + connecteur ZH1.5T = bas du berceau.
//  Corps 38,59 × 38,59 ; envergure 54 ; longueur hors-tout 46,29.
//  3 × Φ2,5 通孔, lamage capteur Φ4,46 × 2 (pas sur le berceau).
// ------------------------------------------------------------
lidar_w = 54;                  // envergure Y (2 oreilles)
lidar_h = 46.29;               // longueur Z hors-tout (oreille simple comprise)
lidar_body = 38.59;            // côté du corps, hors oreille simple
lidar_thk = 35;                // profondeur X
lidar_optical_offset = 27.2;   // plan de balayage / face de fixation : 35 - 7,8 (fiche STL-19P v1.0 § 5.1)
lidar_screw_d = 2.8;           // M2,5 traversant, jeu impression
lidar_hole_y = 23.4;           // 46,8 / 2
// Entraxe vertical paire câble → oreille simple = 31,92 (pas 38,59 = corps)
lidar_hole_span_z = 31.92;
lidar_top_hole_z = 42.69;      // oreille simple, depuis le bord câble
lidar_side_hole_z = lidar_top_hole_z - lidar_hole_span_z;  // 10,77
lidar_cable_w = 16;            // passage nappe : fente dans platine + rebord
lidar_cable_h = 14;            // hauteur depuis le bas du footprint

// ---- Vis M3
m3_clear = 3.4;
m3_head_d = 6.2;
m3_head_h = 3.2;
m3_nut_af = 5.6;
m3_nut_h = 2.7;

// ---- Carte porteuse v2.3 (84 x 62), composants vers le haut
pcb_l = 84;
pcb_w = 62;
pcb_t = 1.6;
pcb_y = -7.5;                 // centre de la carte par rapport à l'axe
pcb_trous = [[-38, 27], [38, 27], [-38, -16], [36.5, -15.5]];
pcb_encoche = [32, -21];

// ---- Boîtier
int_x = 43;                   // demi-largeurs intérieures
int_y = 39;
fond = 3;
entretoise = 15;              // laisse passer l'insert de trépied sous la carte
haut_composants = 26;
insert_qtr_d = 7.5;           // insert laiton 1/4"-20 de 8 mm de diamètre extérieur et 10 de long
insert_qtr_l = 13;

// ---- Tour moteur
platine_t = 6;
tour_int = 21.6;              // demi-côté du logement moteur
tour_ext = tour_int + paroi;  // 24
canal_x = 11;                 // canal des fils
canal_y = 32;                 // côté -Y : milieu de la course de la tête
z_evase = -34;                // début de l'évasement vers le boîtier
z_joint = -60;                // plan de joint tour / boîtier
z_carte = z_joint - haut_composants - pcb_t;       // dessous de la carte
z_fond = z_carte - entretoise - fond;              // dessous du boîtier
postes = [[38.8, 34.8], [-38.8, 34.8], [38.8, -34.8], [-36, -44]];

// ---- Berceau
optical_z = 85;               // hauteur du centre optique
plate_x = -lidar_optical_offset; // face de fixation du LiDAR : le plan laser passe par l’axe
cradle_plate_t = 7;
hub_d = 18;
hub_z0 = 1;
hub_z1 = 22;

// ---- Microrupteur KW11-3Z à levier, contact NF (bout du levier vers l'extérieur)
sw_l = 19.8;                    // radial
sw_w = 10.2;                  // sens d'appui (Y)
sw_h = 6.4;
sw_hole_pitch = 9.5;
sw_hole_d = 1.8;
sw_trou_bas = 2.45;           // axe des trous -> dessous du corps (côté bornes)
sw_trou_arret = 8.2;          // axe des trous -> plan d'arrêt ; le levier déclenche vers 8,9
sw_levier = 19.4;             // bord du corps -> bout du levier
sw_levier_libre = 12.4;       // axe des trous -> bout du levier au repos
sw_x0 = 12.5;                 // bord côté axe
butee_y = 4.5;                // plan d'arrêt mécanique du volet
butee_t = 3.7;                // filet de 3,6 mm pour les M2 x 10
butee_x = 34;
volet_r = 33;
