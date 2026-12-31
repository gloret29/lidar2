// Pièces tournées dans leur sens d'impression, posées sur z = 0 (utilisé par le Makefile).
include <params.scad>
use <boitier.scad>
use <tour.scad>
use <butee.scad>
use <berceau.scad>
piece = "boitier";
if (piece == "boitier") translate([0, 0, -z_fond]) boitier();
if (piece == "tour") rotate([180, 0, 0]) tour();
if (piece == "butee") translate([0, 0, butee_y]) rotate([90, 0, 0]) butee();
if (piece == "berceau") translate([0, 0, -hub_z0]) berceau();
