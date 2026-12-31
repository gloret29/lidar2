# Impression 3D

PETG, buse de 0,4 mm, couches de 0,2 mm. **Aucune pièce ne demande de support.**

| Ordre | Pièce | Sens sur le plateau | Périmètres | Remplissage | Matière si pleine |
|---|---|---|---|---|---|
| 1 | `test_ajustements` | tel quel | 2 | 10 % | 12 cm³ |
| 2 | `test_lidar_fit` | tel quel | 2 | 10 % | 16 cm³ |
| 3 | `berceau` | debout, moyeu en bas | 4 | 40 % | 41 cm³ |
| 4 | `tour` | **retournée**, platine moteur en bas | 3 | 20 % | 53 cm³ |
| 5 | `butee` | sur la face d'arrêt (tourner de 90° autour de X) | 4 | 40 % | 3 cm³ |
| 6 | `boitier` | fond en bas | 3 | 15 % | 69 cm³ |

Les quatre pièces définitives font 166 cm³ si elles étaient pleines, soit
environ 210 g de PETG. Le poids réel est plus faible : le trancheur l'indique.

Pour `berceau`, ajouter une **bordure** (brim) de 5 mm : la pièce est haute de
110 mm pour un appui de 5 cm².

## Régler les ajustements

Imprimer `test_ajustements` et essayer les pièces réelles. Les encoches, de 1 à
5, repèrent la colonne.

| Rangée | 1 | 2 | 3 | 4 | 5 | À reporter dans `params.scad` |
|---|---|---|---|---|---|---|
| Arbre du moteur | 5,1 | 5,2 | 5,3 | 5,4 | 5,5 | `fit_arbre` = valeur − 5 |
| Vis M3 dans le plastique | 2,6 | 2,7 | 2,8 | 2,9 | 3,0 | `vis_plast` = valeur |

- **Arbre** : il doit glisser à la main sans jeu sensible, le collier fait le reste.
- **Vis** : elle doit mordre franchement sans fendre la matière.

`test_lidar_fit` vérifie l'empreinte du LiDAR : trois vis en face, câble dans la
fente, sans forcer.

Régénérer ensuite les STL : `cd mechanical/openscad && make`.
