# Commander la carte v2.0

Carte **nue** : pas d'assemblage, donc ni frais de mise en route ni frais de
« feeder ».

1. Sur le site de JLCPCB, déposer `gerbers-lidar-v2.0.zip`.
2. Garder les réglages par défaut : **2 couches**, 84 × 62 mm, épaisseur
   1,6 mm, cuivre 1 oz, finition HASL. La quantité minimale est de 5 cartes.
3. **Ne pas** cocher « PCB Assembly ». Si le site réclame une BOM ou un fichier
   CPL, c'est que cette option est active : il n'y en a pas besoin ici.
4. Contrôler l'aperçu : une encoche dans le coin bas droit, quatre trous de vis,
   six borniers en haut.

Les composants à souder sont dans [`composants.csv`](composants.csv), et la liste
d'achat complète dans [`docs/bom.md`](../docs/bom.md).

## Avant de commander

Mesurer l'écart entre les deux rangées de broches de la carte ESP32-S3, d'axe en
axe. La carte v2.0 accepte **25,4 mm** (rangée J11) ou **22,9 mm** (rangée J12).
Avec un autre écart, elle ne convient pas.

Plus facile à mesurer, d'un **extérieur** de broche à l'autre :

| Écart d'axe en axe | Mesure extérieure | Rangée à souder |
|---|---|---|
| 25,4 mm | environ 26 mm | J10 et **J11** |
| 22,9 mm | environ 23,5 mm | J10 et **J12** |

Module de ce projet : 26,4 mm à l'extérieur, donc **J11**. Vérifier aussi qu'il a
22 broches par côté, et que la rangée 3V3, 3V3, RST, 4, 5, 6 finit par 5V, GND.
