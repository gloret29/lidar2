# Commander la carte v2.1

JLCPCB fabrique la carte et pose les résistances, condensateurs et diodes. Les
borniers, la prise et les barrettes restent à souder à la main.

| Fichier | À quoi il sert |
|---|---|
| `gerbers-lidar-v2.1.zip` | la carte |
| `BOM-JLCPCB.csv` | les pièces à poser |
| `CPL-JLCPCB.csv` | leur position |
| [`composants.csv`](composants.csv) | les pièces à souder soi-même, **à ne pas envoyer** |

1. Déposer `gerbers-lidar-v2.1.zip`. Garder **2 couches**, 84 × 62 mm, 1,6 mm.
2. Activer **PCB Assembly** : type **Economic**, face **Top**, quantité **2**.
3. Déposer la BOM et le CPL. Les 18 pièces doivent toutes être trouvées.
4. Dans l'aperçu, vérifier : **C1**, le + vers la droite ; **D1**, trait à gauche ;
   **D2**, trait en haut. Les autres pièces n'ont pas de sens.

**Frais de « feeder » :** neuf références sur dix sont des pièces « Basic », sans
frais. Seul **C1** (220 µF) est « Extended ». Pour éviter aussi ces frais, le
décocher et souder soi-même un condensateur de 220 µF 25 V sur ses pastilles,
sans se tromper de sens. Ne pas faire fonctionner le moteur sans C1.

## Avant de commander

Mesurer l'écart entre les deux rangées de broches de la carte ESP32-S3, d'axe en
axe. La carte v2.1 accepte **25,4 mm** (rangée J11) ou **22,9 mm** (rangée J12).
Avec un autre écart, elle ne convient pas.

Plus facile à mesurer, d'un **extérieur** de broche à l'autre :

| Écart d'axe en axe | Mesure extérieure | Rangée à souder |
|---|---|---|
| 25,4 mm | environ 26 mm | J10 et **J11** |
| 22,9 mm | environ 23,5 mm | J10 et **J12** |

Module de ce projet : 26,4 mm à l'extérieur, donc **J11**. Vérifier aussi qu'il a
22 broches par côté, et que la rangée 3V3, 3V3, RST, 4, 5, 6 finit par 5V, GND.
