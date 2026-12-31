# Animation du scanner

**[Ouvrir la version interactive](https://gloret29.github.io/lidar2/docs/animation/)**

![Aperçu accéléré](lidar2.gif)

| Fichier | Contenu |
|---|---|
| [lidar2.mp4](lidar2.mp4) | Vidéo de 60 s : montage, mise sur trépied, prise de référence, balayage, nuage de points |
| `lidar2.gif` | La même, deux fois plus rapide |
| `index.html`, `pieces.json` | Version interactive : on tourne la vue et on avance par chapitre |

Pour l'ouvrir depuis une copie locale (connexion Internet nécessaire), dans ce dossier :

```bash
python3 -m http.server 8000     # puis http://localhost:8000
```

**C'est une illustration, pas un vrai scan.** Les pièces imprimées viennent des
fichiers STL ; le moteur, la carte et le LiDAR sont simplifiés, la pièce scannée
est fictive et les durées sont accélérées.
