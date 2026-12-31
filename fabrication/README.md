# Commander la carte chez JLCPCB

| Fichier | À déposer où |
|---|---|
| `gerbers-lidar-v1.3.zip` | page « Instant Quote » |
| `BOM-JLCPCB.csv` | étape assemblage, « Add BOM File » |
| `CPL-JLCPCB.csv` | étape assemblage, « Add CPL File » |

## Réglages

- **4 couches**, 96 × 96 mm, épaisseur 1,6 mm, cuivre 1 oz dehors et 0,5 oz dedans, couleur au choix.
- Ordre des couches, si demandé : F.Cu, In1.Cu (masse), In2.Cu (3,3 V), B.Cu.
- Vias « Tented ». Le reste par défaut.
- **PCB Assembly** activé, type **Standard**, face **Top**.
- Les borniers et connecteurs traversants sont soudés à la main par JLCPCB,
  avec un supplément. Pour l'éviter, décocher J3, J4, J5, J6, J7 et J8 et les
  souder soi-même.
- Quantité minimale habituelle : 5 circuits, dont 2 assemblés.

J9 (extension) et JP1 (pont 12 V) ne figurent pas dans la commande : c'est voulu.

## À vérifier sur l'aperçu avant de payer

L'aperçu de JLCPCB montre chaque pièce posée. Contrôler :

1. **U5** (ESP32) : antenne vers le bord de la carte.
2. **U1, U2, U3, U4, U6, U7, Q1** : point de la broche 1 en face du repère imprimé.
3. **D1, D2, D3** : trait de cathode du côté du trait imprimé.
4. **D4, D5, D6** : cathode du côté de la broche 1 (trait imprimé).
5. **C22** : le « + » en face du « + » imprimé.
6. **R1** (56 kΩ, à côté de U1) : bien présente. Elle fixe la demande de 15 V ; absente ou
   mal soudée, la carte pourrait demander 20 V ou plus.
7. **J1, J2** : ouverture USB vers l'extérieur. **J3, J5, J7** : entrée des fils
   vers l'extérieur.

Une pièce mal tournée se corrige directement dans l'aperçu. Depuis la v1.2, la
polarité des LED et des diodes est comparée à la bibliothèque du fournisseur
(`outils/empreintes.py`) et celle de C22 a été relue à la main ; l'aperçu reste
le dernier contrôle : ne pas sauter ces points.

Le stock change : si une pièce manque, chercher une équivalente de même valeur
et de **même boîtier**.
