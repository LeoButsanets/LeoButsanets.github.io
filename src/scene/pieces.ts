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
	/** Si présent, le halo prend cette forme (points en pixels du dessin) au lieu d'un rond ;
	 *  `rayon` ne sert alors plus. */
	forme?: [number, number][];
	couleur: string;
	/** De 0 à 1 : à quel point elle chasse l'obscurité. */
	force: number;
	/** Vrai pour la lumière que la lampe allume et éteint. */
	interrupteur?: boolean;
}

type Point = [number, number];

/** Une nappe de lumière aux bords droits (rayons d'une fenêtre, cône d'une lampe).
 *  Points en pixels du dessin. Elle s'estompe en s'éloignant du premier point de `sens`, et s'éteint à la distance du second. */
export interface Nappe {
	/** Le contour de la zone éclairée. Il va plus loin que la portée,
	 *  pour que la lumière s'éteigne avant d'atteindre son bord. */
	points: Point[];
	/** D'où part la lumière, et jusqu'où elle porte avant de s'éteindre. */
	sens: [Point, Point];
	couleur: string;
	/** De 0 à 1 : à quel point elle chasse l'obscurité. */
	force: number;
	/** Vrai si la lampe l'allume et l'éteint. */
	interrupteur?: boolean;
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
	/** Rayons de la fenêtre et cônes des lampes. */
	nappes?: Nappe[];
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
		// Les mesures sont ramenées à 2360 de large, quelle que soit la taille de la toile.
		cadre: [0, 0, 2360, 1699],
		passages: [{ nom: 'salon', vers: '/salon' }],
		// Halos à la forme de ce qui éclaire : les abat-jour et l'écran.
		lumieres: [
			{ objet: 'lampe', ancre: [0.5, 0.2], rayon: 0, forme: [[950, 545], [1098, 545], [1145, 672], [902, 672]], couleur: '#ffc76b', force: 1, interrupteur: true },
			{ objet: 'lampe-chevet', ancre: [0.5, 0.3], rayon: 0, forme: [[68, 892], [144, 888], [165, 1015], [48, 1015]], couleur: '#ffe0a3', force: 1, interrupteur: true },
			{ objet: 'ordinateur', ancre: [0.5, 0.35], rayon: 0, forme: [[1400, 480], [1710, 455], [1705, 660], [1412, 698]], couleur: '#8fb8ff', force: 0.9 }
		],
		// Tracés repris du dessin de la lumière (Room, calque de traits).
		nappes: [
			{
				// La fenêtre : une nappe droite qui traverse la pièce.
				points: [[1918, 360], [2207, 425], [2171, 785], [950, 1961], [376, 1556], [345, 1338], [366, 1026]],
				sens: [[2050, 570], [700, 1150]],
				couleur: '#cfe0ff',
				force: 0.75
			},
			{
				// Lampe du guéridon, vers le plafond.
				points: [[968, 566], [1080, 566], [1230, -103], [874, 113]],
				sens: [[1024, 566], [1040, 180]],
				couleur: '#ffd27a',
				force: 0.8,
				interrupteur: true
			},
			{
				// Lampe du guéridon, vers le sol.
				points: [[926, 655], [1121, 655], [1443, 1098], [606, 1108]],
				sens: [[1024, 655], [1024, 950]],
				couleur: '#ffd27a',
				force: 0.8,
				interrupteur: true
			},
			{
				// Lampe de chevet, vers le plafond.
				points: [[80, 905], [132, 900], [185, 631], [-29, 590]],
				sens: [[105, 903], [90, 700]],
				couleur: '#ffe0a3',
				force: 0.7,
				interrupteur: true
			},
			{
				// Lampe de chevet, vers le sol.
				points: [[65, 1003], [148, 1003], [412, 1145], [-1, 1173]],
				sens: [[105, 1003], [170, 1130]],
				couleur: '#ffe0a3',
				force: 0.7,
				interrupteur: true
			}
		],
		objets: [
			{ id: 'lit', nom: 'Lit', vers: '/reves' },
			{ id: 'chevet', nom: 'Table de chevet', vers: '/blog' },
			{ id: 'livre', nom: 'Livre', mot: 'Lecture du moment : la page arrive bientôt.' },
			{ id: 'casque', nom: 'Casque', mot: 'Musique du moment : la page arrive bientôt.' },
			{ id: 'cadre', nom: 'Dessin encadré', vers: '/dessins' },
			{ id: 'lampe', nom: 'Lampe', action: 'lampe' },
			{ id: 'lampe-chevet', nom: 'Lampe de chevet', action: 'lampe' },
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
