# Panneau web embarqué

Le scanner expose une page unique sur le port 80, sans mot de passe. Un
scan se lance aussi depuis la page de la [station](guide-station.md).

```
http://lidar-scanner.local/
```

Ou l'adresse IP affichée au démarrage série.

## Ce que fait la page

En haut, ce qui sert sur place ; le reste est replié.

| Section | Rôle |
|---|---|
| **Scan** | Lancer, arrêter, arrêt d'urgence ; qualité ; avancement, temps restant ; cause du dernier défaut |
| **État du matériel** | Alimentation, LiDAR, moteur, niveau, Wi-Fi |
| **Station de réception** | Adresse de la machine qui reçoit les points, et test d'envoi |
| **Réglages du scan** | Les 5 paramètres de mise au point, gardés en mémoire |
| **Mesures détaillées** | Gravité (pour `g_zero`), trames, file, paquets, mémoire |
| **Maintenance et mise à jour** | Prise de référence, redémarrage, `firmware.bin` ou `littlefs.bin` |

Le balayage **ne démarre plus tout seul** au boot. Après connexion Wi‑Fi, le
scanner reste au repos jusqu'à un clic sur « Lancer le scan » — ou jusqu'à
l'équivalent API. C'est volontaire : sur le terrain on repositionne, on
relance, on ne coupe pas l'alimentation entre deux prises de vue.

### Qualité

| Bouton | Vitesse | Durée pour 180° | Points |
|---|---|---|---|
| Rapide | 4 °/s | 45 s | 225 000 |
| Normal | 2 °/s | 1 min 30 | 450 000 |
| Fin | 1 °/s | 3 min | 900 000 |

Le choix est enregistré : il remplace la vitesse de la section Réglages.

### Vérifier le sens du moteur

Tant que le sens n'est pas vérifié, `start` et `rehome` sont refusés (HTTP 409). L'essai
tourne la tête de 10° vers la butée, moteur à courant réduit, puis la page demande le sens
vu **de dessus** : « Comme une montre » est le bon. La réponse est gardée en mémoire, y
compris après une mise à jour ou un retour aux réglages d'usine. À refaire, depuis
Maintenance, si les fils du moteur sont changés de place.

### Tester l'envoi

**Station de réception > Tester la position 1** ou **2** envoie pendant 20 s 90 000
mesures fictives d'une pièce en L de 6 × 5 m, meublée, vue de l'un ou l'autre endroit. Le moteur, le LiDAR et le bloc 12 V ne servent pas.
Les points suivent le même chemin et le même débit qu'un vrai scan, renvoi des paquets
perdus compris.

La page affiche ensuite le nombre de points que la station dit avoir reçus. La station
enregistre le résultat hors catégorie, sous le nom `essai_envoi_position1_…` ou
`position2_…`. Les deux essais peuvent ensuite être [assemblés](guide-station.md) : ils
sont pris à 3,3 m l'un de l'autre, le scanner tourné de 35°.

Il faut une [station](guide-station.md) à jour. Sinon la page indique que la station n'a
pas répondu, même si les points arrivent.

### Contrôle du LiDAR et moteur

Le scan est refusé, avec la raison affichée, si le LiDAR est muet, s'écarte de plus de
30 % de sa fréquence de consigne ou envoie plus de 10 % de trames abîmées.

Après un scan complet, la tête revient au départ (18 s environ) puis le moteur est
coupé. Après « Arrêter », il est coupé sur place. Il l'est aussi après 30 s au repos.

## API

Les requêtes POST exigent l'en-tête `X-Lidar: 1`, sinon elles sont refusées (HTTP 403).

| Route | Méthode | Corps / query | Effet |
|---|---|---|---|
| `/api/status` | GET | — | Instantané JSON (télémétrie + version) |
| `/api/command?cmd=` | POST | `start` \| `stop` \| `rehome` \| `estop` \| `test` \| `test2` \| `dirtest` | File de commandes FreeRTOS |
| `/api/direction?seen=` | POST | `cw` \| `ccw` \| `none` | Sens vu de dessus après `dirtest` ; `ccw` inverse le moteur, `cw` le confirme |
| `/api/reboot` | POST | — | Redémarrage (refusé pendant balayage ou OTA) |
| `/api/settings` | GET | — | Réglages courants |
| `/api/settings` | POST | formulaire urlencoded | Enregistre + applique |
| `/api/settings?defaults=1` | POST | — | Restaure les valeurs d'usine |
| `/api/host` | GET | — | Adresse et port de la station de réception |
| `/api/host` | POST | `udp_host=192.168.1.100` | Change l'adresse, sans redémarrage (refusé pendant un balayage) |
| `/update` | POST | multipart `.bin` | OTA firmware |
| `/updatefs` | POST | multipart `.bin` | OTA LittleFS |
| `/info` | GET | — | Alias de `/api/status` (compat OTA) |

Exemple :

```bash
curl -H 'X-Lidar: 1' -X POST 'http://lidar-scanner.local/api/command?cmd=start'
curl http://lidar-scanner.local/api/status
```

### Champs JSON utiles (`/api/status`)

| Champ | Signification |
|---|---|
| `state` | `idle`, `homing`, `scanning`, `returning`, … |
| `scan_busy` | `true` de la mise à niveau au retour de la tête |
| `progress_pct`, `remaining_s` | Avancement du balayage (-1 hors balayage), secondes restantes |
| `error` | Cause du dernier défaut, vide sinon |
| `packets_resent`, `points_lost` | Paquets renvoyés, points perdus dans le scanner |
| `hw_wifi_ok`, `rssi`, `ip` | Connexion Wi‑Fi |
| `hw_lidar_ok`, `hw_lidar_warn`, `hw_lidar_crc_pct` | Trames UART + qualité CRC |
| `hw_tmc_ok`, `hw_tmc_version` | Driver TMC2209 sur UART (GPIO 7/15) |
| `hw_motor_enabled` | `EN` actif (false après estop ou OTA) |
| `hw_motor_ok`, `hw_motor_warn` | Homing sur fin de course réussi |
| `imu_ok`, `imu_gx/gy/gz`, `imu_has_ref`, `imu_ref_gx/gy/gz` | MPU6050 live + réf. nivellement |
| `imu_tilt_deg`, `imu_shock` | Dérive vs réf. scan, trépied bougé (> 0,3°) |
| `lidar_hz`, `lidar_hz_meas`, `crc_pct` | Consigne / mesure LiDAR, CRC global |
| `sg_live`, `queue_depth` | charge moteur, file UDP |

## Réglages exposés

| Champ | Bornes | Effet |
|---|---|---|
| `lidar_hz` | 5…13 | Consigne PWM du LiDAR (STL-19P / LD19) |
| `speed` | 0,5…10 °/s | Vitesse d'azimut pendant le balayage |
| `end_deg` | 10…180 ° | Amplitude (180 ° couvre la sphère une fois) |
| `i_scan` | 200…1200 mA | Courant RMS en balayage |
| `i_home` | 100…800 mA | Courant RMS en homing |

Les bornes sont appliquées **dans le firmware**, pas seulement dans le
formulaire. Modifier les réglages pendant un balayage est refusé (HTTP 409).

Ce qui **n'y figure pas**, volontairement :

- identifiants Wi‑Fi → portail WiFiManager ;
- calibration géométrique (bras de levier, décalages, gravité) →
  `host/calibration.json`, pour pouvoir rejouer un scan sans rescanner.

## Diagnostic utile sur place

### Matériel (section dédiée)

| Composant | OK | Alerte / Init | Ko |
|---|---|---|---|
| **Wi‑Fi** | Connecté, RSSI affiché | — | Déconnecté |
| **LiDAR** | CRC ≥ 95 %, Hz proche de la consigne | Trames reçues mais CRC ou Hz douteux ; ou démarrage (< 8 s) | Aucune trame UART |
| **Entraînement** | TMC2209 UART OK **et** homing sur fin de course réussi | TMC OK, rehome requis | TMC absent (GPIO 7/15) ou driver coupé |
| **MPU6050** | `WHO_AM_I` OK | — | Absent sur I2C (GPIO 8/9) |

### MPU6050 (section dédiée)

| Valeur | Usage |
|---|---|
| **g (live)** | Relever pour `g_zero` dans `calibration.json` (base de niveau) |
| **\|g\|** | Doit rester ≈ 1 g au repos |
| **Tangage / roulis** | Aperçu de l'inclinaison de la base |
| **Réf. scan** | Vecteur mémorisé au nivellement (10 s) en début de balayage |
| **Dérive** | Écart angulaire live vs réf. scan |
| **Choc** | `true` si le trépied a bougé de plus de 0,3° pendant/après scan |

### Télémétrie balayage

| Indicateur | Lecture |
|---|---|
| CRC % | < ~95 % → câblage UART, débit, ou alimentation LiDAR |
| Fréquence mesurée | Doit coller à la consigne ±0,3 Hz |
| File | Monte sans redescendre → scanner surchargé |
| Paquets renvoyés | Nombreux → Wi‑Fi faible, mais rien n'est perdu |
| RSSI | < −75 dBm → risque de coupures |

## Sécurité

Depuis la version 0.8.0, le scanner n'a **plus de mot de passe**, ni sur sa page ni pour
l'OTA : tout appareil du réseau local peut lancer un scan ou remplacer le firmware. Ne
pas ouvrir ses ports sur Internet.

Les ordres (requêtes POST) doivent porter l'en-tête `X-Lidar: 1`. Un autre site ouvert
dans le navigateur ne peut donc pas commander le scanner à l'insu de l'utilisateur.

- Arrêt d'urgence : coupe `EN` du TMC2209 immédiatement.
- Une OTA en cours refuse les commandes de balayage.
- Un balayage en cours refuse l'OTA et le changement de réglages.

Voir aussi [ota.md](ota.md) et [wifi.md](wifi.md).
