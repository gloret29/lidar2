# Carte v2.1 : soudure, branchements, mise sous tension

![Carte](../mechanical/renders/carte.png)

Schéma : [`carte/schema.pdf`](../carte/schema.pdf).

## 1. Souder

Les résistances, condensateurs et diodes arrivent déjà soudés. Avant de
commencer, vérifier le sens de trois pièces : la **marque noire de C1** est à
gauche (le + est à droite), le **trait de D1** est à gauche, celui de **D2** est
en haut.

Puis, du plus bas au plus haut :

1. Barrettes femelles. Pour l'ESP32 : J10 toujours, puis **J11** (écart 25,4 mm)
   ou **J12** (écart 22,9 mm). Enfiler l'ESP32 dans les deux barrettes avant de
   souder une broche à chaque bout, pour les aligner, puis le retirer.
2. Module GY-521 : le souder **directement** par ses broches mâles, bien à plat.
   Un capteur d'inclinaison qui bouge dans un support fausse le nivellement.
   Broche VCC à gauche, module au-dessus de la carte, composants vers le haut.
3. Borniers, ouvertures vers le bord de la carte, puis la prise 12 V.
4. **Un seul** convertisseur 5 V : U3 (3 broches), ou le module externe sur J9.

> **Module 5 V externe :** régler sa sortie à **5,0 V au multimètre avant** de le
> relier à J9. Au-delà de 5,5 V, il détruit le LiDAR et l'ESP32.

## 2. Sens des modules

| Module | Repère |
|---|---|
| ESP32-S3 | prises USB vers « < USB » (bord gauche), broche 3V3 côté « 3V3 » |
| TMC2209 | broches **VM** et **EN** à gauche, **DIR** à droite, comme imprimé |
| GY-521 | **VCC** à gauche, **INT** à droite |

Un TMC2209 enfiché à l'envers est détruit à la mise sous tension.

## 3. Borniers

| Bornier | Fil |
|---|---|
| LIDAR **5V** | vert |
| LIDAR **GND** | jaune |
| LIDAR **PWM** | noir |
| LIDAR **TX** | blanc |
| BUTEE **S** et **G** | contact **NF** du microrupteur (bornes COM et NC) |
| MOTEUR **A+ A−** | noir, bleu |
| MOTEUR **B+ B−** | vert, rouge |
| **+12V GND** | facultatif, à la place de la prise ronde |

Contrôler au multimètre le jaune et le vert du LiDAR avant de brancher : ces
couleurs ne suivent pas l'usage. Ne jamais débrancher le moteur sous tension.

## 4. Brochage

| Signal | GPIO | Signal | GPIO |
|---|---|---|---|
| STEP | 4 | LiDAR TX → ESP32 | 18 |
| DIR | 5 | LiDAR PWM | 17 |
| EN | 6 | SDA | 8 |
| UART vers TMC2209 | 7 | SCL | 9 |
| UART depuis TMC2209 | 15 | Fin de course | 2 |
| Mesure du 12 V | 1 | Bouton BOOT | 0 |

GPIO 26 à 37 : réservés à la mémoire de l'ESP32, à ne pas utiliser.

## 5. Première mise sous tension

| Étape | Branché | Attendu |
|---|---|---|
| 1 | rien, hors tension | pas de court-circuit entre +12V et GND, ni entre 5V et GND |
| 2 | 12 V seul, **sans aucun module** | 11,2 à 12,5 V sur VM, 4,8 à 5,2 V sur la borne LIDAR 5V |
| 3 | ESP32 et TMC2209, sans moteur ni LiDAR | le portail Wi-Fi apparaît, TMC2209 reconnu |
| 4 | LiDAR | trames reçues, environ 5 tours/s |
| 5 | fin de course | l'état change quand on appuie dessus |
| 6 | moteur, tête **sans** câble LiDAR | **Rehomer** trouve la butée |

Couper le 12 V entre deux étapes. À l'étape 6, si la tête s'éloigne du
microrupteur, couper le 12 V et inverser les deux fils **A+** et **A−**.

L'USB et le 12 V peuvent être branchés ensemble. Par l'USB seul, l'ESP32
fonctionne, mais le LiDAR et le moteur ne sont pas alimentés.

## 6. Marges calculées

| Point | Valeur | Limite |
|---|---|---|
| Tension moteur (12 V moins D1) | environ 11,6 V | seuil d'arrêt du firmware : 10,5 V |
| Mesure du 12 V sur l'ESP32 | 1,5 V | environ 3 V |
| Contact du fin de course | 1,5 mA | |
| Sortie 5 V : ESP32 0,5 A en pointe, LiDAR 0,3 A | 0,8 A | 1 A |

Rien n'a encore été mesuré sur une carte réelle.
