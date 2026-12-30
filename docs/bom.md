# Nomenclature

## A. Carte électronique

À commander chez JLCPCB, assemblée : voir
[`../fabrication/README.md`](../fabrication/README.md). Elle remplace l'ESP32
DevKitC, le module TMC2209, le MPU6050, le trigger PD et le convertisseur 5 V.

## B. Éléments à brancher

| Réf | Composant | Qté | Remarques |
|---|---|---|---|
| B1 | LiDAR STL-19P (FHL-LD19P) | 1 | 5 000 mesures/s, 3 oreilles M2,5 |
| B2 | Moteur NEMA 17 pas à pas 4 fils (17HS4401) | 1 | corps ≤ 40 mm ; pas de brushless |
| B3 | Power bank USB-C PD proposant **15 V** (ou 12 V) | 1 | 30 W suffisent |
| B4 | Microrupteur 20 × 10 × 6,4 mm, sans levier (type V-15 miniature / KW12) | 1 | contact NF, trous espacés de 9,5 mm |
| B5 | Câble USB-C 60 W, et un câble USB-C de données | 1 + 1 | |
| B6 | Fil souple AWG 24-26 | 1 m | fin de course |

## C. Mécanique

| Réf | Composant | Qté | Rôle |
|---|---|---|---|
| C1 | Roulement 608ZZ | 2 | axe vertical |
| C2 | Tige acier rectifiée Ø8 h6, coupée à **115 mm** | 1 | axe |
| C3 | Accouplement flexible 5 → 8 mm, Ø19 × 25 | 1 | moteur / tige |
| C4 | Insert laiton 1/4"-20 × 10 × 8 mm | 1 | trépied |
| C5 | Insert laiton M3, Ø ext. 4,6 × 5 mm environ | 11 | 3 support moteur, 4 carte, 4 boîtier |
| C6 | Vis M3 × 8 tête fraisée | 4 | face avant du moteur (**pas plus de 8 mm**) |
| C7 | Vis M3 × 8 | 3 | support moteur, par le dessous |
| C8 | Vis M3 × 6 | 4 | carte |
| C9 | Vis M3 × 16 | 4 | boîtier |
| C10 | Vis M3 × 20 + écrou | 4 | colonne |
| C11 | Vis M3 × 25 + écrou | 1 | collier du berceau |
| C12 | Vis M2,5 × 10 + écrou | 3 | LiDAR |
| C13 | Vis à tôle M2 × 10 | 2 | microrupteur |

## D. Pièces imprimées

| Pièce | Rôle |
|---|---|
| `test_fits`, `test_lidar_fit` | coupons d'ajustement, **à imprimer en premier** |
| `base_plate` | plateau, trépied, supports de la carte |
| `motor_mount` | support du moteur par sa face avant |
| `bearing_tower` | colonne, roulements, butée, fin de course |
| `spacer` | entretoise de 11 mm entre roulement haut et berceau |
| `lidar_cradle` | tête tournante |
| `enclosure` | boîtier sous le plateau |
