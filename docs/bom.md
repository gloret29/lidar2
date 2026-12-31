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
| Circuit imprimé nu, 2 couches, 84 × 62 mm | 1 (vendu par 5) | [`fabrication/`](../fabrication/README.md) |
| Bloc secteur 12 V, **2 A**, prise 5,5 × 2,1 mm, + au centre | 1 | |
| Embase jack 5,5 × 2,1 mm, type DC-005 | 1 | J1 |
| Bornier à vis 2 points, pas 5,08 mm | 6 | J2 à J7 |
| Barrette femelle 22 points, pas 2,54 mm | 2 | J10, et J11 **ou** J12 |
| Barrette femelle 8 points, pas 2,54 mm | 2 | U1 |
| Convertisseur 5 V 1 A à 3 broches, type K7805-1000 | 1 | U3, **ou** le module déjà en main sur J9 |
| Diode Schottky 1N5822 | 1 | D1 |
| Diode Schottky 1N5819 | 1 | D2 |
| Condensateur chimique 470 µF 25 V, Ø10 mm | 1 | C1 |
| Condensateur chimique 220 µF 16 V, Ø8 mm | 1 | C5 |
| Condensateur céramique 100 nF 50 V | 3 | C2, C3, C4 |
| Résistances 1/4 W : 1 kΩ | 4 | R2, R3, R4, R8 |
| Résistances 1/4 W : 2,2 k, 10 k, 15 k, 100 kΩ | 1 de chaque | R7, R1, R6, R5 |
| Microrupteur 20 × 10 × 6,4 mm, contact NF | 1 | fin de course |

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

Assemblage JLCPCB, puces soudées, négociation USB-C, batterie, tige de 8 mm,
accouplement flexible, roulements, colonne, plateau et inserts M3.
