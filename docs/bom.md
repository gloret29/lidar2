# Nomenclature — version économique

## Déjà en main

| Pièce | Remarque |
|---|---|
| LiDAR STL-19P et son câble | 3 vis M2,5 |
| Moteur NEMA 17 StepperOnline **17HE15-1504S** | 1,5 A, corps de 38 mm, arbre de 5 mm à méplat, long de 23,5 mm |
| Carte ESP32-S3 DevKitC-1 N16R8 | écart des broches à mesurer, voir plus bas |
| Module TMC2209 v2.0 | format StepStick, avec son radiateur |
| Module MPU6050 GY-521 | |
| Insert laiton 1/4"-20 à poser à chaud | 10 mm de long, 8 mm de diamètre extérieur (« 1/4-20 × 10 × 8 ») |

## À acheter

| Pièce | Quantité | Repère |
|---|---|---|
| Carte v2.3, assemblée par JLCPCB | 1 | [`fabrication/`](../fabrication/README.md) |
| Bloc secteur 12 V, **2 A**, prise 5,5 × 2,1 mm, + au centre, protégé contre les courts-circuits | 1 | |
| Microrupteur KW11-3Z, 19,8 × 10,2 × 6,4 mm, 3 bornes, **à levier droit** | 1 | fin de course, sur la pièce 3D |
| Fil souple fin, 2 × 30 cm environ, et gaine thermorétractable | 1 | fin de course |
| PETG, environ 250 g coupons compris | 1 | pièces 3D |

Les résistances, condensateurs, diodes, borniers, le convertisseur 5 V, la prise 12 V et les barrettes de
l'ESP32 (J10, J11) et du TMC2209 sont posés par JLCPCB : rien à acheter. Leur liste est dans
[`BOM-JLCPCB.csv`](../fabrication/BOM-JLCPCB.csv).

## Visserie

| Vis | Quantité | Où |
|---|---|---|
| M3 × **8** fraisée ou cylindrique | 3 | moteur : ses trous n'ont que 4 mm de profondeur, pas de vis plus longue |
| M3 × 12 cylindrique | 2 | butée : une dans le moteur, une sur le côté |
| M3 × 16 cylindrique | 5 | 4 pour fermer le boîtier, 1 pour serrer le berceau |
| M3 × 8 | 4 | carte |
| Écrou M3 | 1 | collier du berceau |
| M2,5 × 12 | 3 | LiDAR, longueur à vérifier : 7 mm de plastique à traverser |
| M2 × **10** | 2 | microrupteur |

Sauf pour le moteur et le berceau, les vis M3 taillent leur filet dans le
plastique : aucun insert M3.

## Ce qui disparaît par rapport à la carte v1.3

Puces soudées, négociation USB-C, batterie, tige de 8 mm,
accouplement flexible, roulements, colonne, plateau et inserts M3.
