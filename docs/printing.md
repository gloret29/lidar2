# Impression 3D

PETG, buse de 0,4 mm, couches de 0,2 mm, plateau d'au moins 120 × 120 mm.
**Les STL sont déjà tournés dans leur sens d'impression** : ne pas les
retourner. Aucun support n'est prévu.

| Ordre | Pièce | Dimensions (mm) | Périmètres | Remplissage | Bordure | Volume plein |
|---|---|---|---|---|---|---|
| 1 | `test_ajustements` | 62 × 26 × 8 | 2 | 10 % | non | 12 cm³ |
| 1 | `test_lidar_fit` | 62 × 52,8 × 7,5 | 2 | 10 % | non | 16 cm³ |
| 1 | `test_collier` | 18,5 × 27,2 × 21 | 4 | 40 % | non | 6 cm³ |
| 1 | `test_insert` | 52 × 18 × 13 | 4 | 15 % | non | 11 cm³ |
| 2 | `butee` | 24 × 9,7 × 24,5 | 4 | 40 % | **5 mm** | 3 cm³ |
| 2 | `tour` | 90,8 × 89,9 × 62,5 | 3 | 20 % | non | 53 cm³ |
| 3 | `berceau` | 43 × 59 × 110,1 | 4 | 40 % | **10 mm** | 42 cm³ |
| 4 | `boitier` | 90,8 × 89,9 × 45,6 | 3 | 15 % | non | 69 cm³ |

Les quatre pièces définitives font 167 cm³ si elles étaient pleines, soit
environ 210 g de PETG. Le trancheur donne le poids et la durée réels.

**`berceau` : la bordure est indispensable.** Son centre de gravité tombe à
moins de 1 mm du bord de son appui : sans elle, la pièce bascule. Ajouter aussi un
support sous le pied de la platine (vers 42 mm de haut), qui la cale, et ralentir
au-dessus.

## À regarder dans le trancheur

- Dimensions identiques au tableau, à 100 %.
- `tour` : platine moteur en bas, contre le plateau. Le bas de la fenêtre du
  câble et celui des fentes sont de courts ponts.
- `berceau` : la fente du collier doit rester ouverte de bas en haut ;
  sous le volet, une arche de 8 mm de large s'imprime sans support ; un rebord
  de 2,5 mm en porte-à-faux vers 58 mm. S'ils tombent, activer les supports pour
  ce rebord seulement.
- `boitier` : pont au-dessus des ouvertures USB (24 mm) et 12 V.

## Régler les ajustements

Imprimer `test_ajustements` et essayer les pièces réelles. Les encoches, de 1 à
5, repèrent la colonne.

| Rangée | 1 | 2 | 3 | 4 | 5 | À reporter dans `params.scad` |
|---|---|---|---|---|---|---|
| Arbre du moteur | 5,1 | 5,2 | 5,3 | 5,4 | 5,5 | `fit_arbre` = valeur − 5 |
| Vis M3 dans le plastique | 2,6 | 2,7 | 2,8 | 2,9 | 3,0 | `vis_plast` = valeur |

- **Arbre** : il doit glisser à la main sans jeu sensible, le collier fait le reste.
- **Collier** : monter `test_collier` sur l'arbre, méplat contre la partie plate du
  trou, écrou et vis M3 × 16 serrés. Il ne doit plus tourner sur l'arbre. À vérifier
  avant d'imprimer le `berceau`.
- **Vis** : elle doit mordre franchement sans fendre la matière.

Le coupon a des trous verticaux. Les trous **horizontaux** (vis latérale de la
butée, trois vis du LiDAR sur le berceau) sortent souvent plus serrés : les
repasser au foret de 2,8 mm si besoin.

`test_insert` sert à l'insert de trépied du `boitier` : trous de 7,3, 7,5 et 7,7 mm,
repérés par 1, 2 et 3 encoches. Poser un insert à chaud dans le trou 2, laisser
refroidir, visser une vis de trépied et tirer. S'il bouge, essayer le trou 1 ; s'il
repousse beaucoup de plastique, le trou 3. Reporter dans `insert_qtr_d`.

`test_lidar_fit` vérifie l'empreinte du LiDAR : trois vis en face, câble dans la
fente, sans forcer.

Régénérer ensuite les STL : `cd mechanical/openscad && make`.

## Essais à blanc

Mesurer pièces froides, dans cet ordre, et noter le résultat.

| Assemblage | Attendu | Si ça échoue |
|---|---|---|
| Arbre dans `test_ajustements` | une colonne glisse sans jeu | `fit_arbre` |
| LiDAR dans `test_lidar_fit` | posé à plat, 3 vis en face | `lidar_w`, `lidar_h`, `lidar_hole_y` |
| Moteur dans `tour` | entre sans forcer, plaqué sur la platine | `tour_int` (21,6) |
| Butée sur `tour`, avec microrupteur | clic avant l'arrêt du volet | plier un peu le levier, sinon `sw_trou_arret` |
| Berceau sur l'arbre, serré | aucun glissement à la main | `fit_arbre` |
| `tour` dans `boitier` | la lèvre entre, joint fermé partout | jeu de 0,3 mm dans `tour.scad` |
| Carte dans `boitier` | 4 vis, prises en face des trous | mesurer la carte reçue |

N'imprimer `boitier` qu'**après avoir reçu la carte**, ESP32 enfiché. Mesurer :

- du centre de la dernière broche (5V, GND) au bord du circuit de l'ESP32, côté
  USB : **6,5 mm au plus**, sinon il touche la paroi ;
- du dessus de la carte au milieu de la prise USB : environ **14 mm** ;
- du dessus de la carte au haut du radiateur du TMC2209 : **35 mm au plus**.
