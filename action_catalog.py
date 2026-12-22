import unicodedata


ACTION_DEFINITIONS = {
    "open_url": {
        "group": "Web",
        "label": "Ouvrir un site web",
        "description": "Ouvre une adresse dans le navigateur par défaut.",
        "placeholder": "Exemple : https://wibbo.org",
        "examples": "Adresse complète avec https://. Astuce : {presse-papiers} est remplacé par ce que tu as copié (ex : https://www.google.com/search?q={presse-papiers}).",
        "needs_value": True
    },
    "program": {
        "group": "Programmes",
        "label": "Lancer un programme ou un fichier",
        "description": "Lance un programme (.exe, .bat, .py, .ps1…), ouvre un fichier avec son application par défaut ou exécute une commande.",
        "placeholder": "Chemin complet ou nom (notepad, chrome…)",
        "examples": "Clique sur « Parcourir… » pour choisir le fichier : les chemins avec espaces et les variables comme %APPDATA% fonctionnent.",
        "needs_value": True,
        "browse": "program"
    },
    "build_exe": {
        "group": "Programmes",
        "label": "Convertir en .exe",
        "description": "Transforme un programme en .exe selon son extension (.py, .ps1, .bat, .cs, .csproj).",
        "placeholder": "Vide = choisir le fichier au clic",
        "examples": "Laisse vide pour choisir à chaque fois, ou indique toujours le même fichier.",
        "needs_value": True,
        "optional_value": True,
        "browse": "any"
    },
    "hotkey": {
        "group": "Clavier",
        "label": "Raccourci clavier",
        "description": "Simule une combinaison de touches.",
        "placeholder": "Exemple : ctrl+shift+esc",
        "examples": "Exemples : ctrl+c, alt+tab, ctrl+shift+esc",
        "needs_value": True
    },
    "text": {
        "group": "Clavier",
        "label": "Écrire du texte",
        "description": "Écrit automatiquement un texte dans la fenêtre active.",
        "placeholder": "Exemple : Bonjour, voici mon texte",
        "examples": "Le texte est tapé dans la fenêtre active. Jetons : {date}, {heure}, {date_heure}, {date_iso}, {presse-papiers}.",
        "needs_value": True,
        "timing_fields": ("key_delay",),
        "timing_hint": "Vide = texte collé d'un coup. Sinon chaque caractère est tapé avec ce délai ; "
                       "le second champ (facultatif) donne un délai aléatoire entre les deux valeurs."
    },
    "copy_text": {
        "group": "Clavier",
        "label": "Copier du texte (ou vider le presse-papiers)",
        "description": "Place un texte dans le presse-papiers Windows sans le saisir.",
        "placeholder": "Texte à copier (vide = vider le presse-papiers)",
        "examples": "Combine avec un raccourci Ctrl+V à l'étape suivante. Jetons : {date}, {heure}, {presse-papiers}…",
        "needs_value": True,
        "optional_value": True
    },
    "comment": {
        "group": "Organisation",
        "label": "Commentaire / repère",
        "description": "Ne fait rien : sert à nommer une partie d'une longue séquence (« Menu principal », « Boss 2 »…).",
        "placeholder": "Texte du repère",
        "examples": "Très utile dans un enregistrement précis pour retrouver une étape ou rejouer exactement un passage.",
        "needs_value": True
    },
    "wait_frames": {
        "group": "Temporisation",
        "label": "Attendre N images",
        "description": "Attend un nombre d'images (frames) : 3 images à 60 par seconde = 50 ms. Utile pour synchroniser une séquence sur une application ou un jeu.",
        "placeholder": "Images (ex : 3 ou 3@60 ; 90@144 = 90 images à 144/s)",
        "examples": "Sans « @ », 60 images par seconde sont supposées.",
        "needs_value": True
    },
    "key_hold": {
        "group": "Clavier",
        "label": "Maintenir une touche un moment",
        "description": "Enfonce une touche, la garde le temps indiqué, puis la relâche toute seule.",
        "placeholder": "touche, durée (ex : space, 250 ms)",
        "examples": "d, 1.5 s  → avance pendant 1,5 seconde.",
        "needs_value": True
    },
    "key_repeat": {
        "group": "Clavier",
        "label": "Répéter une touche",
        "description": "Appuie plusieurs fois sur une touche, à intervalle régulier.",
        "placeholder": "touche, nombre, intervalle (ex : a, 10, 50 ms)",
        "examples": "enter, 5, 200 ms  → cinq appuis sur Entrée.",
        "needs_value": True
    },
    "virtual_desktop": {
        "group": "Fenêtres",
        "label": "Bureau virtuel",
        "description": "Change de bureau virtuel Windows, en crée ou en ferme un, ou ouvre la vue des tâches.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Un bouton « Bureau suivant » et un « Bureau précédent » suffisent pour naviguer.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "next": "Bureau suivant",
            "previous": "Bureau précédent",
            "new": "Nouveau bureau",
            "close": "Fermer le bureau actuel",
            "overview": "Vue des tâches (Win+Tab)"
        }
    },
    "wait": {
        "group": "Temporisation",
        "label": "Attendre",
        "description": "Attend avant de passer à l’étape suivante.",
        "placeholder": "Exemple : 2 (secondes) ou 2-5 (durée aléatoire)",
        "examples": "Utile après l’ouverture d’un site ou d’un programme. Écris 2-5 pour attendre un temps aléatoire entre 2 et 5 secondes (plus naturel pour un clic automatique).",
        "needs_value": True
    },
    "wait_screen_change": {
        "group": "Détection",
        "label": "Attendre un changement d’écran",
        "description": "Attend qu'une zone change d'un pourcentage réglable, utile pour détecter une animation ou une transition sans rechercher une image précise.",
        "placeholder": "Pourcentage minimum changé (ex : 2)",
        "examples": "Utilise une zone précise pour éviter les horloges, curseurs et animations secondaires. Ajoute une stabilité dans les options si nécessaire.",
        "needs_value": True,
        "timeout": True
    },
    "wait_screen_stable": {
        "group": "Détection",
        "label": "Attendre que l’écran soit stable",
        "description": "Attend qu'une zone cesse de changer pendant la durée indiquée, pratique après une animation ou un chargement.",
        "placeholder": "Tolérance de changement en % (ex : 2)",
        "examples": "Une animation peut rester légèrement active : augmente la tolérance si elle ne devient jamais assez stable.",
        "needs_value": True,
        "timeout": True
    },
    "wait_file": {
        "group": "Détection",
        "label": "Attendre un fichier ou dossier",
        "description": "Attend qu'un chemin apparaisse ou disparaisse, avec une durée maximale.",
        "placeholder": "Chemin complet ou dossier",
        "examples": "Utile après une exportation : attends le fichier avant de l'ouvrir ou de le déplacer.",
        "needs_value": True,
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Apparaît", "disappear": "Disparaît"}
    },
    "wait_image": {
        "group": "Détection",
        "label": "Attendre une image",
        "description": "Attend qu'une image apparaisse (ou disparaisse) à l'écran, avec une zone et une précision réglables. Peut cliquer dessus.",
        "placeholder": "Exemple : C:\\Images\\bouton-connecter.png",
        "examples": "Utilise « Capturer à l'écran » pour découper l'image directement. Le délai maximum évite d'attendre sans fin.",
        "needs_value": True,
        "browse": "image",
        "detect": "image",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Apparaît", "disappear": "Disparaît"}
    },
    "wait_text": {
        "group": "Détection",
        "label": "Attendre un texte",
        "description": "Attend qu'un texte soit visible (ou disparaisse) grâce à l'OCR, dans tout l'écran ou une zone choisie.",
        "placeholder": "Exemple : Connexion réussie",
        "examples": "Casse ignorée par défaut. Baisse la précision si l'OCR fait des fautes de lecture. Nécessite Tesseract.",
        "needs_value": True,
        "detect": "text",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Apparaît", "disappear": "Disparaît"}
    },
    "wait_color": {
        "group": "Détection",
        "label": "Attendre une couleur",
        "description": "Attend qu'une couleur apparaisse (ou disparaisse) à l'écran ou dans une zone : bouton qui devient vert, barre de chargement…",
        "placeholder": "Couleur : #RRGGBB (ex : #00FF00)",
        "examples": "Utilise la pipette pour prendre la couleur directement à l'écran. Précision 100 % = exactement cette couleur.",
        "needs_value": True,
        "detect": "color",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Apparaît", "disappear": "Disparaît"}
    },
    "wait_window": {
        "group": "Détection",
        "label": "Attendre une fenêtre",
        "description": "Attend qu'une fenêtre s'ouvre (ou se ferme), repérée par une partie de son titre.",
        "placeholder": "Partie du titre (ex : Photoshop)",
        "examples": "Pratique après « Lancer un programme » : la suite attend que le programme soit vraiment ouvert.",
        "needs_value": True,
        "detect": "window",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "S'ouvre", "disappear": "Se ferme"}
    },
    "bluetooth": {
        "group": "Windows",
        "label": "Bluetooth",
        "description": "Bascule l’adaptateur Bluetooth Windows.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Peut nécessiter les droits administrateur.",
        "needs_value": False,
        "unique": True,
        "modes": True
    },
    "media": {
        "group": "Médias",
        "label": "Contrôle multimédia",
        "description": "Lecture / pause, piste suivante ou précédente de l'application multimédia active.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Fonctionne avec les applications compatibles avec les touches multimédias Windows.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "play_pause": "Lecture / pause",
            "next": "Piste suivante",
            "previous": "Piste précédente"
        }
    },
    "active_window": {
        "group": "Fenêtres",
        "label": "Fenêtre active",
        "description": "Réduit, agrandit, ancre (Win + flèches), épingle, ferme ou envoie la fenêtre actuellement au premier plan vers l'écran suivant.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Combine avec « Activer une fenêtre » pour organiser ton bureau en un clic. Le dernier écran revient vers le premier.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "minimize": "Réduire",
            "restore": "Restaurer",
            "maximize": "Agrandir",
            "topmost": "Épingler (premier plan)",
            "snap_left": "Ancrer à gauche (Win+←)",
            "snap_right": "Ancrer à droite (Win+→)",
            "snap_up": "Agrandir (Win+↑)",
            "snap_down": "Réduire / restaurer (Win+↓)",
            "next_screen": "Envoyer vers l'écran suivant",
            "tile_left": "Moitié gauche",
            "tile_right": "Moitié droite",
            "tile_top": "Moitié haute",
            "tile_bottom": "Moitié basse",
            "close": "Fermer"
        }
    },
    "kill_process": {
        "group": "Programmes",
        "label": "Fermer un programme",
        "description": "Force la fermeture d'un programme par son nom de processus.",
        "placeholder": "Exemple : notepad.exe",
        "examples": "Équivalent de « taskkill /IM nom.exe /F » : les données non enregistrées sont perdues.",
        "needs_value": True
    },
    "mouse_click": {
        "group": "Souris",
        "label": "Clic de souris",
        "description": "Clique à une position de l'écran (ou à la position actuelle).",
        "placeholder": "x,y (vide = position actuelle)",
        "examples": "Exemple : 1200,540. Utilise « Choisir à l'écran » pour ne pas deviner les coordonnées (0,0 = coin haut-gauche de l'écran principal).",
        "needs_value": True,
        "optional_value": True,
        "pick": "point",
        "modes": True,
        "mode_labels": {
            "left": "Clic gauche",
            "right": "Clic droit",
            "double": "Double-clic",
            "middle": "Clic molette"
        }
    },
    "block_repeat": {
        "group": "Blocs",
        "label": "Répéter",
        "description": "Répète toutes les étapes jusqu'à « Fin du bloc ». 0 = sans fin, jusqu'à l'arrêt de la macro (second appui ou raccourci d'arrêt).",
        "placeholder": "Nombre de fois (0 = sans fin)",
        "examples": "Exemple : Répéter 10 fois [Clic de souris, Attendre 1 s] Fin du bloc.",
        "needs_value": True
    },
    "block_while": {
        "group": "Blocs",
        "label": "Tant que…",
        "description": "Répète les étapes jusqu'à « Fin du bloc » tant que la condition est vraie (testée avant chaque tour).",
        "placeholder": "Valeur à rechercher",
        "examples": "Exemple : Tant que l'image « chargement.png » est visible → Attendre 1 s.",
        "needs_value": True,
        "modes": True,
        "mode_labels": {
            "image": "Une image est visible",
            "text": "Un texte est visible",
            "color": "Une couleur est visible",
            "window": "Une fenêtre est ouverte",
            "process": "Un programme est lancé",
            "sound": "Un son est joué",
            "clipboard": "Le presse-papiers contient…",
            "time": "Il est (horaire / jour)…",
            "variable": "Une variable vérifie…"
        }
    },
    "block_if": {
        "group": "Blocs",
        "label": "Si…",
        "description": "Exécute les étapes jusqu'à « Sinon » (ou « Fin du bloc ») seulement si la condition est vraie.",
        "placeholder": "Valeur à rechercher",
        "examples": "Exemple : Si le texte « Erreur » est visible → Afficher un message → Fin du bloc.",
        "needs_value": True,
        "modes": True,
        "mode_labels": {
            "image": "Une image est visible",
            "text": "Un texte est visible",
            "color": "Une couleur est visible",
            "window": "Une fenêtre est ouverte",
            "process": "Un programme est lancé",
            "sound": "Un son est joué",
            "clipboard": "Le presse-papiers contient…",
            "time": "Il est (horaire / jour)…",
            "variable": "Une variable vérifie…"
        }
    },
    "block_and": {
        "group": "Blocs",
        "label": "Et…",
        "description": "Ajoute une condition au « Si » / « Tant que » juste au-dessus : les deux doivent être vraies.",
        "placeholder": "Valeur à rechercher",
        "examples": "Exemple : Si l'image « jeu.png » est visible → Et la fenêtre « Discord » est ouverte. « Et » passe avant « Ou ».",
        "needs_value": True,
        "modes": True,
        "mode_labels": {
            "image": "Une image est visible",
            "text": "Un texte est visible",
            "color": "Une couleur est visible",
            "window": "Une fenêtre est ouverte",
            "process": "Un programme est lancé",
            "sound": "Un son est joué",
            "clipboard": "Le presse-papiers contient…",
            "time": "Il est (horaire / jour)…",
            "variable": "Une variable vérifie…"
        }
    },
    "block_or": {
        "group": "Blocs",
        "label": "Ou…",
        "description": "Ajoute une condition au « Si » / « Tant que » juste au-dessus : une seule des deux suffit.",
        "placeholder": "Valeur à rechercher",
        "examples": "Exemple : Si le texte « Victoire » est visible → Ou le texte « Défaite » est visible. A et B ou C = (A et B) ou C.",
        "needs_value": True,
        "modes": True,
        "mode_labels": {
            "image": "Une image est visible",
            "text": "Un texte est visible",
            "color": "Une couleur est visible",
            "window": "Une fenêtre est ouverte",
            "process": "Un programme est lancé",
            "sound": "Un son est joué",
            "clipboard": "Le presse-papiers contient…",
            "time": "Il est (horaire / jour)…",
            "variable": "Une variable vérifie…"
        }
    },
    "block_else": {
        "group": "Blocs",
        "label": "Sinon",
        "description": "Dans un bloc « Si » : les étapes qui suivent s'exécutent quand la condition est fausse.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "À placer entre les étapes du « Si » et « Fin du bloc ».",
        "needs_value": False
    },
    "block_end": {
        "group": "Blocs",
        "label": "Fin du bloc",
        "description": "Ferme le dernier bloc ouvert (Répéter, Tant que ou Si).",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Chaque « Répéter », « Tant que » et « Si » a besoin de sa « Fin du bloc ».",
        "needs_value": False
    },
    "block_break": {
        "group": "Blocs",
        "label": "Quitter la boucle",
        "description": "Sort immédiatement de la boucle « Répéter » ou « Tant que » en cours.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Souvent placé dans un « Si » : Si l'image est visible → Quitter la boucle.",
        "needs_value": False
    },
    "text_variable": {
        "group": "Variables",
        "label": "Variable texte",
        "description": "Garde un texte en mémoire pendant la macro : texte fixe, presse-papiers, texte lu à l'écran (OCR) ou titre de la fenêtre active. Utilisable avec {var:nom} ou dans un « Si ».",
        "placeholder": "Texte (jetons {date}, {var:autre}…)",
        "examples": "Exemple : lire un score à l'écran, « Extraire le nombre », puis « Si score > 100 ». Le nom de la variable s'écrit en minuscules.",
        "needs_value": True,
        "value_modes": ("set", "append"),
        "modes": True,
        "mode_labels": {
            "set": "Définir le texte",
            "append": "Ajouter à la fin",
            "clipboard": "Copier le presse-papiers",
            "ocr": "Lire le texte à l'écran (OCR)",
            "window_title": "Titre de la fenêtre active",
            "extract_number": "Extraire le nombre du texte"
        },
        "extra_fields": (("variable", "Nom de la variable", "name", "s"),)
    },
    "wait_process": {
        "group": "Détection",
        "label": "Attendre un programme",
        "description": "Attend qu'un programme soit lancé (ou arrêté), repéré par son nom.",
        "placeholder": "Nom du programme (ex : chrome)",
        "examples": "Une partie du nom suffit : « chrome » trouve chrome.exe.",
        "needs_value": True,
        "detect": "process",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Est lancé", "disappear": "S'arrête"}
    },
    "wait_sound": {
        "group": "Détection",
        "label": "Attendre un son / un silence",
        "description": "Attend que l'ordinateur se mette à jouer un son (ou devienne silencieux) : fin d'une vidéo, alerte, appel…",
        "placeholder": "Sensibilité en % (vide = 2)",
        "examples": "Plus le nombre est bas, plus la détection est sensible. Mesure le son sorti par les haut-parleurs par défaut.",
        "needs_value": True,
        "optional_value": True,
        "detect": "sound",
        "timeout": True,
        "modes": True,
        "mode_labels": {"appear": "Un son est joué", "disappear": "Silence"}
    },
    "wait_sound_file": {
        "group": "Détection",
        "label": "Attendre un son précis",
        "description": "Attend que l'ordinateur joue un son qui ressemble au fichier .wav choisi (notification, alerte de jeu, sonnerie…), quel que soit le volume.",
        "placeholder": "Fichier .wav du son à reconnaître",
        "examples": "Garde un extrait court du son seul (0,2 à 10 s). Si le son n'est pas reconnu, le message d'erreur donne la meilleure ressemblance mesurée : règle la tolérance en dessous.",
        "needs_value": True,
        "browse": "audio",
        "timeout": True,
        "timing_fields": ("similarity",),
        "timing_hint": "Tolérance : plus le pourcentage est bas, plus un son couvert par d'autres bruits est accepté, mais plus les fausses détections sont possibles. Vide = 60 %."
    },
    "notify": {
        "group": "Windows",
        "label": "Notification Windows",
        "description": "Affiche une notification dans la zone de notification de Windows.",
        "placeholder": "Message (jetons {date}, {var:nom}…)",
        "examples": "Parfait en fin de macro pour être prévenu sans fenêtre bloquante.",
        "needs_value": True,
        "extra_fields": (("title", "Titre (optionnel)", "text", "StreamDeck Emkytods"),)
    },
    "speak": {
        "group": "Médias",
        "label": "Lire un texte à voix haute",
        "description": "Lit un texte avec la voix de synthèse de Windows.",
        "placeholder": "Texte à lire (jetons {heure}, {var:nom}…)",
        "examples": "Exemple : « Téléchargement terminé ». « Attendre la fin » bloque la macro pendant la lecture.",
        "needs_value": True,
        "modes": True,
        "mode_labels": {"async": "Continuer pendant la lecture", "wait": "Attendre la fin"}
    },
    "close_window": {
        "group": "Fenêtres",
        "label": "Fermer une fenêtre",
        "description": "Ferme (comme la croix) la fenêtre dont le titre contient le texte indiqué.",
        "placeholder": "Partie du titre (ex : Bloc-notes)",
        "examples": "Le programme peut demander d'enregistrer avant de se fermer.",
        "needs_value": True
    },
    "show_desktop": {
        "group": "Fenêtres",
        "label": "Afficher le bureau",
        "description": "Réduit toutes les fenêtres (Win + D) ; un second appel les restaure.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Pratique avant une capture d'écran du bureau.",
        "needs_value": False
    },
    "clipboard_transform": {
        "group": "Productivité",
        "label": "Transformer le presse-papiers",
        "description": "Modifie le texte copié : majuscules, minuscules, une seule ligne, sans mise en forme…",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Exemple : Win+V puis ce bouton pour coller du texte propre.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "plain": "Texte brut (sans mise en forme)",
            "upper": "MAJUSCULES",
            "lower": "minuscules",
            "title": "Première Lettre En Majuscule",
            "trim": "Supprimer les espaces autour",
            "one_line": "Tout sur une seule ligne"
        }
    },
    "file_operation": {
        "group": "Productivité",
        "label": "Copier / déplacer un fichier",
        "description": "Copie ou déplace un fichier ou un dossier. N'écrase jamais un élément existant.",
        "placeholder": "Fichier ou dossier à copier / déplacer",
        "examples": "Si la destination est un dossier, le nom d'origine est conservé.",
        "needs_value": True,
        "browse": "any",
        "modes": True,
        "mode_labels": {"copy": "Copier", "move": "Déplacer"},
        "extra_fields": (("destination", "Destination", "path", "Dossier ou nom du fichier de destination"),)
    },
    "wait_until": {
        "group": "Temporisation",
        "label": "Attendre jusqu'à une heure",
        "description": "Met la macro en pause jusqu'à l'heure indiquée (aujourd'hui, ou demain si elle est passée).",
        "placeholder": "Heure HH:MM (ex : 08:30)",
        "examples": "La macro reste active jusqu'à l'heure : utilise le bouton Stop pour l'annuler.",
        "needs_value": True
    },
    "goto": {
        "group": "Flux avancé",
        "label": "Aller à l'étape (boucle)",
        "description": "(Avancé — les blocs « Répéter », « Si » et « Tant que » sont plus simples.) Saute à une autre étape de la séquence : sert à faire des boucles. La macro tourne jusqu'au second appui sur le bouton (ou le raccourci d'arrêt), sauf si tu limites les retours.",
        "placeholder": "N° de l'étape (ex : 1)",
        "examples": "« Répéter au plus » limite le nombre de retours ; ensuite la séquence continue normalement.",
        "needs_value": True,
        "toggle_action": True,
        "timing_fields": ("max_jumps",),
        "timing_hint": "Répéter au plus : vide = boucle sans fin. Les numéros suivent les déplacements d'étapes."
    },
    "counter": {
        "group": "Variables",
        "label": "Variable / compteur / chrono",
        "description": "Modifie une variable numérique de la macro (ex : n, vide au départ = 0). La variable spéciale « chrono » mesure le temps écoulé depuis le début de la macro ou sa dernière remise à 0.",
        "placeholder": "Valeur (vide = 1 pour Ajouter)",
        "examples": "Ajouter : n + valeur. Fixer à : n = valeur. Remettre à 0. Pour chrono : 120, 30 s, 2 min.",
        "needs_value": True,
        "optional_value": True,
        "value_modes": ["add", "set"],
        "modes": True,
        "mode_labels": {
            "add": "Ajouter",
            "set": "Fixer à",
            "reset": "Remettre à 0"
        },
        "timing_fields": ("variable",),
        "timing_hint": "Variable : nom libre (défaut « n »). Chaque lancement de la macro repart de 0."
    },
    "if_variable": {
        "group": "Flux avancé",
        "label": "Condition : si… aller à l'étape",
        "description": "(Avancé — les blocs « Répéter », « Si » et « Tant que » sont plus simples.) Compare une variable (ou le chrono) à une valeur. Si c'est vrai, saute à « Alors étape » ; sinon à « Sinon étape », ou à l'étape suivante si ce champ est vide.",
        "placeholder": "Valeur à comparer (ex : 2, ou 120 s)",
        "examples": "Exemple : variable n, ≥, 2, Alors étape 6.",
        "needs_value": True,
        "toggle_action": True,
        "timing_fields": ("variable", "target", "else_target"),
        "timing_hint": "Variable vide = « n ». Pour un temps : variable chrono et valeur en s, min…",
        "modes": True,
        "mode_labels": {
            "eq": "= (égal)",
            "ne": "≠ (différent)",
            "lt": "< (inférieur)",
            "le": "≤ (inf. ou égal)",
            "gt": "> (supérieur)",
            "ge": "≥ (sup. ou égal)"
        }
    },
    "mouse_move": {
        "group": "Souris",
        "label": "Déplacer la souris",
        "description": "Déplace le curseur de n pixels dans une direction, à partir de sa position actuelle.",
        "placeholder": "Exemple : 200 (pixels)",
        "examples": "0° = droite, 90° = haut, 180° = gauche, 270° (ou -90°) = bas. « Angle personnalisé » accepte n'importe quel angle (ex : 45).",
        "needs_value": True,
        "timing_fields": ("angle", "move_duration"),
        "modes": True,
        "mode_labels": {
            "right": "→ Droite (0°)",
            "up": "↑ Haut (90°)",
            "left": "← Gauche (180°)",
            "down": "↓ Bas (270°)",
            "angle": "Angle personnalisé"
        }
    },
    "mouse_move_game": {
        "group": "Souris",
        "label": "Déplacer la souris (jeu)",
        "description": "Envoie un mouvement relatif, utile pour déplacer la caméra dans un jeu qui capture la souris. Certains jeux peuvent ignorer les mouvements synthétiques.",
        "placeholder": "Exemple : 200 (pixels relatifs)",
        "examples": "La sensibilité du jeu influence la distance ressentie. Si rien ne se passe, le jeu peut bloquer les entrées synthétiques.",
        "needs_value": True,
        "timing_fields": ("angle", "move_duration"),
        "modes": True,
        "mode_labels": {
            "right": "→ Droite (0°)",
            "up": "↑ Haut (90°)",
            "left": "← Gauche (180°)",
            "down": "↓ Bas (270°)",
            "angle": "Angle personnalisé"
        }
    },
    "mouse_goto": {
        "group": "Souris",
        "label": "Placer la souris à une position",
        "description": "Place le curseur à des coordonnées précises de l'écran, avec un glissement optionnel.",
        "placeholder": "x,y (ex : 1200,540)",
        "examples": "Clique sur « Choisir à l'écran » puis sur l'endroit voulu. Fonctionne avec plusieurs écrans.",
        "needs_value": True,
        "pick": "point",
        "timing_fields": ("move_duration",),
        "timing_hint": "Vide ou 0 = instantané."
    },
    "mouse_goto_window": {
        "group": "Souris",
        "label": "Déplacer dans une fenêtre",
        "description": "Place la souris à une position relative à une fenêtre trouvée par une partie de son titre.",
        "placeholder": "Titre|x,y ou Titre|50%,50%",
        "examples": "Exemple : Minecraft|640,360. Les pourcentages sont relatifs à la taille de la fenêtre.",
        "needs_value": True,
        "timing_fields": ("move_duration",)
    },
    "key_down": {
        "group": "Clavier",
        "label": "Touche enfoncée (sans relâcher)",
        "description": "Enfonce une touche et la garde enfoncée jusqu'à une étape « Touche relâchée » (ou la fin de la macro).",
        "placeholder": "Une touche (ex : a, shift, f5)",
        "examples": "Créé automatiquement par l'enregistrement précis. La touche est toujours relâchée à l'arrêt de la macro.",
        "needs_value": True
    },
    "key_up": {
        "group": "Clavier",
        "label": "Touche relâchée",
        "description": "Relâche une touche enfoncée par une étape « Touche enfoncée ».",
        "placeholder": "Une touche (ex : a, shift, f5)",
        "examples": "Créé automatiquement par l'enregistrement précis.",
        "needs_value": True
    },
    "mouse_down": {
        "group": "Souris",
        "label": "Bouton de souris enfoncé",
        "description": "Enfonce un bouton de la souris sans le relâcher (jusqu'à « Bouton de souris relâché » ou la fin de la macro).",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Créé automatiquement par l'enregistrement précis, avec les étapes « Position de la souris ».",
        "needs_value": False,
        "modes": True,
        "mode_labels": {"left": "Bouton gauche", "right": "Bouton droit", "middle": "Clic molette"}
    },
    "mouse_up": {
        "group": "Souris",
        "label": "Bouton de souris relâché",
        "description": "Relâche un bouton de la souris enfoncé par une étape « Bouton de souris enfoncé ».",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Créé automatiquement par l'enregistrement précis.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {"left": "Bouton gauche", "right": "Bouton droit", "middle": "Clic molette"}
    },
    "mouse_drag": {
        "group": "Souris",
        "label": "Glisser-déposer",
        "description": "Appuie sur un bouton de la souris à un point, glisse jusqu'à un autre point puis relâche.",
        "placeholder": "x1,y1 > x2,y2 (ex : 400,300 > 900,300)",
        "examples": "Déplacer une fenêtre, un fichier ou un curseur. Le mode « Enregistrer des actions » crée ces étapes tout seul quand tu glisses la souris.",
        "needs_value": True,
        "timing_fields": ("move_duration",),
        "timing_hint": "Vide = 150 ms minimum (un glissement trop brusque est ignoré).",
        "modes": True,
        "mode_labels": {
            "left": "Bouton gauche",
            "right": "Bouton droit",
            "middle": "Clic molette"
        }
    },
    "mouse_scroll": {
        "group": "Souris",
        "label": "Molette de la souris",
        "description": "Fait défiler la page active vers le haut ou vers le bas.",
        "placeholder": "Nombre de crans (ex : 3)",
        "examples": "1 cran = environ 3 lignes. Vide = 3 crans.",
        "needs_value": True,
        "optional_value": True,
        "modes": True,
        "mode_labels": {
            "down": "↓ Vers le bas",
            "up": "↑ Vers le haut"
        }
    },
    "focus_window": {
        "group": "Fenêtres",
        "label": "Activer une fenêtre",
        "description": "Met au premier plan la fenêtre dont le titre contient le texte indiqué (la restaure si elle est réduite).",
        "placeholder": "Partie du titre (ex : Chrome)",
        "examples": "Utile avant « Écrire du texte » ou un raccourci pour viser la bonne application.",
        "needs_value": True
    },
    "powershell_command": {
        "group": "Programmes",
        "label": "Exécuter une commande PowerShell",
        "description": "Exécute une commande PowerShell (sans fenêtre) : copier des fichiers, changer un réglage, lancer un script .ps1…",
        "placeholder": "Exemple : Get-Process | Out-File C:\\liste.txt",
        "examples": "« Attendre la fin » bloque la suite de la macro jusqu'à ce que la commande termine (30 s max par défaut).",
        "needs_value": True,
        "timeout": True,
        "modes": True,
        "mode_labels": {"async": "Lancer sans attendre", "wait": "Attendre la fin"}
    },
    "dark_mode": {
        "group": "Windows",
        "label": "Thème clair / sombre",
        "description": "Change le thème Windows (applications et système).",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Choisis Basculer pour passer de l'un à l'autre avec le même bouton.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {"toggle": "Basculer", "dark": "Sombre", "light": "Clair"}
    },
    "empty_recycle_bin": {
        "group": "Windows",
        "label": "Vider la corbeille",
        "description": "Vide la corbeille Windows sans confirmation : les fichiers sont définitivement supprimés.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Ajoute une étape « Afficher un message » avant pour demander confirmation.",
        "needs_value": False
    },
    "screen_off": {
        "group": "Windows",
        "label": "Éteindre les écrans",
        "description": "Éteint les écrans sans mettre l'ordinateur en veille (un mouvement de souris les rallume).",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Pratique pour une écoute de musique ou un téléchargement de nuit.",
        "needs_value": False
    },
    "play_sound": {
        "group": "Médias",
        "label": "Jouer un son",
        "description": "Joue un fichier .wav, ou le bip système si le champ est vide : pratique pour être prévenu à la fin d'une macro.",
        "placeholder": "Fichier .wav (vide = bip système)",
        "examples": "Place-le à la fin d'une longue séquence (détection, téléchargement…).",
        "needs_value": True,
        "optional_value": True,
        "browse": "audio"
    },
    "mouse_hold": {
        "group": "Souris",
        "label": "Maintenir un clic (bascule)",
        "description": "Maintient un bouton de la souris enfoncé jusqu'à ce que tu réappuies sur le bouton, ou jusqu'à la durée choisie.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Lance-le avec son raccourci clavier. Le clic ne part que lorsque le curseur est hors de cette appli.",
        "needs_value": False,
        "toggle_action": True,
        "timing_fields": ("start_delay", "duration"),
        "modes": True,
        "mode_labels": {
            "left": "Clic gauche",
            "right": "Clic droit",
            "middle": "Clic molette"
        }
    },
    "auto_click": {
        "group": "Souris",
        "label": "Clic automatique (bascule)",
        "description": "Clique en boucle à intervalle régulier jusqu'à ce que tu réappuies sur le bouton, ou jusqu'à la durée choisie.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Intervalle minimum : 10 ms. Les clics ne partent pas quand le curseur est sur cette appli, pour pouvoir l'arrêter.",
        "needs_value": False,
        "toggle_action": True,
        "timing_fields": ("start_delay", "interval", "duration"),
        "timing_hint": "Durée du clic : après ce temps, la macro passe à l'étape suivante. Vide ou 0 = sans limite.",
        "modes": True,
        "mode_labels": {
            "left": "Clic gauche",
            "right": "Clic droit",
            "middle": "Clic molette"
        }
    },
    "message": {
        "group": "Productivité",
        "label": "Afficher un message",
        "description": "Affiche une fenêtre de message au premier plan (la macro attend le clic sur OK).",
        "placeholder": "Exemple : Sauvegarde terminée",
        "examples": "Pratique pour faire une pause ou prévenir à la fin d'une longue macro.",
        "needs_value": True
    },
    "power": {
        "group": "Windows",
        "label": "Alimentation (veille, arrêt…)",
        "description": "Met en veille, redémarre, éteint ou ferme la session, après confirmation.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Une confirmation Oui / Non s'affiche toujours avant l'action.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "sleep": "Veille",
            "restart": "Redémarrer",
            "shutdown": "Éteindre",
            "logoff": "Fermer la session"
        }
    },
    "microphone": {
        "group": "Audio",
        "label": "Microphones",
        "description": "Bascule les entrées microphone détectées par Windows.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Peut nécessiter les droits administrateur.",
        "needs_value": False,
        "unique": True,
        "modes": True
    },
    "system_volume": {
        "group": "Audio",
        "label": "Volume système",
        "description": "Modifie le volume principal de Windows ou coupe / rétablit le son.",
        "placeholder": "Exemple : 5 (pour 5 %)",
        "examples": "Choisis Augmenter, Diminuer ou Mettre à, puis indique un pourcentage.",
        "needs_value": True,
        "value_modes": ("up", "down", "set"),
        "modes": True,
        "mode_labels": {
            "up": "Augmenter",
            "down": "Diminuer",
            "set": "Mettre à",
            "mute_toggle": "Couper / rétablir le son (bascule)",
            "mute_on": "Couper le son",
            "mute_off": "Rétablir le son"
        }
    },
    "lock_windows": {
        "group": "Windows",
        "label": "Verrouiller Windows",
        "description": "Verrouille immédiatement la session Windows.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Pratique pour quitter rapidement son poste.",
        "needs_value": False
    },
    "open_location": {
        "group": "Programmes",
        "label": "Ouvrir un emplacement",
        "description": "Ouvre un dossier ou un emplacement Windows.",
        "placeholder": "Exemple : C:\\Users\\Toi\\Projets",
        "examples": "Choisis Dossier (puis « Parcourir… »), Documents ou Téléchargements.",
        "needs_value": True,
        "browse": "folder",
        "modes": True,
        "mode_labels": {
            "folder": "Dossier",
            "documents": "Documents",
            "downloads": "Téléchargements",
            "recycle_bin": "Corbeille"
        },
        "value_modes": ["folder"]
    },
    "screenshot": {
        "group": "Productivité",
        "label": "Faire une capture d'écran",
        "description": "Enregistre une capture totale ou partielle dans un fichier image.",
        "placeholder": "Dossier ou fichier, ex : C:\\Captures",
        "examples": "Choisis un dossier (le fichier est nommé automatiquement) ou un nom de fichier complet. {date} dans le nom est remplacé par la date et l'heure.",
        "needs_value": True,
        "browse": "folder",
        "modes": True,
        "mode_labels": {
            "full": "Totale",
            "region": "Partielle"
        }
    },
    "windows_tool": {
        "group": "Windows",
        "label": "Ouvrir un outil Windows",
        "description": "Ouvre un outil ou une page système Windows.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Gestionnaire des tâches, Paramètres, Windows Update, Panneau de configuration, Gestionnaire de périphériques, Services…",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "task_manager": "Gestionnaire des tâches",
            "settings": "Paramètres",
            "update": "Windows Update",
            "control_panel": "Panneau de configuration",
            "device_manager": "Gestionnaire de périphériques",
            "disk_cleanup": "Nettoyage de disque",
            "services": "Services",
            "event_viewer": "Observateur d'événements",
            "resource_monitor": "Moniteur de ressources",
            "sound": "Réglages du son",
            "apps": "Applications installées"
        }
    },
    "screen_record": {
        "group": "Productivité",
        "label": "Enregistrer l'écran (vidéo)",
        "description": "Enregistre une vidéo MP4 de l'écran (sans le son), totale ou partielle, jusqu'à la durée choisie ou jusqu'à ce que tu réappuies sur le bouton.",
        "placeholder": "Dossier ou fichier, ex : C:\\Vidéos",
        "examples": "Choisis un dossier (la vidéo est nommée automatiquement) ou un nom de fichier .mp4. {date} dans le nom est remplacé par la date et l'heure.",
        "needs_value": True,
        "browse": "folder",
        "toggle_action": True,
        "timing_fields": ("duration",),
        "timing_hint": "Vide ou 0 = jusqu'à ce que tu réappuies sur le bouton (ou le raccourci d'arrêt). 15 images par seconde.",
        "modes": True,
        "mode_labels": {
            "full": "Totale",
            "region": "Partielle"
        }
    },
    "clean_temp": {
        "group": "Windows",
        "label": "Vider les fichiers temporaires",
        "description": "Supprime le contenu du dossier temporaire (%TEMP%). Les fichiers en cours d'utilisation sont ignorés.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "« Utilisateur et Windows » vide aussi C:\\Windows\\Temp : lance l'appli en administrateur pour qu'il soit vidé entièrement.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "user": "Utilisateur",
            "all": "Utilisateur et Windows"
        }
    },
    "defender": {
        "group": "Windows",
        "label": "Windows Defender (antivirus)",
        "description": "Lance une analyse antivirus ou une mise à jour en arrière-plan ; une notification donne le résultat à la fin.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "L'analyse rapide prend quelques minutes, l'analyse complète peut durer plus d'une heure.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "quick": "Analyse rapide",
            "full": "Analyse complète",
            "update": "Mettre à jour les définitions",
            "open": "Ouvrir Sécurité Windows"
        }
    },
    "system_info": {
        "group": "Windows",
        "label": "Informations de l'ordinateur",
        "description": "Affiche ou copie un résumé : Windows, processeur, carte graphique, mémoire, disques, durée d'allumage, adresse IP, batterie.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "« Détaillées » ouvre l'outil Informations système de Windows.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "show": "Afficher",
            "copy": "Copier",
            "open": "Détaillées (msinfo32)"
        }
    },
    "network": {
        "group": "Windows",
        "label": "Réseau (DNS, adresse IP)",
        "description": "Vide le cache DNS, renouvelle l'adresse IP ou ouvre les paramètres réseau.",
        "placeholder": "Aucune saisie nécessaire",
        "examples": "Vider le cache DNS règle souvent un site qui ne s'ouvre plus après un changement de serveur.",
        "needs_value": False,
        "modes": True,
        "mode_labels": {
            "flush_dns": "Vider le cache DNS",
            "renew_ip": "Renouveler l'adresse IP",
            "settings": "Paramètres réseau"
        }
    }
}


# (label, width, hint) of the extra fields shown under the value
FIELD_DEFINITIONS = {
    "angle": ("Angle (°)", 80, "ex : 45"),
    "move_duration": ("Durée", 110, "—"),
    "start_delay": ("Début après", 95, "—"),
    "variable": ("Variable", 110, "n"),
    "max_jumps": ("Répéter au plus", 110, "illimité"),
    "target": ("Alors étape n°", 80, "ex : 6"),
    "else_target": ("Sinon étape n°", 80, "suite"),
    "interval": ("Toutes les", 95, "—"),
    "duration": ("Durée", 110, "—"),
    "key_delay": ("Délai entre touches", 110, "—"),
    "similarity": ("Ressemblance min. (%)", 80, "60"),
}


def action_types():
    return list(ACTION_DEFINITIONS)


def action_labels(types=None, include_groups=False):
    selected_types = types if types is not None else ACTION_DEFINITIONS

    def sort_key(action_type):
        definition = ACTION_DEFINITIONS[action_type]
        group = unicodedata.normalize(
            "NFKD", definition.get("group", "Autres")
        ).encode("ascii", "ignore").decode().lower()
        label = unicodedata.normalize(
            "NFKD", definition["label"]
        ).encode("ascii", "ignore").decode().lower()
        return group, label

    return [
        action_label(action_type, include_groups=include_groups)
        for action_type in sorted(selected_types, key=sort_key)
    ]


def action_groups(types=None):
    selected_types = types if types is not None else ACTION_DEFINITIONS
    return sorted(
        {
            ACTION_DEFINITIONS[action_type].get("group", "Autres")
            for action_type in selected_types
        },
        key=lambda group: unicodedata.normalize(
            "NFKD", group
        ).encode("ascii", "ignore").decode().lower()
    )


def action_types_in_group(group, types=None):
    selected_types = types if types is not None else ACTION_DEFINITIONS
    return [
        action_type
        for action_type in selected_types
        if ACTION_DEFINITIONS[action_type].get("group", "Autres") == group
    ]


def available_action_types(used_types, current_type=None):
    return [
        action_type
        for action_type, definition in ACTION_DEFINITIONS.items()
        if (
            action_type == current_type
            or not definition.get("unique", False)
            or action_type not in used_types
        )
    ]


_MUTE_MODES = {"toggle": "mute_toggle", "disable": "mute_on", "enable": "mute_off"}


def upgrade_action(step):
    """Converts an old merged action to its new form, in place (idempotent).
    media_play_pause / media_track -> media ; window_snap / screen_next -> active_window ;
    mute_system_audio -> system_volume ; clear_clipboard -> copy_text (empty) ; wait_random -> wait.
    Accepts a button or a step (dict); returns the same dict."""
    if not isinstance(step, dict):
        return step
    kind = step.get("action_type")
    if kind == "media_play_pause":
        step.update(action_type="media", mode="play_pause")
    elif kind == "media_track":
        step.update(action_type="media", mode="previous" if step.get("mode") == "previous" else "next")
    elif kind == "window_snap":
        step.update(action_type="active_window", mode="snap_" + str(step.get("mode") or "left"))
    elif kind == "screen_next":
        step.update(action_type="active_window", mode="next_screen")
    elif kind == "mute_system_audio":
        step.update(action_type="system_volume", mode=_MUTE_MODES.get(step.get("mode"), "mute_toggle"),
                    action="")
    elif kind == "clear_clipboard":
        step.update(action_type="copy_text", action="")
    elif kind == "wait_random":
        step["action_type"] = "wait"
    return step


def action_label(action_type, include_groups=False):
    definition = ACTION_DEFINITIONS.get(action_type, ACTION_DEFINITIONS["program"])
    if include_groups:
        return f"[{definition.get('group', 'Autres')}] {definition['label']}"
    return definition["label"]


def action_type_from_label(label):
    legacy_labels = {
        "Activer / désactiver le Bluetooth": "bluetooth",
        "Activer / désactiver les microphones": "microphone",
        "Piste suivante": "media",
        "Piste précédente": "media",
        "Lecture / pause": "media",
        "Changer de piste": "media",
        "Couper le son système": "system_volume",
        "Ancrer la fenêtre active": "active_window",
        "Déplacer la fenêtre vers l’écran suivant": "active_window",
        "Vider le presse-papiers": "copy_text",
        "Attendre un temps aléatoire": "wait",
        "Bluetooth": "bluetooth",
        "Microphones": "microphone"
    }
    if label in legacy_labels:
        return legacy_labels[label]
    if label.startswith("[") and "] " in label:
        label = label.split("] ", 1)[1]
    if label in legacy_labels:
        return legacy_labels[label]
    for action_type, definition in ACTION_DEFINITIONS.items():
        if action_label(action_type) == label:
            return action_type
    return "program"


def action_definition(action_type):
    return ACTION_DEFINITIONS.get(action_type, ACTION_DEFINITIONS["program"])


def action_has_modes(action_type):
    return bool(action_definition(action_type).get("modes", False))


def action_needs_value(action_type, mode=None):
    definition = action_definition(action_type)
    value_modes = definition.get("value_modes")
    if value_modes is not None:
        return mode in value_modes
    return bool(definition.get("needs_value", False))


def action_value_optional(action_type):
    return bool(action_definition(action_type).get("optional_value", False))
