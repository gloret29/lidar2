# Mécanique

![Assemblage](renders/assemblage.png)

Quatre pièces, sans roulement, ni tige, ni accouplement : le berceau du LiDAR
serre directement l'arbre du moteur.

| Pièce | Rôle |
|---|---|
| `boitier` | carte électronique, trépied, prises |
| `tour` | tient le moteur et ferme le boîtier |
| `butee` | arrêt mécanique et microrupteur |
| `berceau` | porte le LiDAR sur la tranche, dans l'axe |
| `test_ajustements`, `test_lidar_fit` | coupons à imprimer en premier |

| Boîtier | Tour moteur | Butée |
|---|---|---|
| ![Boîtier](renders/boitier.png) | ![Tour moteur](renders/tour.png) | ![Butée](renders/butee.png) |

| Berceau du LiDAR | Coupon d'ajustements | Coupon LiDAR |
|---|---|---|
| ![Berceau](renders/berceau.png) | ![Coupon d'ajustements](renders/test_ajustements.png) | ![Coupon LiDAR](renders/test_lidar_fit.png) |

Toutes les cotes sont dans [`openscad/params.scad`](openscad/params.scad).

```bash
cd openscad && make          # STL dans ../stl/
../tools/controle.sh         # collisions, tête tournée de 0 à 186 degrés
```

## Choix

- **Sans roulements** : la tête est légère et le moteur a déjà deux roulements.
  Le jeu de l'arbre n'a pas été mesuré ; un balayage lent le sollicite peu.
- **Sens de rotation** : la tête s'écarte de la butée dans le sens
  **antihoraire** vu de dessus, comme le suppose [la transformation](../docs/geometry.md).
- **Zone aveugle** : sous le scanner, un cône d'environ 22° de demi-angle, soit
  un disque d'environ 0,6 m de rayon au sol pour un LiDAR à 1,5 m de haut. La
  butée le dépasse un peu sur un azimut étroit.
- **Hauteur totale** : 217 mm.
