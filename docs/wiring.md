# Carte v2.3 : soudure, branchements, mise sous tension

Référence électrique. Pour monter le scanner pas à pas, suivre le
[guide de montage](guide-montage.md).

![Carte](../mechanical/renders/carte.png)

Schéma : [`carte/schema.pdf`](../carte/schema.pdf).

## 1. Souder

La carte arrive avec presque tout : petites pièces, convertisseur 5 V,
borniers, prise 12 V et barrettes. Vérifier d'abord :

- **C1** : marque noire à gauche (le + est à droite) ; trait de **D1** à gauche,
  celui de **D2** en haut ;
- borniers : ouvertures des fils vers le bord de la carte ;
- ESP32, TMC2209 : les enficher à vide, hors tension. Ils doivent entrer sans
  forcer. **J9 et J12 restent vides.**

Il reste à souder le module GY-521, **directement** par ses broches mâles et bien
à plat : un capteur d'inclinaison qui bouge dans un support fausse le nivellement.
Broche VCC à gauche, module au-dessus de la carte, composants vers le haut.

J9 ne sert qu'à dépanner, avec un module 5 V externe, si U3 est en panne **et
retiré**. Régler alors ce module à 5,0 V avant de le relier.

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
| MOTEUR **A+ A−** | noir (A+), bleu (A−) |
| MOTEUR **B+ B−** | vert (B+), rouge (B−) |
| **+12V GND** | facultatif, à la place de la prise ronde |

**Moteur :** ces couleurs viennent de la fiche du StepperOnline 17HE15-1504S ;
elles changent d'un modèle à l'autre. Avec un autre moteur, chercher, débranché, à
l'ohmmètre les deux fils qui donnent environ 2,3 Ω entre eux : c'est une bobine.
Les deux autres fils forment la seconde. Si les bobines sont mélangées, le moteur
vibre sans tourner.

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
| 6 | moteur, tête **sans** câble LiDAR | **Tester le sens**, puis **Refaire la référence** trouve la butée |

Couper le 12 V entre deux étapes. À l'étape 6, le test de sens corrige de lui-même un
moteur branché à l'envers. Le refaire si les fils du moteur sont changés de place.

L'USB et le 12 V peuvent être branchés ensemble. Par l'USB seul, l'ESP32
fonctionne, mais le LiDAR et le moteur ne sont pas alimentés.

## 6. Marges calculées

| Point | Valeur | Limite |
|---|---|---|
| Tension moteur (12 V moins D1) | environ 11,6 V | seuil d'arrêt du firmware : 10,5 V |
| Mesure du 12 V sur l'ESP32 | 1,5 V | environ 3 V |
| Contact du fin de course | 1,5 mA | |
| Sortie 5 V : ESP32 0,5 A en pointe, LiDAR 0,3 A | 0,8 A | 1 A |

## 7. Tensions à mesurer en fonctionnement

| Point | Quand | Attendu |
|---|---|---|
| 3V3 de l'ESP32 | Wi-Fi actif, 12 V seul | 3,0 V au moins |
| 5 V au bout du câble du LiDAR | moteur en marche | 4,5 V au moins |

L'entrée 12 V n'a pas de fusible : prendre un bloc secteur protégé contre les
courts-circuits.

Rien n'a encore été mesuré sur une carte réelle.
