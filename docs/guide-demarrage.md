# Guide d'installation et de démarrage

Programmer l'ESP32, installer le logiciel du PC et faire le premier scan. Les
commandes sont écrites pour **Windows, dans PowerShell** ; les différences sous Linux
sont en [fin de page](#sous-linux).

Pour ne rien installer sur le PC et garder les scans sur une machine toujours allumée,
voir la [station de réception](guide-station.md) : elle remplace la partie 4 et les
commandes des parties 5 à 7.

Les parties 1 à 4 se font sans attendre la carte : il suffit de l'ESP32 et d'un câble
USB. Pour le matériel, suivre le [guide de montage](guide-montage.md).

| Élément | Rôle |
|---|---|
| Firmware, dans l'ESP32 | pilote le moteur et le LiDAR, affiche la page de commande |
| Logiciel « hôte », sur le PC | reçoit les mesures par Wi-Fi et enregistre le nuage de points |

## 1. Préparer le PC

1. Installer [Python](https://www.python.org/downloads/windows/), version **3.10 à
   3.14, 64 bits**, avec l'option « Add python.exe to PATH ».
2. Télécharger le
   [projet en ZIP](https://github.com/gloret29/lidar2/archive/refs/heads/main.zip) et
   l'extraire dans un dossier au chemin court, par exemple `C:\lidar2`. Ce dossier
   doit contenir directement `firmware` et `host`.
3. Ouvrir PowerShell et installer l'outil de programmation :

```powershell
py -m pip install platformio
```

4. Relever l'adresse IPv4 du PC avec `ipconfig`, du type `192.168.1.x`. La réserver
   dans la box, pour qu'elle ne change pas.

## 2. Programmer l'ESP32

1. Brancher l'ESP32 **seul** au PC, sur sa prise marquée **USB** (pas « UART » ou
   « COM »), avec un câble de données.
2. Lancer :

```powershell
cd C:\lidar2\firmware
py -m platformio run -e usb -t upload
```

La première fois, l'outil télécharge ce qu'il lui faut : compter plusieurs minutes. La
fin attendue est `SUCCESS`.

3. Appuyer sur **RST**, puis suivre le démarrage :

```powershell
py -m platformio device monitor
```

On quitte avec Ctrl+C. Sans matériel branché, les messages sur le moteur ou le capteur
absents sont normaux.

**Si le téléversement échoue** : maintenir **BOOT**, appuyer brièvement sur **RST**,
relâcher **BOOT**, puis relancer la commande. Si aucun port n'est trouvé, essayer un
autre câble : beaucoup ne servent qu'à charger.

## 3. Relier le scanner au Wi-Fi

L'ESP32 ne voit que les réseaux **2,4 GHz**.

1. Avec un téléphone, se connecter au réseau `LiDAR-Scanner-Setup`, sans mot de passe.
   Une page s'ouvre ; sinon, aller à `http://192.168.4.1`.
2. Choisir le réseau de la maison et remplir :

| Champ | Valeur |
|---|---|
| Mot de passe Wi-Fi | celui de la box |
| IP station hôte (UDP) | l'adresse du PC relevée plus haut |
| Mot de passe OTA | **en choisir un** : il protège la page de commande |

3. Valider. Cette page se ferme après 3 minutes ; l'ESP32 redémarre et la propose à
   nouveau.
4. Depuis le PC, ouvrir `http://lidar-scanner.local/`. Identifiant `admin`, mot de
   passe choisi ci-dessus.

Si l'adresse ne répond pas, utiliser l'adresse IP affichée par le moniteur ou par la
box.

**Pour changer seulement l'adresse du PC**, utiliser la section **Station de
réception** de la page du scanner.

Avec la [station de réception](guide-station.md), son bouton **Tester l'envoi** vérifie la
liaison avant même que le moteur et le LiDAR soient montés.

**Pour tout recommencer** (autre box, mot de passe oublié) : appuyer sur **RST**, le relâcher,
puis **aussitôt** maintenir **BOOT** environ 3 secondes. Ne pas tenir BOOT pendant
l'appui sur RST : l'ESP32 passerait en mode programmation.

## 4. Installer le logiciel du PC

```powershell
cd C:\lidar2\host
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -e .
```

`open3d` n'existe pas encore pour Python 3.15 : avec cette version, installer aussi la
3.14 (`winget install -e --id Python.Python.3.14`), ou mettre dans la première ligne le
numéro de celle qu'on a, de 3.10 à 3.14.

Prévoir environ 1,5 Go de disque. Essayer ensuite sans scanner, avec une pièce
simulée :

```powershell
.venv\Scripts\lidar-simulate --fast --no-udp --output scans\essai.pcd
```

Attendu : environ 400 000 points, et un fichier `scans\essai.pcd`. Pour le voir :

```powershell
.venv\Scripts\python -c "import open3d as o3d; o3d.visualization.draw_geometries([o3d.io.read_point_cloud('scans/essai.pcd')])"
```

Une fenêtre s'ouvre : on tourne avec la souris, on zoome avec la molette.

**Pare-feu :** au premier scan, Windows demande s'il faut autoriser Python. Accepter
pour les réseaux **privés**. Si la question n'apparaît pas et qu'aucun point n'arrive,
ouvrir PowerShell en administrateur :

```powershell
New-NetFirewallRule -DisplayName "Scanner lidar2" -Direction Inbound -Protocol UDP -LocalPort 9000 -Action Allow -Profile Private
```

## 5. Premier scan

Le scanner est monté, fermé et vissé sur un trépied stable, à au moins 1 m des murs.
Couvrir les miroirs et sortir de la pièce.

1. Brancher le 12 V et ouvrir la page du scanner.
2. Vérifier la section **Matériel** :

| Ligne | Avant le premier scan |
|---|---|
| Wi-Fi | OK |
| LiDAR | OK, environ 5 Hz |
| Inclinaison | OK |
| Entraînement | « rehome requis » ou « moteur coupé » au départ, puis OK |

3. Cliquer sur **Rehomer** : la tête va jusqu'au clic, puis recule. Garder la main
   près de la prise 12 V les premières fois.
4. Sur le PC, lancer la réception **avant** le scan :

```powershell
cd C:\lidar2\host
.venv\Scripts\lidar-receive --port 9000 --output scans\piece_pos1.pcd --auto-stop
```

   Pour voir le nuage se construire, utiliser `lidar-visualize` à la place, sans
   `--auto-stop`.

5. Cliquer sur **Lancer le scan** et ne plus toucher au trépied. Compter environ deux
   minutes : 10 s de mise à niveau, la prise de référence, puis 90 s de balayage.
6. La réception s'arrête seule et enregistre le fichier.

**Ce qu'il faut vérifier**
- Le nombre de points : environ 450 000, sans paquet perdu.
- Un objet placé à droite d'une porte est bien **à droite** dans le nuage. Sinon, le
  nuage est en miroir : voir la [calibration](calibration.md#2-bis-nuage-en-miroir).
- Le sol est horizontal et les murs sont plats.

Faire ensuite la [calibration](calibration.md) : sans elle, le nuage paraît correct
mais ses mesures sont fausses.

## 6. Plusieurs positions et maillage

Faire un scan par position (`piece_pos1`, `piece_pos2`…), puis les assembler. Sous
Windows, **écrire chaque nom** : `piece_*.pcd` n'y fonctionne pas.

```powershell
.venv\Scripts\lidar-register scans\piece_pos1.pcd scans\piece_pos2.pcd --output piece.pcd
.venv\Scripts\lidar-mesh piece.pcd --output piece.ply
```

Conseils de placement : [guide d'utilisation](operation.md).

## 7. Mettre à jour le firmware

Sans câble, depuis la page du scanner :

```powershell
cd C:\lidar2\firmware
py -m platformio run -e usb
```

Dans la section **Mise à jour OTA**, déposer le fichier
`C:\lidar2\firmware\.pio\build\usb\firmware.bin`, puis cliquer sur **Téléverser le
firmware**. Le « filesystem » n'est pas nécessaire. Détails : [ota.md](ota.md).

## 8. En cas de problème

| Symptôme | À essayer |
|---|---|
| `LiDAR-Scanner-Setup` n'apparaît pas | appuyer sur RST, attendre 30 s ; sinon recommencer la partie 3 |
| La page ne s'ouvre pas | utiliser l'adresse IP ; vérifier que le PC est sur le même réseau |
| 0 point reçu | adresse dans **Station de réception**, pare-feu, réseau Windows en « privé » |
| Des paquets perdus | le Wi-Fi a été coupé plus d'une minute : se rapprocher de la box |
| LiDAR « Ko » | câble, 5 V sur la borne, fil blanc sur TX |
| « TMC2209 absent » | 12 V branché ? module bien enfoncé ? |
| Le scan s'arrête avec « tension moteur insuffisante » dans le journal | bloc 12 V trop faible ou débranché |
| Inclinaison « Ko » | soudures du GY-521 |
| « fin de course jamais atteint » | la tête part du mauvais côté, ou glisse sur l'arbre |

Le journal se lit avec `py -m platformio device monitor`, USB branché. L'USB et le
12 V peuvent être branchés ensemble.

## Sous Linux

- Remplacer `py` par `python3` et `.venv\Scripts\` par `.venv/bin/`.
- Sous Debian ou Ubuntu : `sudo apt install python3-venv libusb-1.0-0 libgl1 libgomp1`.
- PlatformIO s'installe dans un environnement virtuel, pas avec le `pip` du système.
- Accès au port USB : ajouter son compte au groupe `dialout`, puis se reconnecter.
