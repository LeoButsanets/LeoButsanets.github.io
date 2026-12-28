// Les pièces de l'appartement et leurs objets cliquables.
//
// Chaque pièce a un dessin de décor : src/assets/scene/<pièce>/fond.png.
// Toutes les mesures ci-dessous sont en pixels de ce dessin.
//
//  - cadre : la partie du dessin qu'on montre [x, y, largeur, hauteur]
//            (sert à laisser les notes et les marges hors champ) ;
//  - objets : pour chacun,
//      id   : son nom, et le nom du fichier de son calque s'il en a un
//             (src/assets/scene/<pièce>/<id>.png, même taille que le décor) ;
//      nom  : ce qu'on lit quand le « ? » est activé, et pour les lecteurs d'écran ;
//      zone : le rectangle cliquable [x, y, largeur, hauteur] ;
//      vers : la page ou la pièce où il mène, OU
//      mot  : une phrase affichée si l'objet ne mène encore nulle part.

export interface ObjetScene {
	id: string;
	nom: string;
	/** Inutile si l'objet a un calque : sa zone vient alors du dessin. */
	zone?: [number, number, number, number];
	vers?: string;
	mot?: string;
	/** 'lampe' : un clic allume ou éteint la lampe de la pièce.
	 *  'ecran' : un clic ouvre l'écran de l'ordinateur en grand. */
	action?: 'lampe' | 'ecran';
}

/** Une source de lumière, visible quand il fait nuit dans la pièce. */
export interface Lumiere {
	/** L'objet (calque) d'où part la lumière. */
	objet: string;
	/** Où dans l'objet, de 0 à 1 : [0.5, 0.5] = son centre. */
	ancre: [number, number];
	/** Portée du halo, en pixels du dessin. */
	rayon: number;
	couleur: string;
	/** De 0 à 1 : à quel point elle chasse l'obscurité. */
	force: number;
	/** Vrai pour la lumière que la lampe allume et éteint. */
	interrupteur?: boolean;
}

type Point = [number, number];

/** Un faisceau : la lumière part de la vitre et tombe sur le sol. Points en pixels du dessin. */
export interface Faisceau {
	/** Les quatre coins de la vitre : haut gauche, haut droite, bas droite, bas gauche. */
	vitre: [Point, Point, Point, Point];
	/** Les quatre coins de la tache au sol, dans le même ordre. */
	sol: [Point, Point, Point, Point];
	couleur: string;
	/** De 0 à 1 : à quel point la tache chasse l'obscurité. */
	force: number;
	/** Nombre de traits lumineux entre la vitre et le sol. */
	traits: number;
}

export interface Piece {
	id: string;
	nom: string;
	/** Adresse de la pièce sur le site. */
	adresse: string;
	cadre: [number, number, number, number];
	objets: ObjetScene[];
	/** Passages vers d'autres pièces tant qu'aucune porte n'est dessinée. */
	passages?: { nom: string; vers: string }[];
	/** Lumière qui entre par une fenêtre et dessine une tache au sol. */
	faisceaux?: Faisceau[];
	/** Si présent, la pièce passe du jour à la nuit selon l'heure du visiteur. */
	lumieres?: Lumiere[];
}

export const pieces: Piece[] = [
	{
		id: 'chambre',
		nom: 'La chambre',
		adresse: '/',
		// Dessinée dans Procreate : les objets viennent de chambre.calques.json
		// (produit par outils/psd_vers_scene.py), qui donne aussi leurs zones.
		cadre: [0, 0, 2360, 1640],
		passages: [{ nom: 'salon', vers: '/salon' }],
		lumieres: [
			{ objet: 'lampe', ancre: [0.5, 0.3], rayon: 620, couleur: '#ffc76b', force: 1, interrupteur: true },
			{ objet: 'ordinateur', ancre: [0.5, 0.4], rayon: 420, couleur: '#8fb8ff', force: 0.7 }
		],
		faisceaux: [
			{
				vitre: [[1912, 270], [2155, 331], [2132, 739], [1827, 689]],
				sol: [[1330, 1250], [1810, 1205], [1700, 1500], [1170, 1550]],
				couleur: '#c9d6ff',
				force: 0.9,
				traits: 6
			}
		],
		objets: [
			{ id: 'lit', nom: 'Lit', vers: '/reves' },
			{ id: 'chevet', nom: 'Table de chevet', vers: '/blog' },
			{ id: 'lampe', nom: 'Lampe', action: 'lampe' },
			{ id: 'ordinateur', nom: 'Ordinateur', action: 'ecran' },
			{ id: 'fenetre', nom: 'Fenêtre', mot: 'Dehors, Paris. On pourra bientôt sortir.' }
		]
	},
	{
		id: 'salon',
		nom: 'Le salon',
		adresse: '/salon',
		cadre: [60, 40, 1900, 1310],
		objets: [
			{
				id: 'porte',
				nom: 'Porte (chambre)',
				zone: [235, 290, 160, 500],
				vers: '/'
			},
			{
				id: 'poster',
				nom: 'Poster',
				zone: [1395, 60, 205, 270],
				vers: '/blog'
			},
			{
				id: 'tele',
				nom: 'Télé',
				zone: [775, 350, 710, 310],
				vers: '/videos'
			},
			{
				id: 'platine',
				nom: 'Platine et vinyles',
				zone: [235, 650, 420, 315],
				vers: '/projets/covers-petit-a-breaks'
			},
			{
				id: 'manette',
				nom: 'Manette',
				zone: [1050, 880, 320, 180],
				vers: '/projets/pixelcover'
			},
			{
				id: 'journal',
				nom: 'Journal',
				zone: [545, 1145, 290, 165],
				mot: "Le journal n'est pas encore imprimé."
			}
		]
	}
];

export const trouverPiece = (id: string) => pieces.find((p) => p.id === id)!;
