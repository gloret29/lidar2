# Station de réception

Une petite machine toujours allumée qui reçoit les scans et les montre dans un
navigateur. Elle remplace le logiciel du PC décrit dans le
[guide de démarrage](guide-demarrage.md) : rien à installer sur le PC.

- réception et enregistrement automatiques de chaque scan ;
- vue 3D, catégories, corbeille, assemblage et maillage ;
- export vers Blender et les autres logiciels 3D ;
- compilation du firmware et envoi au scanner.

> **Sans mot de passe.** Toute personne du réseau local peut ouvrir la page. Ne pas
> l'exposer sur Internet sans une protection devant (proxy avec authentification, VPN).

## Installer

Il faut Debian 13 (machine, VM ou conteneur LXC), 64 bits x86, **4 Go** de mémoire,
**16 Go** de disque et une **adresse IP fixe**. Le port 80 doit être libre.

En root :

```bash
apt install -y git
git clone https://github.com/gloret29/lidar2.git
./lidar2/station/installer.sh
```

À la fin, le script affiche l'adresse de la page.

Puis, sur la page du **scanner**, section **Station de réception** : entrer l'adresse de
la station et enregistrer. La page de la station affiche « aucun paquet reçu » jusqu'au
premier scan, c'est normal. **Tester la position 1**, au même endroit, envoie une pièce
fictive et confirme que la station la reçoit. Avec **Tester la position 2**, on obtient deux
scans de la même pièce pour s'exercer à l'assemblage.

### Conteneur Proxmox

Un conteneur non privilégié convient. À adapter : numéro, adresses, stockage, modèle.

```bash
pct create 119 local:vztmpl/debian-13-standard_13.1-2_amd64.tar.zst --hostname lidar \
  --cores 4 --memory 4096 --swap 1024 --rootfs local-lvm:16 --unprivileged 1 \
  --features nesting=1 --onboot 1 \
  --net0 name=eth0,bridge=vmbr0,ip=192.168.1.50/24,gw=192.168.1.1
pct start 119
pct enter 119
```

## Mesurer une pièce

### Relevé guidé, le plus simple

Bouton **Nouveau relevé guidé** de l'explorateur, puis le nom de la pièce. La station crée la
catégorie, y range les scans et contrôle chaque position dès qu'elle arrive :

| Message | Que faire |
|---|---|
| 50 % en commun ou plus | passer à la position suivante |
| juste assez | accepté, mais rester plus près la prochaine fois |
| pas assez, à refaire | rapprocher le scanner de la position précédente |
| orientation incertaine, à refaire | pièce trop symétrique : viser un endroit d'où l'on voit un détail reconnaissable |

**Attendre le résultat avant de déplacer le trépied.** **Refaire la dernière** met son scan à la
corbeille. Rien n'est assemblé tout seul : c'est le bouton **Assembler** qui le fait, avec les
seules positions acceptées. **Quitter** garde les scans.

### À la main

1. Bouton **Nouvelle catégorie** en haut de l'explorateur, par exemple « Salon ». Clic droit sur
   elle, puis **Ranger ici les prochains scans**.
2. Faire un scan par position ([conseils de placement](operation.md)), avec **Lancer le
   scan** en haut de la page. Voir ci-dessous.
3. Cocher les scans **dans l'ordre du parcours**, puis **Assembler**. Le premier sert de
   référence ; la place des autres est calculée.
4. Le résultat s'affiche : les murs doivent se superposer, pas apparaître en double.
5. **Nettoyer** le nuage assemblé, pour retirer les points isolés. Trois forces : commencer par
   **Normal**. Sur un scan non assemblé, le nettoyage retire aussi les points fantômes que le
   LiDAR invente au bord des objets ; nettoyer **avant** d'assembler est donc préférable si l'on
   en voit beaucoup.
6. **Mailler** le nuage nettoyé pour obtenir une surface.
7. Au besoin, **Nettoyer** aussi le maillage : il devient bien plus léger.

### Lancer un scan d'ici

Le panneau du haut montre l'état du scanner, règle la qualité et propose **Lancer le
scan**, **Arrêter** et **Arrêt d'urgence**. Il demande un firmware 0.8.0 ou plus récent.

- La première fois, indiquer l'adresse du scanner. Un scanner qui a déjà envoyé des
  points est reconnu tout seul.
- Au lancement, la station se déclare elle-même comme destinataire des points.
- La pièce se dessine en 3D pendant le scan. Ouvrir un autre scan arrête ce suivi, sans
  toucher au scan ; **Voir en direct** y revient.
- Le scan terminé s'ouvre dans la vue 3D.
- « Sens du moteur à vérifier » : un [contrôle à faire une fois](web.md#vérifier-le-sens-du-moteur),
  près du scanner.

La tête tourne dès le clic : vérifier que rien ne la gêne.

**Nettoyer** crée un nouveau fichier en `_net` et garde l'original :

- sur un nuage, les points isolés sont retirés ;
- sur un maillage, les morceaux isolés de moins de 0,05 m² sont retirés et les surfaces
  sont allégées, à 5 mm près. Les trous ne sont pas bouchés.

Un groupe compact de points parasites (reflet, personne qui passe) n'est pas reconnu :
le retirer à la main dans CloudCompare ou Blender.

### L'explorateur

La flèche en haut du panneau replie la liste pour laisser toute la place à la vue 3D, utile sur
téléphone. Pendant un scan, les boutons d'arrêt restent visibles.

Les catégories sont des dossiers, les scans leurs fichiers.

| Action | Geste |
|---|---|
| Ouvrir un scan, déplier une catégorie | Clic |
| Renommer, déplacer, nettoyer, mailler, supprimer | Clic droit, ou bouton **⋯** |
| Déplacer | Glisser sur une catégorie, ou dans le vide pour la quitter |
| Cocher plusieurs scans d'une catégorie | Case à gauche, Ctrl + clic, Maj + clic pour une série |
| Au clavier | Flèches, Entrée, Espace pour cocher, F2 pour renommer, Suppr |

Le triangle signale une remarque sur le scan : la lire en laissant la souris dessus.

Un scan supprimé reste 30 jours dans la corbeille. Supprimer une catégorie ne supprime
pas ses scans.

## Mesurer une distance

**Mesurer**, puis cliquer sur deux points. La distance s'affiche avec sa part horizontale et sa
part verticale. Un troisième clic recommence, Échap termine. La mesure va d'un point relevé à un
autre : zoomer pour viser juste, et compter 1 à 3 cm d'incertitude avec ce LiDAR.

## Obtenir un plan

**Plan** coupe la pièce à la hauteur réglée par le curseur **Couper en hauteur**, en mètres au-dessus
du sol, et reconnaît les murs. Curseur sur « tout » : la coupe se fait à 1,20 m. La hauteur reste
modifiable dans la fenêtre du plan, et la vue 3D suit.

- **PDF** : une page A4 à l'échelle. Imprimer à 100 % et contrôler la barre à la règle.
- **DXF** : pour LibreCAD, AutoCAD, FreeCAD. Unité : le millimètre. Calques `MURS`, `COTES` et
  `POINTS`, ce dernier pour vérifier.

Un meuble plus haut que la coupe apparaît comme un mur, et un mur caché manque. Partir d'un
nuage assemblé. Les cotes sont celles des parties vues, pas un relevé de géomètre.

## Calibrer le montage

Menu **⋯** d'un scan, **Calibrer avec ce scan** : voir [Calibration](calibration.md#calibration-assistée).
La station garde les mesures brutes de chaque scan (fichier `.npz`) ; **Recalculer** refait un
ancien scan avec la calibration actuelle. Les scans antérieurs au 1er janvier 2027 n'en ont pas.

## Exporter vers un autre logiciel

Afficher un scan d'un clic. Le menu **Télécharger** propose les formats selon le fichier :

| Fichier | Format | Pour |
|---|---|---|
| Nuage de points | PLY | Blender, MeshLab, CloudCompare |
| | PCD | Open3D, CloudCompare |
| | XYZ | texte, une ligne par point |
| Maillage | PLY, GLB | Blender |
| | OBJ | la plupart des logiciels 3D |
| | STL | CAO, impression 3D |

Les dimensions sont en **mètres**. Un logiciel d'impression 3D lit le STL en
millimètres : y agrandir la pièce 1000 fois pour retrouver la taille réelle.

### Dans Blender

Le plus simple est de **mailler** d'abord, puis de prendre le **GLB** :
**Fichier > Importer > glTF 2.0**.

Pour le nuage de points, **Fichier > Importer > Stanford PLY**. Les points se voient en
mode Édition, mais pas au rendu : ajouter pour cela un modificateur **Geometry Nodes**
avec le nœud **Mesh to Points**, rayon d'environ 0,01 m.

## Mettre à jour le firmware du scanner

Bouton de réglages, en haut de la liste : **Récupérer et compiler**, puis **Envoyer
au scanner**. Un firmware antérieur à 0.8.0 demande une dernière fois son mot de passe,
qui n'est pas enregistré. La première compilation prend quelques minutes.

Une **console** s'ouvre et montre la compilation, puis l'envoi, en direct. La fermer
n'arrête rien ; **Voir la console** la rouvre, tant que la station n'a pas redémarré.

## Entretien

| Élément | Emplacement |
|---|---|
| Scans, un sous-dossier par catégorie | `/var/lib/lidar2/scans` |
| [Calibration](calibration.md), lue au début de chaque scan | `/var/lib/lidar2/calibration.json` |
| Programme | `/opt/lidar2` |
| Journal | `journalctl -u lidar2` |

**Mettre la station à jour :** relancer le script après `git pull`. Les scans, la
calibration et les catégories sont conservés.

```bash
cd lidar2 && git pull && ./station/installer.sh
```

**Réglages**, avec `systemctl edit lidar2` :

```ini
[Service]
Environment=LIDAR_SCANNER=192.168.1.60
Environment=LIDAR_HTTP=8080
```

`LIDAR_SCANNER` préremplit l'adresse du scanner, `LIDAR_HTTP` change le port de la page.
