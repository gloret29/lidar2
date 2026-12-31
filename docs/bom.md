# Nomenclature — version économique

## Déjà en main

| Pièce | Remarque |
|---|---|
| LiDAR STL-19P et son câble | 3 vis M2,5 |
| Moteur NEMA 17 (17HS4401) | arbre de 5 mm, long de 24 mm |
| Carte ESP32-S3 DevKitC-1 N16R8 | écart des broches à mesurer, voir plus bas |
| Module TMC2209 v2.0 | format StepStick, avec son radiateur |
| Module MPU6050 GY-521 | |
| Insert laiton 1/4"-20 | Ø8 × 10 mm |
| Convertisseur 12 V → 5 V | s'il est déjà là, il remplace U3 |

## À acheter

| Pièce | Quantité | Repère |
|---|---|---|
| Carte v2.1, petites pièces déjà posées par JLCPCB | 1 | [`fabrication/`](../fabrication/README.md) |
| Bloc secteur 12 V, **2 A**, prise 5,5 × 2,1 mm, + au centre | 1 | |
| Embase jack 5,5 × 2,1 mm, type DC-005 | 1 | J1 |
| Bornier à vis 2 points, pas 5,08 mm | 6 | J2 à J7 |
| Barrette femelle 22 points, pas 2,54 mm | 2 | J10, et J11 **ou** J12 |
| Barrette femelle 8 points, pas 2,54 mm | 2 | U1 |
| Convertisseur 5 V 1 A à 3 broches, type K7805-1000 | 1 | U3, **ou** le module déjà en main sur J9 |
| Microrupteur 20 × 10 × 6,4 mm, contact NF | 1 | fin de course |

Les résistances, condensateurs et diodes (R1 à R8, C1 à C8, D1, D2) sont posés
par JLCPCB : rien à acheter. Leur liste est dans
[`BOM-JLCPCB.csv`](../fabrication/BOM-JLCPCB.csv).

## Visserie

| Vis | Quantité | Où |
|---|---|---|
| M3 × 10 fraisée | 3 | moteur |
| M3 × 12 cylindrique | 2 | butée : une dans le moteur, une sur le côté |
| M3 × 16 cylindrique | 5 | 4 pour fermer le boîtier, 1 pour serrer le berceau |
| M3 × 8 | 4 | carte |
| Écrou M3 | 1 | collier du berceau |
| M2,5 × 12 | 3 | LiDAR, longueur à vérifier : 7 mm de plastique à traverser |
| M2 × 10 | 2 | microrupteur |

Sauf pour le moteur et le berceau, les vis M3 taillent leur filet dans le
plastique : aucun insert M3.

## Ce qui disparaît par rapport à la carte v1.3

Puces soudées, négociation USB-C, batterie, tige de 8 mm,
accouplement flexible, roulements, colonne, plateau et inserts M3.
