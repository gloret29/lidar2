# Générer la carte

`design.py` décrit toute la carte : pièces, liaisons, codes LCSC, placement.
Le reste en découle.

```bash
./tout.sh             # schéma, carte, routage, contrôles
python3 masse.py      # vias de masse, découplage, plans (ce que le DRC ignore)
python3 fab.py        # fichiers JLCPCB (refuse s'il reste une erreur DRC ou de masse)
python3 empreintes.py # compare les empreintes à celles du fournisseur
```

Il faut KiCad 9, Java 21, `xvfb-run` et
[FreeRouting 1.9.0](https://github.com/freerouting/freerouting/releases/tag/v1.9.0)
dans `freerouting/freerouting-1.9.0.jar`.

**`tout.sh` écrase `../carte/`** : après une retouche à la main dans KiCad, ne
plus le lancer.
