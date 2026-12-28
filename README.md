# Site vitrine

Site public : projets, dessins, vidéos et blog. Site statique construit avec Astro.
L'apparence actuelle est provisoire : la direction artistique reste à définir
(tout part des variables de `src/styles/base.css`).

## Lancer le site

```bash
npm install
```

```bash
npm run dev
```

Puis ouvrir http://localhost:4321.

## Ajouter du contenu

| Quoi | Où | Comment |
|---|---|---|
| Un projet | `src/content/projets/` | Un fichier Markdown par projet |
| Un dessin | `src/assets/dessins/` | Déposer l'image, nommée `AAAA-MM-JJ-titre.jpg` |
| Une vidéo | `src/content/videos.json` | Ajouter `{ "id": "<identifiant YouTube>", "titre": "…", "date": "AAAA-MM-JJ" }` |
| Un billet | `src/content/blog/` | Un fichier Markdown par billet (voir `exemple.md`) |
| À propos, En ce moment | `src/content/pages/` | Modifier le texte du fichier Markdown ; pour En ce moment, changer aussi la date `miseAJour` |

Un contenu marqué `brouillon: true` est visible en développement, jamais sur le site publié.

Les champs de chaque type de contenu sont décrits dans `src/content.config.ts`,
et les réglages généraux (nom, navigation) dans `src/site.ts`.
