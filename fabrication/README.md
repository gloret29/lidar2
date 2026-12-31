# Commander la carte v2.3

JLCPCB fabrique la carte et pose tout. Seul le module GY-521 reste à souder ; l'ESP32
et le TMC2209 s'enfichent.

| Fichier | À quoi il sert |
|---|---|
| `gerbers-lidar-v2.3.zip` | la carte |
| `BOM-JLCPCB.csv` | les pièces à poser |
| `CPL-JLCPCB.csv` | leur position |
| [`composants.csv`](composants.csv) | ce qui reste à ajouter soi-même, **à ne pas envoyer** |

1. Déposer `gerbers-lidar-v2.3.zip`. Garder **2 couches**, 84 × 62 mm, 1,6 mm.
2. Activer **PCB Assembly** : type **Economic**, face **Top**, quantité **2**.
3. Déposer la BOM et le CPL. Les 15 références (30 pièces) doivent être trouvées.
4. Dans l'aperçu, vérifier :
   - **C1**, le + vers la droite ; **D1**, trait à gauche ; **D2**, trait en haut ;
   - **J2 à J7**, ouvertures des fils vers le bord **haut** de la carte ;
   - **J1**, ouverture vers le bord **droit** ;
   - **U3**, boîtier entre le TMC2209 et la prise, dans son cadre blanc ;
   - **J10, J11, U1A, U1B**, chaque broche dans son trou. J9 et J12 restent vides.

**Pour payer moins :** neuf références sont « Basic », sans frais de feeder. C1, U3 et
les quatre connecteurs (J1, J2 à J7, J10 et J11, U1A et U1B) sont « Extended ».
Décocher une ligne trop chère ne change rien à la carte : la pièce se soude alors
à la main. Ne pas faire fonctionner le moteur sans C1.

## Avant de commander

Mesurer l'écart entre les deux rangées de broches de la carte ESP32-S3, d'axe en
axe. La carte v2.3 accepte **25,4 mm** (rangée J11) ou **22,9 mm** (rangée J12).
Avec un autre écart, elle ne convient pas. La BOM pose **J11** ; pour un module de
22,9 mm, il faut décocher J11 et souder J12 à la main.

Plus facile à mesurer, d'un **extérieur** de broche à l'autre :

| Écart d'axe en axe | Mesure extérieure | Rangée à souder |
|---|---|---|
| 25,4 mm | environ 26 mm | J10 et **J11** |
| 22,9 mm | environ 23,5 mm | J10 et **J12** |

Module de ce projet : 26,4 mm à l'extérieur, donc **J11**. Vérifier aussi qu'il a
22 broches par côté, et que la rangée 3V3, 3V3, RST, 4, 5, 6 finit par 5V, GND.
