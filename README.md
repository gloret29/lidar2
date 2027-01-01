# Scanner 3D LiDAR DIY — version économique

Une petite carte à deux couches, aux petites pièces posées en usine, reçoit des modules du
commerce. Le LiDAR est monté directement sur l'arbre du moteur : quatre pièces
imprimées suffisent.

Scanner d'intérieur sur trépied photo, à base d'un LiDAR 2D **STL-19P**
(FHL-LD19P, famille LD19) dont le plan de balayage vertical est mis en rotation
autour d'un axe vertical. L'ESP32-S3
acquiert les mesures et les diffuse en Wi-Fi ; la station hôte reconstruit le
nuage de points 3D.

[![Animation du montage et d'un scan](docs/animation/lidar2.gif)](docs/animation/lidar2.mp4)

*Illustration avec une pièce fictive, durées accélérées.
[Vidéo de 60 s](docs/animation/lidar2.mp4) · [version interactive](https://gloret29.github.io/lidar2/docs/animation/)*

![Vue d'assemblage](mechanical/renders/assemblage.png)

Un nuage de 225 000 à 900 000 points par
scan (selon durée), à ±5 cm, en 45 à 180 secondes.

## Par où commencer

1. **[Guide de montage](docs/guide-montage.md)** : contrôle de la carte, soudures,
   câbles, assemblage et essais, étape par étape.
2. **[Guide d'installation et de démarrage](docs/guide-demarrage.md)** : programmer
   l'ESP32, installer le logiciel du PC, premier scan.
3. **[Station de réception](docs/guide-station.md)**, à la place du logiciel du PC :
   une machine Debian qui reçoit les scans et les montre dans le navigateur.

## Documentation

### Comprendre

| Document | Contenu |
|---|---|
| [PROJECT.md](PROJECT.md) | Spécification et périmètre du projet |
| [docs/geometry.md](docs/geometry.md) | **Fondement mathématique** : pourquoi cette architecture, transformation exacte, budget d'erreur |
| [docs/architecture.md](docs/architecture.md) | Tâches du firmware, protocole UDP, pipeline hôte |

### Construire

| Document | Contenu |
|---|---|
| [docs/bom.md](docs/bom.md) | Ce qui est déjà en main, ce qu'il faut acheter |
| [docs/printing.md](docs/printing.md) | Réglages d'impression, calibration des ajustements |
| [mechanical/README.md](mechanical/README.md) | Pièces 3D et choix de conception |
| [docs/assembly.md](docs/assembly.md) | Montage mécanique détaillé |
| [fabrication/README.md](fabrication/README.md) | **Commander la carte chez JLCPCB** |
| [docs/wiring.md](docs/wiring.md) | **Soudure, branchements, première mise sous tension** |
| [docs/wifi.md](docs/wifi.md) | Configuration réseau par portail captif |
| [docs/web.md](docs/web.md) | Panneau web : commande, matériel, diagnostics, réglages |
| [docs/ota.md](docs/ota.md) | Mise à jour du firmware par le réseau |

### Utiliser

| Document | Contenu |
|---|---|
| [docs/calibration.md](docs/calibration.md) | Les cinq mesures à effectuer une fois |
| [docs/operation.md](docs/operation.md) | Préparation des lieux, conduite d'un scan, dépannage |
| [docs/open3d.md](docs/open3d.md) | Visualisation, `.pcd`, recalage et maillage avec Open3D |

## Pièces 3D et carte

| Boîtier | Tour moteur | Butée |
|---|---|---|
| ![Boîtier](mechanical/renders/boitier.png) | ![Tour moteur](mechanical/renders/tour.png) | ![Butée](mechanical/renders/butee.png) |

| Berceau du LiDAR | Coupon d'ajustements | Coupon LiDAR |
|---|---|---|
| ![Berceau](mechanical/renders/berceau.png) | ![Coupon d'ajustements](mechanical/renders/test_ajustements.png) | ![Coupon LiDAR](mechanical/renders/test_lidar_fit.png) |

| Vue éclatée | Carte porteuse v2.3 |
|---|---|
| ![Vue éclatée](mechanical/renders/eclate.png) | ![Carte](mechanical/renders/carte.png) |

Fichiers à imprimer : [`mechanical/stl/`](mechanical/stl). Réglages :
[docs/printing.md](docs/printing.md).

## Principe

Le STL-19P est un LiDAR **2D** (protocole LD19) : il balaie 360° dans un plan,
à **5 000 mesures/s**, avec détection du verre. Monté **sur la tranche**, ce
plan devient vertical ; en le faisant pivoter de 180° autour de l'axe vertical,
on couvre la sphère complète exactement une fois.

Conséquence contre-intuitive mais essentielle : **l'angle interne du LiDAR est
l'élévation, et l'angle moteur est l'azimut**.

$$
X = \rho \cos\psi \cos\theta, \quad
Y = \rho \sin\psi \cos\theta, \quad
Z = \rho \sin\theta
$$

Le détail, et le contre-exemple qui disqualifie la formulation inverse, sont
dans [docs/geometry.md](docs/geometry.md).

## Structure du dépôt

```
lidar2/
├── carte/               schéma et circuit KiCad 9
├── fabrication/         fichiers JLCPCB : gerbers, BOM, CPL
├── outils/              scripts qui génèrent la carte et la commande
├── firmware/            ESP32-S3 (PlatformIO / Arduino / FreeRTOS)
│   ├── boards/          DevKitC-1 N16R8 (16 Mo + PSRAM)
│   ├── data/            image LittleFS
│   ├── include/         config, protocole, pilotes
│   └── src/             amorce OTA, tâches, parseur LD19, axe de lacet
├── host/                Station hôte Python
│   ├── src/lidar_host/  protocole, transformation, visualisation, simulateur
│   ├── tests/           tests protocole / géométrie / simulateur (sans matériel)
│   └── calibration.json paramètres de calibration
├── mechanical/
│   ├── openscad/        sources paramétriques
│   ├── stl/             pièces prêtes à imprimer
│   ├── renders/         aperçus
│   └── tools/           génération et rendu
└── docs/                documentation détaillée
```

## Démarrage rapide

Dans l'ordre : [commander la carte](fabrication/README.md),
[imprimer](docs/printing.md), [monter](docs/guide-montage.md),
[démarrer](docs/guide-demarrage.md), puis [calibrer](docs/calibration.md).

### 1. Pièces mécaniques

```bash
cd mechanical/openscad
make                       # STL dans ../stl/
```

Imprimer **`test_ajustements` en premier** pour calibrer les ajustements, reporter les
valeurs dans `params.scad`, puis relancer `make`. Détails dans
[docs/printing.md](docs/printing.md).

### 2. Firmware

```bash
cd firmware
pio run -e seed -t upload     # amorce OTA, une fois en USB
pio device monitor
```

Au premier démarrage, se connecter au point d'accès `LiDAR-Scanner-Setup` pour
configurer le Wi-Fi, l'adresse de la station hôte et le mot de passe OTA.
Puis téléverser le firmware scanner : `pio run -e ota -t upload`.

Le scanner **reste au repos** après connexion. Ouvrir
`http://lidar-scanner.local/` pour lancer un balayage, vérifier l'état du
**matériel** connecté (LiDAR, entraînement, IMU), ajuster les réglages et
redémarrer si besoin. Voir [docs/web.md](docs/web.md).

Les mises à jour passent par le réseau, sans rebrancher l'USB — soit depuis
PlatformIO, soit en déposant le `.bin` sur la même page :

```bash
pio run -e ota -t upload      # firmware scanner
pio run -e ota -t uploadfs    # filesystem LittleFS
# si lidar-scanner.local ne résout pas :
pio run -e ota -t upload --upload-port 192.168.x.x
```

Voir [docs/ota.md](docs/ota.md).

### 3. Station hôte

```bash
cd host
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

Sans matériel, valider la chaîne avec le simulateur UDP (deux terminaux) :

```bash
# A — sous WSL : export DISPLAY=:0 si la fenêtre Open3D échoue
lidar-visualize --port 9000

# B
lidar-simulate --host 127.0.0.1 --port 9000 --fast
```

Sans fenêtre graphique : `lidar-receive --port 9000 --output scans/sim.pcd --auto-stop`.

Avec le scanner : lancer d'abord `lidar-visualize` / `lidar-receive`, puis le
balayage depuis `http://lidar-scanner.local/`.

Guide Open3D : [docs/open3d.md](docs/open3d.md).

### 4. Post-traitement

```bash
lidar-receive --port 9000 --output scans/salon_pos1.pcd --auto-stop
lidar-register scans/salon_*.pcd --output salon.pcd
lidar-mesh salon.pcd --output salon.ply
```

## Ce que fait — et ne fait pas — ce scanner

| Usage | Adapté |
|---|---|
| Plan d'étage, surfaces, volumes | Oui |
| Modèle d'ambiance pour de la 3D | Oui |
| Vérifier l'encombrement d'un meuble | Oui |
| BIM de détail, détection de collisions | Non |
| Relevé patrimonial, contrôle au millimètre | Non |

Précision réaliste : **±5 cm**, espacement des points de 3 à 7 cm à 5 m. Un
scanner terrestre professionnel atteint ±2 mm et des dizaines de millions de
points, pour 15 000 à 50 000 €.

## Matériel

Carte porteuse nue · modules ESP32-S3 DevKitC-1, TMC2209 et MPU6050 · LiDAR
STL-19P · NEMA 17 · microrupteur de fin de course · bloc secteur 12 V · quatre
pièces imprimées. Liste complète dans
[docs/bom.md](docs/bom.md).

> **Prototype.** La carte passe les contrôles électriques et de fabrication de
> KiCad, le firmware compile et les tests du logiciel hôte réussissent, mais
> rien n'a encore été essayé sur du matériel.

## Licence

MIT
