# Générer la carte

`design.py` décrit toute la carte : pièces, liaisons, achats, placement.
Le reste en découle.

```bash
./tout.sh             # schéma, carte, routage, contrôles
python3 empreintes.py # compare les empreintes à celles du fournisseur
python3 fab.py        # gerbers, BOM, CPL et liste à souder (refuse s'il reste une erreur DRC)
```

Il faut KiCad 9, Java 21, `xvfb-run` et
[FreeRouting 1.9.0](https://github.com/freerouting/freerouting/releases/tag/v1.9.0)
dans `../../outils/freerouting/freerouting-1.9.0.jar` (chemin réglable dans `route.py`).

**`tout.sh` écrase `../carte/`** : après une retouche à la main dans KiCad, ne
plus le lancer.
