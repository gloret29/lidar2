# Scanner LiDAR : carte unique assemblée par JLCPCB

État au 31/12/2026 : schéma, circuit et fichiers de fabrication faits et contrôlés sous KiCad. Carte pas encore fabriquée.

## Principe
Une seule carte, composants CMS soudés par JLCPCB, fixée rigidement au plateau de base
(le capteur d'inclinaison doit être solidaire du plateau).

## Composants vérifiés (stock JLCPCB/LCSC au 30/12/2026)
| Fonction | Référence | Code | Prix indicatif |
|---|---|---|---|
| Microcontrôleur | ESP32-S3-WROOM-1-N16R8 | C2913202 | 5,59 $ |
| Driver moteur | TMC2209-LA-T | C2150710 | 2,89 $ |
| Capteur d'inclinaison | LSM6DS3TR-C (remplace le MPU6050, ~22 $) | C967633 | 1,33 $ |
| Négociation USB PD | CH224A (CH224K en rupture) | C42459160 | 0,45 $ |
| Convertisseur 5 V 2 A | AP63205WU-7 | C2071056 | 0,43 $ |
| Régulateur 3,3 V | AP2112K-3.3 | C51118 | — |
| Prises USB-C | TYPE-C-31-M-12 | C165948 | 0,19 $ |
| Protection ESD USB | USBLC6-2SC6 | C7519 | 0,17 $ |
| Diodes | SS34 | C8678 | 0,03 $ |
| Protection surtension | SMBJ18A (tient 18 V, rail prévu 15 V) | C353379 | 0,04 $ |
| Fusible réarmable | 1812L200/24GR | C18198341 | 0,07 $ |
| Résistances de mesure 110 mΩ | FRL1206FR110TS | C2934288 | 0,01 $ |
| Condensateur 100 µF 35 V, 300 mA d'ondulation | 35TZV100M6.3X8 | C88744 | 0,13 $ |
| Bornier à vis 4 points | DB125-3.5-4P | C2757925 | 0,40 $ |
| Bornier à vis 3 points | voir BOM | C466971 | — |
| Connecteur moteur | JST B4B-XH-A | C144395 | 0,05 $ |
| Connecteur LiDAR | ZH1.5 4 points | C2845552 | 0,05 $ |
| Connecteur fin de course | JST B3B-XH-A | C144394 | 0,05 $ |
| Transistor de démarrage progressif | AO3407A | C347478 | 0,04 $ |
| Boutons | TS-1187A | C318884 | 0,02 $ |

## Choix de conception
- USB-C "ALIM" : 15 V par défaut (12 V par cavalier), car le 12 V n'est pas garanti en USB PD.
- USB-C "PROG" séparée, réunie au 5 V par diodes avant le régulateur 3,3 V : pas de conflit, mais elle n'alimente pas le LiDAR.
- Borniers à vis, avec en parallèle les connecteurs JST/ZH pour les câbles d'origine.
- Entrée fin de course : remplace le homing StallGuard, peu fiable à 1,7 tr/min.
- Sortie DIAG du driver reliée à une broche, non utilisée.
- Condensateur sur l'alimentation moteur, fusible, protection contre les surtensions.

## Masse et découplage (v1.1)
- 4 couches : pistes / plan de masse plein / plan 3,3 V plein / pistes.
- Un via au ras de chaque pastille de masse et de 3,3 V, plusieurs pour la puissance.
- Condensateurs au plus près des broches ; distances contrôlées par `outils/masse.py`.
- Démarrage progressif (Q1) : appel de courant simulé d'environ 0,8 A (voir v1.3).
- La v1.0, en 2 couches, avait une masse insuffisante : ne pas la fabriquer.

## Relecture sur fiches techniques (v1.2)
- Brochage des puces et valeurs relus dans les fiches : CH224A, AP63205, AP2112K,
  TMC2209, LSM6DS3TR-C, AO3407A ; broches de l'ESP32 comparées au firmware.
- **LED D4 à D6** : le fournisseur numérote l'anode 1, KiCad la cathode. Elles
  auraient été posées à l'envers ; `empreintes.py` détecte maintenant ce cas.
- **C22** : ondulation estimée à 0,37 A pour 0,13 A admis. Remplacé par un modèle
  300 mA, avec deux céramiques de 10 µF (C29, C30) en parallèle.
- Échauffements estimés au-dessus de l'ambiante : TMC2209 +20 °C (0,7 A) à +42 °C
  (1 A), convertisseur 5 V +29 °C (0,6 A), régulateur 3,3 V +35 °C en moyenne,
  jusqu'à +83 °C si le Wi-Fi émettait en continu (350 mA).
- Non vérifié : comportement réel, bruit du 5 V, dialogue avec la batterie.

## Corrections de la v1.3
- **Démarrage progressif** : jusqu'à la v1.2, Q1 pouvait être déjà ouvert à 5 V et ne
  limitait plus rien au passage à 15 V (jusqu'à 4 A simulés avec la montée la plus
  rapide de la norme, 30 V/ms). R25 va maintenant à la sortie PG du CH224A : Q1 ne
  s'ouvre qu'une fois la tension accordée. Pic simulé : 0,8 A de 12 à 20 V, pour un
  seuil de transistor de 1 à 3 V. Simulation simplifiée, à confirmer à l'oscilloscope.
- À mesurer au premier essai (VBUS, PG et VIN à l'oscilloscope) : le moment où PG
  s'active, absent de la fiche. S'il précède nettement la montée à 15 V, la pointe de
  la v1.2 (environ 4 A, très brève) revient ; augmenter alors C27.
- Conséquence : la prise ALIM n'alimente plus la carte avec un chargeur 5 V simple.
- **R22** passe de 10 à 2,2 kΩ : 1,5 mA dans le fin de course au lieu de 0,33 mA.
- À savoir : D1 commence à conduire dès 20 V. R1 (demande de 15 V) doit être bien soudée.

## Reste à faire
1. Vérifier l'aperçu JLCPCB (voir `fabrication/README.md`), commander.
2. Première mise sous tension selon `docs/wiring.md`.
3. Imprimer et monter la mécanique, calibrer.
