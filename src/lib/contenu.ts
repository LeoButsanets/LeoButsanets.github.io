import { getCollection } from 'astro:content';

// Les brouillons sont visibles pendant le développement, jamais sur le site publié.
const publie = (brouillon: boolean) => import.meta.env.DEV || !brouillon;

export async function listerProjets() {
	const projets = await getCollection('projets', ({ data }) => publie(data.brouillon));
	return projets.sort((a, b) => a.data.ordre - b.data.ordre);
}

export async function listerBillets() {
	const billets = await getCollection('blog', ({ data }) => publie(data.brouillon));
	return billets.sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}

export async function listerVideos() {
	const videos = await getCollection('videos');
	return videos.sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}

export async function listerReves() {
	const reves = await getCollection('reves', ({ data }) => publie(data.brouillon));
	return reves.sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}

export type Dessin = { image: ImageMetadata; titre: string; date?: Date };

/**
 * Les dessins sont les images déposées dans src/assets/dessins/.
 * Nom de fichier conseillé : AAAA-MM-JJ-titre-du-dessin.jpg
 * (la date et le titre en sont déduits ; sans date, le nom entier sert de titre).
 */
export function listerDessins(): Dessin[] {
	const fichiers = import.meta.glob<{ default: ImageMetadata }>(
		'../assets/dessins/*.{png,jpg,jpeg,webp,avif,gif}',
		{ eager: true }
	);

	return Object.entries(fichiers)
		.map(([chemin, module]) => {
			const nom = chemin.split('/').pop()!.replace(/\.[^.]+$/, '');
			const avecDate = nom.match(/^(\d{4}-\d{2}-\d{2})-?(.*)$/);
			const titre = (avecDate ? avecDate[2] : nom).replace(/[-_]+/g, ' ').trim();
			return {
				image: module.default,
				titre,
				date: avecDate ? new Date(avecDate[1]) : undefined
			};
		})
		.sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
}

export const formaterDate = (d: Date) =>
	d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
