# Carte électronique et branchements

Toute l'électronique tient sur une carte de 96 × 96 mm à 4 couches, fabriquée et assemblée
par JLCPCB (sources dans [`../carte/`](../carte/), commande dans
[`../fabrication/`](../fabrication/)). Il ne reste à brancher que la batterie,
le moteur, le LiDAR et le fin de course.

## Branchements

Chaque élément a **deux connecteurs câblés en parallèle** : un bornier à vis et
un connecteur enfichable. N'en utiliser qu'un.

| Élément | Bornier | Enfichable | Ordre des contacts |
|---|---|---|---|
| Alimentation | — | J1, USB-C « ALIM » | power bank USB-C PD, 12 V ou 15 V |
| Programmation | — | J2, USB-C « PROG » | PC |
| Moteur NEMA 17 | J3 | J4, JST XH 4 points | A+, A−, B+, B− |
| LiDAR STL-19P | J5 | J6, ZH 1,5 mm 4 points | TX, PWM, GND, 5 V |
| Fin de course | J7 | J8, JST XH 3 points | S, G, 3V |

**Vérifier l'ordre des fils avant de brancher un connecteur enfichable** : les
câbles du commerce croisent souvent les contacts. Le repère fiable est le nom
imprimé sur la carte, pas la couleur.

### Couleurs relevées sur les pièces du projet

| LiDAR | Carte | | Moteur | Carte |
|---|---|---|---|---|
| Blanc | TX | | Noir | A+ |
| Noir | PWM | | Bleu | A− |
| Jaune | GND | | Vert | B+ |
| Vert | 5 V | | Rouge | B− |

Sur le LiDAR, le **jaune est la masse** et le **noir est le PWM**. Une bobine du
moteur = une paire (noir + bleu, vert + rouge) : au multimètre, quelques ohms
entre les deux fils d'une même paire, rien entre deux paires.

### Fin de course

Microrupteur à **contact normalement fermé** (bornes C et NC) entre **S** et
**G**. Un fil coupé est ainsi vu comme « actionné » : le moteur ne part pas à
l'aveugle. La borne 3V ne sert qu'à un éventuel capteur actif.

## Alimentation

```
USB-C ALIM ─ CH224A (demande 15 V) ─ fusible 2 A ─ protection 18 V ─ démarrage progressif
   ├─ TMC2209 ─ moteur
   └─ AP63205, 5 V
        ├─ LiDAR
        └─ diode ─┐
USB-C PROG ─ diode ─┴─ AP2112K, 3,3 V ─ ESP32, capteur d'inclinaison
```

- La carte demande **15 V**. Souder le pont **JP1** pour demander **12 V**, si
  la power bank ne propose pas 15 V.
- La LED **PD OK** s'allume quand la power bank a accordé la tension. Avant cet
  accord, la carte reste coupée : un simple chargeur 5 V sur ALIM ne l'alimente pas. En dessous
  de 10,5 V, le firmware refuse de lancer le moteur.
- Sur USB **PROG** seul, l'ESP32 et le capteur d'inclinaison fonctionnent, mais
  **ni le LiDAR ni le moteur**. Les deux prises peuvent être branchées ensemble,
  dans n'importe quel ordre : les réglages du TMC2209 sont renvoyés avant chaque
  prise de référence (firmware 0.5.2 et suivants).

## Broches de l'ESP32-S3

| Fonction | GPIO | | Fonction | GPIO |
|---|---|---|---|---|
| STEP / DIR / EN | 4 / 5 / 6 | | LiDAR RX / PWM | 18 / 17 |
| TMC UART TX / RX | 7 / 15 | | Fin de course | 2 |
| TMC DIAG | 16 | | Mesure de l'alimentation | 1 |
| I2C SDA / SCL | 8 / 9 | | LED d'état | 21 |
| IMU INT | 10 | | BOOT | 0 |

J9 (non monté) sort IO38, IO39 et le port série pour des extensions.
Les GPIO 33 à 37 sont pris par la PSRAM.

## Moteur

Le courant se règle **uniquement par le panneau web** (700 mA par défaut) : pas
de potentiomètre sur la carte. Résistances de mesure de 0,11 Ω.

**Ne jamais brancher ni débrancher le moteur sous tension** : cela détruit le
TMC2209.

## Première mise sous tension

1. **Rien de branché**, USB-C PROG sur le PC : LED 3V3 allumée. Flasher.
2. Avant de brancher ALIM, regarder que **R1** (56 kΩ, près de U1) est bien soudée :
   elle fixe la demande de 15 V, et sans elle la carte pourrait demander 20 V ou plus.
   Puis USB-C ALIM sur la power bank, toujours sans moteur ni LiDAR : LED « PD OK ».
   Mesurer **4,8 à 5,2 V** entre 5V et GND du bornier LiDAR.
3. Débrancher, relier le LiDAR et le fin de course, rebrancher. Sur le panneau
   web, le LiDAR doit passer à OK.
4. Débrancher, relier le moteur, rebrancher. Lancer **Rehomer**, une main prête
   à couper l'alimentation.

Rien ne doit chauffer au point de ne plus pouvoir y laisser le doigt ; le
TMC2209 est nettement tiède en balayage, c'est normal.
