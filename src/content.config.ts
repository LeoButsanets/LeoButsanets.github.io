import { defineCollection } from 'astro:content';
import { file, glob } from 'astro/loaders';
import { z } from 'astro/zod';

// Chaque collection décrit un type de contenu du site.
// Ajouter du contenu = ajouter un fichier, sans toucher au code des pages.

/** Projets : un fichier Markdown par projet dans src/content/projets/. */
const projets = defineCollection({
	loader: glob({ pattern: '**/*.md', base: './src/content/projets' }),
	schema: ({ image }) =>
		z.object({
			titre: z.string(),
			resume: z.string(),
			type: z.enum(['visuels', 'jeu', 'video', 'autre']),
			/** Lien vers le projet lui-même (site, compte Instagram…). */
			lien: z.url().optional(),
			lienTexte: z.string().optional(),
			couverture: image().optional(),
			galerie: z.array(image()).default([]),
			/** Plus le nombre est petit, plus le projet apparaît tôt. */
			ordre: z.number().default(100),
			brouillon: z.boolean().default(false)
		})
});

/** Blog : billets et reviews, un fichier Markdown par billet dans src/content/blog/. */
const blog = defineCollection({
	loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
	schema: ({ image }) =>
		z.object({
			titre: z.string(),
			date: z.coerce.date(),
			categorie: z.enum(['cinema', 'musique', 'manga', 'autre']),
			/** L'œuvre dont parle le billet, si c'est une review. */
			oeuvre: z.string().optional(),
			couverture: image().optional(),
			brouillon: z.boolean().default(false)
		})
});

/** Vidéos : une liste dans src/content/videos.json. */
const videos = defineCollection({
	loader: file('./src/content/videos.json'),
	schema: z.object({
		/** L'identifiant YouTube : ce qui suit « v= » dans l'adresse de la vidéo. */
		id: z.string(),
		titre: z.string(),
		date: z.coerce.date()
	})
});

/** Rêves : un fichier Markdown par rêve dans src/content/reves/. */
const reves = defineCollection({
	loader: glob({ pattern: '**/*.md', base: './src/content/reves' }),
	schema: z.object({
		/** La nuit du rêve. */
		date: z.coerce.date(),
		titre: z.string().optional(),
		brouillon: z.boolean().default(false)
	})
});

export const collections = { projets, blog, videos, reves };
