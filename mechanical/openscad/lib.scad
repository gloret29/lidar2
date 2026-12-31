// Primitives partagées
include <params.scad>

module rect_arrondi(x, y, r) { offset(r = r) square([2 * (x - r), 2 * (y - r)], center = true); }

module contour_boitier(e = 0) { rect_arrondi(int_x + e, int_y + e, 3 + max(e, -2)); }

// section de la tour : logement moteur + canal des fils
module contour_tour(e = 0) {
    offset(r = e) {
        square(2 * tour_int, center = true);
        translate([-canal_x, -canal_y]) square([2 * canal_x, canal_y]);
    }
}
