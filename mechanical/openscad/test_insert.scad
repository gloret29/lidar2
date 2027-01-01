// Essai de l'insert de trépied : trous de 7,3 / 7,5 / 7,7 mm, repérés par 1, 2 ou 3 encoches.
$fn = 64;
difference() {
    cube([52, 18, 13]);
    for (i = [0:2]) {
        translate([10 + 16 * i, 9, 2]) cylinder(d = 7.3 + 0.2 * i, h = 12);
        for (k = [0:i]) translate([10 + 16 * i + (k - i / 2) * 2.5 - 0.6, -1, 9]) cube([1.2, 2, 5]);
    }
}
