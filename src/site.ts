// Réglages généraux du site, au même endroit.

export const site = {
	nom: 'Leo Butsanets',
	description: 'Dessins, visuels, jeux, vidéos et billets.',
	youtube: 'https://www.youtube.com/@leobutsanets5073'
};

export const navigation = [
	{ href: '/projets', label: 'Projets' },
	{ href: '/dessins', label: 'Dessins' },
	{ href: '/videos', label: 'Vidéos' },
	{ href: '/blog', label: 'Blog' },
	{ href: '/en-ce-moment', label: 'En ce moment' },
	{ href: '/a-propos', label: 'À propos' }
];

export const categories = {
	cinema: 'Cinéma',
	musique: 'Musique',
	manga: 'Manga & anime',
	autre: 'Autre'
} as const;

export const typesProjet = {
	visuels: 'Visuels',
	jeu: 'Jeu',
	video: 'Vidéo',
	autre: 'Autre'
} as const;
