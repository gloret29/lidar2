# Guide de montage

Durée : environ 3 h, hors impression. Suivre l'ordre indiqué — plusieurs
opérations deviennent impossibles une fois l'étape suivante réalisée.

Prérequis : [`printing.md`](printing.md) terminé, ajustements calibrés,
nomenclature [`bom.md`](bom.md) complète.

Illustrations dans [`assembly/`](assembly/) — régénérables via
[`generate_assembly_images.py`](generate_assembly_images.py).

> Les pièces **imprimées** sont en couleur (bleu, vert, jaune, orange, violet) ; les
> volumes **gris, rouge ou ambre** représentent les composants achetés (moteur,
> roulements, tige, accouplement, LiDAR, câble).

Pour l’ordre global du projet (logiciel, câblage, premier scan), voir
[`build.md`](build.md).

---

## Étape 1 — Préparation de la tige

![Étape 1 — tige Ø8 recoupée à 115 mm](assembly/step-01.png)

1. Recouper la tige Ø8 à **115 mm exactement**.
2. Ébavurer et chanfreiner légèrement les deux extrémités à la lime.
3. Vérifier la rectitude en la roulant sur une surface plane.
4. Dégraisser à l'alcool.

> **115 mm, pas plus.** Une tige trop longue pénètre dans le corps du STL-19P et
> l'empêche de se plaquer sur le berceau.

## Étape 2 — Insert de trépied

![Étape 2 — bossage insert 1/4"-20](assembly/step-02.png)

Voir [`printing.md`](printing.md) § « Pose de l'insert ». À faire maintenant :
le bossage est encore accessible de partout.

Contrôle : visser une vis 1/4"-20 à la main, elle doit entrer d'équerre et sans
point dur.

## Étape 3 — Moteur sur son support

![Étape 3 — moteur et support sur le plateau](assembly/step-03.png)

1. Poser à chaud les inserts M3 : 3 dans les pieds de `motor_mount`, 4 dans les
   entretoises du plateau, 4 dans le dessous du plateau.
2. Visser le support sur la **face avant** du moteur, 4 vis M3×8 à tête fraisée.
3. Poser l'ensemble sur le plateau, connecteur du moteur côté 0° (repère gravé),
   et visser les 3 pieds par le dessous (M3×8, têtes noyées).

Contrôle : l'arbre tourne librement et aucune tête de vis ne dépasse dessous.

## Étape 4 — Roulements dans la colonne

![Étape 4 — deux 608ZZ dans la colonne](assembly/step-04.png)

1. Retourner la colonne et pousser le premier 608ZZ **par le dessous**, dans la
   gorge, jusqu'à son épaulement.
2. Remettre la colonne à l'endroit et insérer le second **par le dessus**,
   jusqu'à son épaulement.
3. Toujours appuyer sur la bague extérieure, avec un tube de Ø ≈ 21 mm.

Contrôle : la tige Ø8 passe dans les deux roulements sans point dur. Sinon,
ressortir les roulements et recommencer.

## Étape 5 — Accouplement

![Étape 5 — accouplement sur l'arbre moteur](assembly/step-05.png)

1. Glisser l'accouplement sur l'arbre du moteur, engagé sur **12 mm**.
2. Ne pas encore serrer les vis.
3. Positionner le haut de l'accouplement à z 77.

## Étape 6 — Colonne sur le plateau

![Étape 6 — colonne fixée sur le plateau](assembly/step-06.png)

1. Faire descendre la colonne sur le moteur, en la présentant bien droite.
2. Faire passer le câble moteur par l'encoche de bride et la lumière du
   plateau.
3. Aligner les 4 trous de fixation.
4. Visser les M3×20 par le haut, écrous dans les empreintes sous le plateau.
5. Serrer en croix, progressivement.

Contrôle : la bride doit reposer à plat, sans jeu de basculement.

## Étape 7 — Tige et accouplement

![Étape 7 — tige traversant les roulements](assembly/step-07.png)

1. Introduire la tige par le haut, à travers les deux roulements.
2. La descendre jusqu'à l'engager de 12 mm dans l'accouplement (elle affleure
   alors z 65 en bas, z 180 en haut).
3. Par les **trois fenêtres hexagonales** de la colonne, serrer les vis de
   l'accouplement côté moteur puis côté tige.
4. Vérifier au pied à coulisse que la tige dépasse bien de 47 mm au-dessus du
   sommet de la colonne.

Contrôle : faire tourner la tige à la main. Elle doit tourner régulièrement,
sans point dur ni jeu radial perceptible. Le moteur non alimenté oppose une
résistance de détente : c'est normal.

> C'est la dernière occasion d'accéder à l'accouplement.

## Étape 8 — STL-19P sur le berceau

![Étape 8 — STL-19P dans le berceau](assembly/step-08.png)

1. **Relever au pied à coulisse la hauteur du plan optique** du STL-19P par
   rapport à sa face de fixation. Valeur supposée : 22 mm. Voir
   [`calibration.md`](calibration.md) § 1.
2. Si l'écart dépasse 2 mm, corriger `lidar_optical_offset` dans `params.scad`
   et réimprimer le berceau. Sinon, rattraper par les lumières oblongues.
3. Poser le STL-19P dans le rebord de centrage, **câble / nappe vers le bas**
   (fente **16 mm** ouverte en bas, à travers la platine).
4. Visser les **3 M2,5** dans les oreilles (latérales + haute, loin du câble).
5. Centrer le plan optique sur la hauteur cible, puis serrer.
6. Passer le câble par la fente de la platine.

## Étape 9 — Fin de course, entretoise et berceau

![Étape 9 — tête tournante sur la tige](assembly/step-09.png)

1. Visser le microrupteur (2 vis M2×10) sur la console de la colonne, poussoir
   vers la zone de rotation. Souder deux fils sur **C** et **NC**.
2. Enfiler l'entretoise de 11 mm : elle doit porter sur la bague **intérieure**
   du roulement haut.
3. Enfiler le berceau jusqu'à l'entretoise, puis serrer la vis M3×25.

Contrôle : à la main, le volet du berceau actionne le microrupteur (clic) **avant**
de toucher la butée, et la tête tourne ensuite librement sur plus de 180°.

## Étape 10 — Carte et boîtier

![Étape 10 — boîtier sous le plateau](assembly/step-10.png)

1. Descendre les câbles du moteur, du LiDAR et du fin de course par les deux
   lumières du plateau.
2. Visser la carte sous le plateau, **composants vers le bas**, prises USB-C à
   l'opposé du repère d'azimut (4 vis M3×6).
3. Brancher selon [`wiring.md`](wiring.md), **hors tension**.
4. Fermer le boîtier (4 vis M3×16) après la première mise sous tension.

## Étape 11 — Câble du LiDAR

![Étape 11 — câble LiDAR en hélice lâche](assembly/step-11.png)

1. Descendre le câble le long de la colonne, en hélice lâche.
2. Laisser **120 mm de mou**.
3. Fixer par rilsan sur le berceau et en bas de la colonne, jamais en tension.
4. Faire tourner la tête à la main sur ±90° : le câble doit suivre librement,
   sans jamais tirer ni frotter sur une arête.

## Étape 12 — Premières mises sous tension

![Étape 12 — séquence de mise sous tension](assembly/step-12.svg)

Dans cet ordre, sans jamais brûler d'étape.

**12a — Sans le moteur.** Alimenter, vérifier au moniteur série que le STL-19P
émet des trames valides et que le portail Wi-Fi apparaît. Configurer le réseau.

**12b — Moteur à faible courant.** Régler 300 mA, faire tourner de 10° dans les
deux sens. Écouter : le balayage doit être quasi silencieux en StealthChop.

**12c — Prise de référence.** Lancer **Rehomer** : la tête part lentement vers le
microrupteur, s'arrête au clic et recule de 2°. Si elle force, couper
l'alimentation et vérifier le câblage du fin de course.

**12d — Scan complet.** Passer à 700 mA et lancer un balayage de 180°.

## Contrôle final

- [ ] La tête tourne librement sur 180°, sans point dur
- [ ] Aucun câble en tension ni frottant
- [ ] Le plan de balayage du STL-19P contient bien l'axe de rotation
- [ ] Le homing est répétable à mieux que 0,5° sur dix essais
- [ ] Le trépied est stable, le scanner ne bascule pas en rotation
- [ ] Aucun échauffement anormal après 5 min de fonctionnement

Passer ensuite à [`calibration.md`](calibration.md).
