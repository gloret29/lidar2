# Guide de montage

De la carte reçue au scanner fermé, dans l'ordre. Chaque étape se termine par un
contrôle : ne passer à la suivante que s'il est bon.

Le logiciel s'installe à l'étape 3, avec le [guide de démarrage](guide-demarrage.md).
On peut le préparer avant de recevoir la carte.

> **Prototype.** Ce montage n'a pas encore été essayé en entier sur du matériel.
> En cas de doute, couper le 12 V et s'arrêter.

[Voir le montage animé](https://gloret29.github.io/lidar2/docs/animation/) (le LiDAR
y est branché après la fermeture ; suivre plutôt l'ordre de ce guide).

## Préparer

**Outils :** fer à souder à température réglable et étain fin, multimètre, pince à
dénuder, petit tournevis plat, clés ou tournevis pour M2, M2,5 et M3, colliers de
serrage fins, gaine thermorétractable.

**Pièces :** voir la [liste complète](bom.md). Vis nécessaires :

| Vis | Quantité | Où |
|---|---|---|
| M3 × 8 | 4 + 3 | carte, moteur |
| M3 × 12 | 2 | butée |
| M3 × 16 et 1 écrou | 4 + 1 | fermeture, collier du berceau |
| M2,5 × 12 | 3 | LiDAR |
| M2 × 10 | 2 | microrupteur |

**Trois règles**
- Couper le 12 V **et débrancher l'USB** avant de toucher à un fil ou à un module.
- Ne jamais débrancher le moteur sous tension : cela détruit son pilote.
- Ne jamais enficher le TMC2209 à l'envers : il serait détruit à l'allumage.

## 1. Contrôler la carte nue

![Carte vue de dessus](../mechanical/renders/carte.png)

Sans aucun module, hors tension :

1. Vérifier le sens des pièces : marque noire de **C1** à gauche, trait de **D1** à
   gauche, trait de **D2** en haut.
2. Vérifier que les ouvertures des borniers sont tournées vers le bord de la carte.
3. Au multimètre, en mode continuité : **pas de bip** entre **+12V** et **GND**, ni
   entre **5V** et **GND**. Un bip bref qui s'arrête est normal, c'est un
   condensateur qui se charge.
4. Présenter l'ESP32 puis le TMC2209 dans leurs barrettes. Ils doivent entrer sans
   forcer. Les retirer.

Puis brancher **le 12 V seul** :

| Mesure, par rapport à GND | Attendu |
|---|---|
| broche **VM** du TMC2209 | 11,2 à 12,5 V |
| borne LIDAR **5V** | 4,8 à 5,2 V |

**Contrôle :** les deux tensions sont bonnes et rien ne chauffe. Débrancher.

## 2. Souder

### Le capteur d'inclinaison (GY-521)

C'est la seule soudure sur la carte.

1. Si le module est livré sans broches, souder d'abord sa barrette mâle de 8
   broches, côté court vers le module, broches longues vers le bas.
2. Le poser à l'emplacement **MPU6050**, composants vers le haut, **VCC à gauche** et
   **INT à droite**, comme imprimé.
3. Le caler bien **à plat**, parallèle à la carte.
4. Souder une broche, vérifier l'horizontalité, corriger si besoin, puis souder les
   sept autres. Régler le fer vers 350 °C et chauffer 2 à 3 s par broche.

Pas de support enfichable : un capteur qui bouge fausse la mise à niveau. Noter le
sens de la flèche **X** imprimée dessus, elle servira à la
[calibration](calibration.md#4-nivellement-par-limu).

### Les fils du microrupteur

1. Repérer au multimètre **COM** et **NC** : elles bipent au repos, et le bip cesse
   quand on appuie sur le levier. Ne pas se fier à la position des bornes.
2. Couper deux fils souples de **30 cm**.
3. Enfiler la gaine sur chaque fil, souder l'un sur COM, l'autre sur NC, puis faire
   glisser la gaine sur la borne et la chauffer. Souder vite : le boîtier est en
   plastique.

**Contrôle :** au bout des deux fils, bip au repos, silence levier appuyé.

### Les autres câbles

Rien à souder s'ils sont assez longs : on dénude et on visse.

- **Moteur :** garder environ 30 cm, couper le reste.
- **LiDAR :** garder le connecteur côté LiDAR. Si l'autre bout porte un connecteur,
  le couper. Il faut environ 20 cm hors de la tour et 20 cm dedans ; sinon, rallonger
  avec quatre fils soudés et gainés, **en gardant l'ordre des couleurs**.
- Dénuder 6 mm. Ne pas étamer le bout des fils souples : l'étain s'écrase et le
  serrage se relâche. Des embouts à sertir sont l'idéal.

## 3. Programmer l'ESP32

Le faire maintenant, l'ESP32 **seul sur la table**, relié au PC par USB : suivre les
parties 1 à 3 du [guide de démarrage](guide-demarrage.md).

**Contrôle :** la page du scanner s'ouvre dans le navigateur. Le LiDAR et
l'entraînement y sont marqués « Ko », c'est normal à ce stade.

## 4. Monter la carte

![Carte dans le boîtier](images/carte.jpg)

1. Poser l'insert laiton 1/4"-20 au fer, par le **dessous** du boîtier, bien
   d'équerre. Laisser refroidir.
2. Poser la carte sur ses quatre entretoises, composants vers le haut, et la fixer
   avec quatre **M3 × 8**. L'ESP32 doit être retiré : il cache une vis.
3. Coller le radiateur sur la puce du TMC2209, sans toucher les broches.
4. Enficher les modules :

| Module | Sens |
|---|---|
| ESP32-S3 | prises USB vers « < USB » (bord gauche), broche 3V3 côté « 3V3 » |
| TMC2209 | **VM** et **EN** à gauche, **DIR** à droite, comme imprimé |

**Contrôle :** les prises USB et 12 V sont en face de leurs ouvertures. Brancher le
12 V : la page du scanner montre **Inclinaison : OK**, et la ligne Entraînement
n'affiche plus « TMC2209 absent ». Couper.

## 5. Monter le moteur et la butée

![Moteur sous la tour](images/moteur.jpg)

1. Glisser le moteur dans la tour par le dessous, son connecteur du côté de la
   fenêtre du câble.
2. Le fixer par le dessus avec trois **M3 × 8**, pas plus longues, dans les trois
   coins libres. Le quatrième, côté butée, attend.
3. Visser le microrupteur sur la butée avec deux **M2 × 10**, levier vers la face
   d'arrêt et **bout libre du levier vers l'extérieur**. Serrer doucement.

![Butée en place](images/butee.jpg)

4. Poser la butée sur la tour. La fixer avec deux **M3 × 12** : une dans le coin du
   moteur, une sur le côté.
5. Diriger les deux fils vers l'extérieur, loin de l'axe, et les faire descendre par
   la fente d'aération.

![Fils du microrupteur](images/fin-de-course.jpg)

**Contrôle :** appuyer sur le levier. Le clic doit arriver **avant** que le levier
atteigne le niveau de la face d'arrêt. Sinon, plier très légèrement le levier vers
l'extérieur.

## 6. Monter le berceau

![Berceau sur l'arbre](images/berceau.jpg)

1. Loger l'écrou M3 dans le collier.
2. Enfiler le berceau sur l'arbre, **méplat de l'arbre face à la partie plate du
   trou**, en laissant **1 mm** au-dessus de la tour.
3. Serrer la vis **M3 × 16**.
4. Tourner lentement la tête à la main, sur un demi-tour depuis la butée.

**Contrôle :** le berceau ne glisse pas sur l'arbre, le volet passe au-dessus des vis
sans les toucher, et on entend le clic juste avant l'arrêt.

## 7. Brancher le microrupteur et le moteur

Poser la tour à côté du boîtier ouvert, calée pour ne pas basculer.

![Plan de câblage](images/cablage.svg)

1. Microrupteur : un fil sur **S**, l'autre sur **G**. Le sens est indifférent.
2. Moteur : bleu sur **A−**, noir sur **A+**, vert sur **B+**, rouge sur **B−**. Ces
   couleurs valent pour le StepperOnline 17HE15-1504S seulement.
3. Tirer doucement sur chaque fil : aucun ne doit sortir, aucun brin ne doit dépasser.

Avant d'allumer, contrôler le moteur à l'ohmmètre **côté fils, débranchés** : environ
2,3 Ω entre noir et bleu, environ 2,3 Ω entre vert et rouge, rien entre les deux
paires.

### Essai du moteur, sans le LiDAR

Selon le branchement des bobines, le moteur peut tourner à l'envers. Le firmware 0.9.0
ou plus récent refuse tout mouvement ample tant que ce sens n'a pas été vérifié.

1. Placer la tête à la main à environ 30° de la butée, du côté du balayage.
2. Brancher le 12 V et ouvrir la page du scanner. Garder la main près de la prise.
3. Cliquer sur **Tester le sens** en regardant la tête **de dessus** : elle tourne de 10°.
4. Indiquer le sens vu. S'il est mauvais, le scanner le corrige et le garde en mémoire :
   ne pas toucher aux fils.
5. Dans **Maintenance et mise à jour**, cliquer sur **Refaire la référence**.

| Ce qu'on voit | Que faire |
|---|---|
| La tête va jusqu'au clic, puis recule un peu | C'est bon |
| Elle s'éloigne du microrupteur | **Arrêt d'urgence**, puis **Vérifier le sens du moteur** dans Maintenance |
| Elle vibre sans tourner | Couper, revérifier les paires du moteur |
| « fin de course toujours ouvert » dans le journal | Couper, revérifier COM et NC |

**Contrôle :** la ligne Moteur affiche « référence prise ». Recommencer la référence trois fois, puis
couper le 12 V.

## 8. Monter et brancher le LiDAR

![LiDAR sur le berceau](images/lidar.jpg)

1. Poser le LiDAR dans son rebord, **connecteur vers le bas**. Le fixer par l'arrière
   avec trois **M2,5 × 12**, sans forcer : si une vis bute avant de plaquer le LiDAR,
   elle est trop longue.
2. Brancher son câble et l'attacher au dos du berceau avec un collier, dans les deux
   fentes.
3. Faire entrer l'autre bout par la fenêtre de la tour. Laisser une boucle **vers
   l'extérieur**, puis attacher le câble aux deux fentes à côté de la fenêtre.

![Boucle du câble](images/cable-lidar.jpg)

4. Tourner la tête à la main sur tout le demi-tour : le câble ne doit ni se tendre, ni
   passer sous le volet.
5. Brancher les quatre fils :

| Borne | 5V | GND | PWM | TX |
|---|---|---|---|---|
| Fil | **vert** | **jaune** | noir | blanc |

> **Attention, ces couleurs trompent** : le 5 V est vert, la masse est jaune. Une
> inversion peut détruire le LiDAR. Vérifier l'ordre sur la fiche du capteur et suivre
> chaque fil depuis le connecteur, au multimètre.

![Fils dans les borniers](images/borniers.jpg)

**Contrôle :** brancher le 12 V. Le LiDAR tourne, et au bout d'une dizaine de secondes
sa ligne affiche **OK**, avec environ 5 Hz. Mesurer la borne 5V : au moins 4,8 V.

## 9. Fermer

![Fermeture](images/fermeture.jpg)

1. Couper le 12 V. Ranger les fils le long des parois, loin du radiateur du TMC2209.
2. Poser la tour sur le boîtier sans pincer de fil : la lèvre doit entrer partout.
3. Serrer quatre **M3 × 16** par le dessus.
4. Refaire un demi-tour à la main, puis **Refaire la référence**.

**Contrôle :** sur la page, les quatre lignes de la section Matériel sont **OK**.

La suite : [premier scan](guide-demarrage.md#5-premier-scan), puis
[calibration](calibration.md).
