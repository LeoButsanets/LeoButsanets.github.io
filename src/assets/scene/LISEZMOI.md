# Dessins des pièces

Un dossier par pièce : `chambre/`, `salon/`.

## Chambre : produite à partir du PSD Procreate

Les images de `chambre/` et le fichier `src/scene/chambre.calques.json` sont
fabriqués par un script. Ne pas les modifier à la main : relancer le script.

```bash
uv run --exclude-newer "7 days" --with psd-tools --with pillow python outils/psd_vers_scene.py "/Users/leo.butsanets/Documents/site/room/room_init.psd" chambre
```

Dans le PSD :

- seuls les calques **visibles** sont pris (masquer croquis et références) ;
- le calque visible qui couvre toute la page devient le fond ;
- le trait et la couleur d'un même objet doivent être **voisins** dans la pile :
  ils sont fusionnés en un seul objet ;
- l'objet prend le nom de son calque nommé. Les calques restés « Calque 12 » sont
  reconnus grâce à la table `NOMS` en tête du script : mieux vaut les renommer.

Ce que fait chaque objet (page, mot, ou rien) se règle dans `src/scene/pieces.ts`.
Un objet du PSD absent de cette liste est affiché comme simple décor.

## Salon : encore le croquis

`salon/fond.png` est le croquis, avec des zones cliquables placées à la main
dans `src/scene/pieces.ts`.
