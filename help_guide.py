"""Built-in user guide (French / English): window with table of contents and search.

The content is pure data (SECTIONS): a list of sections (title, blocks). A block is (type, text)
with type = "h" (subtitle), "p" (paragraph), "b" (bullet) or "k" (code). The section listing the
available actions is generated from the catalog, so it is always up to date."""
import customtkinter as ctk

import i18n
from action_catalog import ACTION_DEFINITIONS

SECTIONS = {
    "fr": [
        ("Prise en main", [
            ("p", "StreamDeck Emkytods est un tableau de boutons programmables : un clic lance une séquence d'actions (ouvrir un programme, taper un texte, régler le volume, cliquer à l'écran…)."),
            ("h", "Créer un premier bouton"),
            ("b", "Clique sur un emplacement vide (ou « ＋ Nouveau bouton »)."),
            ("b", "Choisis le type en haut : Bouton d'actions, Dossier, Molette ou Curseur."),
            ("b", "Donne un nom, choisis une couleur, puis ajoute des étapes à la séquence."),
            ("b", "Enregistre : le bouton apparaît dans la grille. Un clic l'exécute."),
            ("h", "Les gestes de base"),
            ("b", "Clic : exécuter. Clic droit : menu (modifier, copier, archiver, supprimer…)."),
            ("b", "Glisser un bouton sur un autre emplacement : le déplacer (ou échanger). Curseur : glisser depuis la carte (hors de la barre). Molette : glisser depuis son nom ou un coin (ou Maj + glisser)."),
            ("b", "Ctrl + molette de la souris : zoom. Échap ou Alt + ←  : sortir d'un dossier. F11 : plein écran."),
            ("b", "« ■ Arrêter la macro » interrompt immédiatement la séquence en cours."),
        ]),
        ("Types de boutons", [
            ("h", "Bouton d'actions"),
            ("p", "Une séquence d'étapes exécutée dans l'ordre, avec raccourci clavier et déclencheurs automatiques facultatifs. Une ou plusieurs étapes : la même interface compacte permet de les afficher, modifier et réorganiser."),
            ("h", "Dossier"),
            ("p", "Contient d'autres boutons. Il peut être protégé par un mot de passe. « Importer un dossier » ajoute les fichiers d'un dossier Windows comme boutons."),
            ("h", "Molette  (cadran)"),
            ("p", "Un vrai cadran : tourne-le avec la molette de la souris ou en le faisant glisser en rond. Modes : volume système, luminosité de l'écran (portables), piste suivante / précédente, changement de profil. Le « Pas » règle l'effet d'un cran. Un clic lance la séquence du bouton (ex : couper le son)."),
            ("h", "Curseur"),
            ("p", "Une glissière de 0 à 100 % pour le volume ou la luminosité, épaisse pour le doigt sur un écran tactile. Pas de séquence : on règle directement."),
        ]),
        ("Actions disponibles", []),   # generated
        ("Séquences, blocs et détection", [
            ("p", "Dans l'éditeur, la séquence s'affiche en liste compacte (un tableau) avec, dessous, le détail de l'étape choisie. L'interrupteur Liste / Cartes en haut à droite permet de revenir à l'ancienne vue en cartes."),
            ("h", "Barre d'outils de la liste"),
            ("b", "Dupliquer, Couper, Copier, Coller : agissent sur toute la sélection (Maj / Ctrl + clic) et entre boutons différents."),
            ("b", "Annuler : revient en arrière (jusqu'à 40 opérations). Raccourcis : Suppr, Ctrl + C / X / V / D / Z."),
            ("b", "Outils : simplifier les déplacements de souris, changer la vitesse de toutes les pauses, fusionner les pauses, ouvrir le grand tableau."),
            ("h", "Blocs"),
            ("b", "Répéter N fois, Tant que, Si / Sinon, Arrêter la boucle : chaque bloc se termine par « Fin du bloc » ; l'indentation montre l'imbrication."),
            ("b", "« Et » / « Ou » placés juste sous un « Si » ou un « Tant que » combinent plusieurs conditions (boutons « ＋ Et… » / « ＋ Ou… » de la carte). « Et » passe avant « Ou » : A et B ou C = (A et B) ou C."),
            ("b", "Une ligne orange avec ⚠ est invalide : sélectionne-la pour voir le message."),
            ("h", "Détection"),
            ("p", "« Attendre » une image, un texte, une couleur, une fenêtre, un programme ou un son avant de continuer, ou s'en servir comme condition d'un bloc Si / Tant que."),
            ("h", "Choisir une action et régler une durée"),
            ("b", "Cliquer sur le nom d'une action ouvre UNE fenêtre qui les regroupe toutes par catégorie ; la recherche filtre instantanément (nom, description, mot-clé). Entrée choisit la première."),
            ("b", "Toutes les durées (attente, délais avant / après, durée d'un déplacement, intervalle…) se saisissent avec un nombre et un menu d'unités : ms, s, min ou h. Plus de doute sur l'unité."),
            ("b", "« Attendre » accepte un second champ « à » : l'attente dure alors un temps aléatoire entre les deux valeurs."),
        ]),
        ("Variables et jetons", [
            ("h", "Dans les textes des actions"),
            ("k", "{date}  {heure}  {date_heure}  {date_iso}  {presse-papiers}  {var:nom}"),
            ("h", "Dans le NOM d'un bouton (affichage en direct, mis à jour chaque seconde)"),
            ("k", "{heure}  {heure_s}  {date}  {jour}  {mois}  {cpu}  {ram}  {batterie}  {var:g_score}"),
            ("p", "Exemple : un bouton nommé « {jour}\\n{heure} » devient une horloge."),
            ("h", "Variables"),
            ("b", "Une variable ordinaire (n, essais…) vit le temps d'une exécution."),
            ("b", "Une variable globale (nom commençant par g_) est partagée entre toutes les macros et conservée après un redémarrage. Paramètres > Variables globales : liste, export et import JSON."),
        ]),
        ("Déclencheurs automatiques", [
            ("p", "Un bouton peut se lancer tout seul : chaque jour à une heure, une seule fois, toutes les N minutes, au démarrage, quand un programme se lance, quand une fenêtre s'ouvre, quand un son est joué, quand un texte apparaît à l'écran, ou quand le presse-papiers change (avec filtre facultatif)."),
            ("p", "Les déclencheurs ne tournent que lorsque l'application est ouverte. Désactive-les un par un depuis l'éditeur du bouton."),
        ]),
        ("Enregistrer et éditer (TAS)", [
            ("h", "Enregistrer"),
            ("b", "Dans l’éditeur d’un bouton : « ⏺ Enregistrer des actions », puis configure les options et appuie sur « Démarrer l’enregistrement ». F9 ou « Arrêter » termine la capture."),
            ("b", "Mode normal : clics, double-clics, glisser-déposer, texte tapé et raccourcis, avec les pauses significatives."),
            ("b", "Case « Mouvements de souris » : ajoute les déplacements (regroupés en étapes « Placer la souris »)."),
            ("b", "Case « Précis (tout, au pixel près) » : chaque déplacement, chaque appui / relâchement de touche ou de bouton, avec les pauses à la milliseconde. La Tolérance (px) ignore les micro-déplacements."),
            ("h", "Retoucher"),
            ("b", "Utilise la liste compacte du bouton d'actions ; « Outils > Ouvrir en grand » affiche un tableau plein écran pour des milliers de lignes."),
            ("b", "« Simplifier les déplacements » réduit le nombre d'étapes sans changer la durée totale ; « Vitesse des pauses » accélère ou ralentit tout."),
            ("b", "Ajoute des « Commentaire / repère » pour nommer les passages, et « Attendre N images » (ex : 3@60) pour caler au frame près."),
            ("p", "Les touches ou boutons restés enfoncés sont toujours relâchés à l'arrêt de la macro."),
        ]),
        ("Petit écran / Raspberry Pi", [
            ("p", "Sur une fenêtre étroite ou basse résolution, l’application peut basculer automatiquement en mode compact pour garder les commandes accessibles (Paramètres > Mode petit écran : Automatique / Activé / Désactivé)."),
            ("b", "Le menu latéral devient une fine barre d'icônes : ≡ ouvre le menu complet par-dessus la grille, ＋ nouveau bouton, 📁 nouveau dossier, ⚙ paramètres, ? aide, ⛶ plein écran, ■ arrêter."),
            ("b", "L'en-tête est réduit et les boutons occupent tout l'espace disponible."),
            ("b", "Les fenêtres d'édition sont ajustées à l'écran et défilent."),
            ("b", "Paramètres > « Démarrer en plein écran » pour un usage en borne ; F11 bascule à tout moment."),
        ]),
        ("Profils, archives et sauvegarde", [
            ("b", "Profils : plusieurs grilles complètes (Bureau, Jeux, Montage…) ; « Gérer les profils » pour créer, renommer, copier ou exporter."),
            ("b", "Archives : les boutons supprimés restent récupérables."),
            ("b", "Thème : Paramètres > Thème (Sombre, Clair (bêta), Comme Windows). Langue : Paramètres > Langue."),
            ("b", "Annuler / rétablir (↶ ↷) dans l'en-tête annulent les modifications de la grille."),
        ]),
        ("Apparence et fond d'écran", [
            ("b", "Paramètres > Thème : Sombre, Clair (bêta) ou Comme Windows."),
            ("b", "Paramètres > « Fond d'écran de la grille… » : couleur unie, dégradé (avec préréglages Rouge, Rose, Vert…), dégradé qui change de couleur au fil du temps, image, GIF animé ou courte vidéo. Il apparaît entre les boutons."),
            ("b", "Pour une image, un GIF ou une vidéo : Remplir (recadre), Ajuster (bandes de couleur), Étirer, Mosaïque (répète) ou Centrer ; « Assombrir » garde les boutons lisibles ; la boucle est facultative."),
            ("b", "GIF et vidéo sont réduits automatiquement (480 px, 150 images maximum) pour rester fluides sur un Raspberry Pi. La vidéo demande opencv-python."),
            ("b", "Aperçu en direct ; « Annuler » remet l'ancien fond, « Enregistrer » le garde."),
        ]),
        ("Dépannage", [
            ("b", "Une action ne se lance pas : ouvre « ▤ Journal » pour lire le message d'erreur exact."),
            ("b", "Un raccourci global ne répond pas : un autre programme l'utilise peut-être ; essaie une autre combinaison."),
            ("b", "La détection d'image ou de texte échoue : vérifie la zone, la précision, l'échelle d'affichage de Windows et, pour le texte, l'installation de Tesseract."),
            ("b", "Luminosité sans effet : seuls les écrans intégrés (portables) l'acceptent."),
            ("b", "Une touche reste enfoncée : « ■ Arrêter la macro » relâche tout."),
        ]),
    ],
    "en": [
        ("Getting started", [
            ("p", "StreamDeck Emkytods is a board of programmable buttons: one click runs a sequence of actions (open a program, type text, set the volume, click on screen…)."),
            ("h", "Create a first button"),
            ("b", "Click an empty slot (or “＋ New button”)."),
            ("b", "Pick the type at the top: Action button, Folder, Knob or Slider."),
            ("b", "Give it a name, pick a color, then add steps to the sequence."),
            ("b", "Save: the button appears in the grid. One click runs it."),
            ("h", "Basic gestures"),
            ("b", "Click: run. Right-click: menu (edit, copy, archive, delete…)."),
            ("b", "Drag a button onto another slot to move (or swap) it. Slider: drag from the card (outside the bar). Knob: drag from its name or a corner (or Shift + drag)."),
            ("b", "Ctrl + mouse wheel: zoom. Esc or Alt + ←: leave a folder. F11: full screen."),
            ("b", "“■ Stop macro” immediately interrupts the running sequence."),
        ]),
        ("Button types", [
            ("h", "Action button"),
            ("p", "The classic type: a sequence of steps run in order, with an optional keyboard shortcut and automatic triggers."),
            ("h", "Folder"),
            ("p", "Holds other buttons. It can be password-protected. “Import a folder” adds the files of a Windows folder as buttons."),
            ("h", "Knob (dial)"),
            ("p", "A real dial: turn it with the mouse wheel or by dragging in circles. Modes: system volume, screen brightness (laptops), next / previous track, switch profile. “Step” sets the effect of one notch. A click runs the button's sequence (e.g. mute)."),
            ("h", "Slider"),
            ("p", "A 0-100% slider for volume or brightness, thick enough for a finger on a touch screen. No sequence: you adjust directly."),
        ]),
        ("Available actions", []),   # generated
        ("Sequences, blocks and detection", [
            ("p", "In the editor, the sequence is shown as a compact list (a table) with the details of the selected step below. The List / Cards switch at the top right brings back the old card view."),
            ("h", "List toolbar"),
            ("b", "Duplicate, Cut, Copy, Paste: work on the whole selection (Shift / Ctrl + click) and between different buttons."),
            ("b", "Undo: goes back (up to 40 operations). Shortcuts: Del, Ctrl + C / X / V / D / Z."),
            ("b", "Tools: simplify mouse movements, change the speed of all pauses, merge pauses, open the big table."),
            ("h", "Blocks"),
            ("b", "Repeat N times, While, If / Else, Break: each block ends with “End of block”; indentation shows nesting."),
            ("b", "“And” / “Or” placed right under an “If” or a “While” combine several conditions (“＋ And…” / “＋ Or…” buttons on the card). “And” comes before “Or”: A and B or C = (A and B) or C."),
            ("b", "An orange row with ⚠ is invalid: select it to read the message."),
            ("h", "Detection"),
            ("p", "“Wait” for an image, text, color, window, program or sound before continuing, or use it as the condition of an If / While block."),
            ("h", "Choosing an action and setting a duration"),
            ("b", "Clicking an action name opens ONE window that groups them all by category; search filters instantly (name, description, keyword). Enter picks the first match."),
            ("b", "All durations (wait, delays before / after, movement duration, interval…) are entered as a number plus a unit menu: ms, s, min or h. No more doubt about the unit."),
            ("b", "“Wait” accepts a second “to” field: the wait then lasts a random time between the two values."),
        ]),
        ("Variables and tokens", [
            ("h", "In action texts"),
            ("k", "{date}  {heure}  {date_heure}  {date_iso}  {presse-papiers}  {var:name}"),
            ("h", "In a button NAME (live display, refreshed every second)"),
            ("k", "{heure}  {heure_s}  {date}  {jour}  {mois}  {cpu}  {ram}  {batterie}  {var:g_score}"),
            ("p", "Example: a button named “{jour}\\n{heure}” becomes a clock. (Tokens keep their French names; {jour} = weekday, {mois} = month, {batterie} = battery, {presse-papiers} = clipboard.)"),
            ("h", "Variables"),
            ("b", "A regular variable (n, tries…) lives for one run."),
            ("b", "A global variable (name starting with g_) is shared by all macros and kept after a restart. Settings > Global variables: list, JSON export and import."),
        ]),
        ("Automatic triggers", [
            ("p", "A button can run by itself: every day at a time, once, every N minutes, at startup, when a program starts, when a window opens, when a sound plays, when text appears on screen, or when the clipboard changes (with an optional filter)."),
            ("p", "Triggers only run while the application is open. Disable them one by one from the button editor."),
        ]),
        ("Recording and editing (TAS)", [
            ("h", "Record"),
            ("b", "In a button editor: “⏺ Record actions”, configure the options, then press “Start recording”. F9 or “Stop” ends the capture."),
            ("b", "Normal mode: clicks, double clicks, drag and drop, typed text and shortcuts, with the meaningful pauses."),
            ("b", "“Mouse movements” box: adds movements (grouped into “Place the mouse” steps)."),
            ("b", "“Precise (everything, pixel-perfect)” box: every movement, every key / button press and release, with millisecond pauses. Tolerance (px) ignores tiny movements."),
            ("h", "Edit"),
            ("b", "Use the compact action-step list; “Tools > Open full size” shows a full-screen table for thousands of rows."),
            ("b", "“Simplify movements” reduces the number of steps without changing the total duration; “Pause speed” speeds up or slows everything down."),
            ("b", "Add “Comment / marker” steps to name passages, and “Wait N frames” (e.g. 3@60) to time things frame by frame."),
            ("p", "Keys or buttons left pressed are always released when the macro stops."),
        ]),
        ("Small screen / Raspberry Pi", [
            ("p", "In a narrow window or at low resolution, the app can switch automatically to compact mode so controls remain accessible (Settings > Small-screen mode: Automatic / On / Off)."),
            ("b", "The side menu becomes a thin icon bar: ≡ opens the full menu over the grid, ＋ new button, 📁 new folder, ⚙ settings, ? help, ⛶ full screen, ■ stop."),
            ("b", "The header is reduced and the buttons use all the available space."),
            ("b", "Edit windows fit the screen and scroll."),
            ("b", "Settings > “Start in full screen” for kiosk use; F11 toggles at any time."),
        ]),
        ("Profiles, archive and backup", [
            ("b", "Profiles: several complete grids (Desktop, Games, Editing…); “Manage profiles” to create, rename, copy or export."),
            ("b", "Archive: deleted buttons stay recoverable."),
            ("b", "Theme: Settings > Theme (Dark, Light (beta), Same as Windows). Language: Settings > Language."),
            ("b", "Undo / redo (↶ ↷) in the header revert changes to the grid."),
        ]),
        ("Appearance and wallpaper", [
            ("b", "Settings > Theme: Dark, Light (beta) or Same as Windows."),
            ("b", "Settings > “Grid wallpaper…”: solid color, gradient (with Red, Pink, Green… presets), a gradient that changes color over time, an image, an animated GIF or a short video. It shows between the buttons."),
            ("b", "For an image, GIF or video: Fill (crop), Fit (color bars), Stretch, Tile (repeat) or Center; “Darken” keeps the buttons readable; looping is optional."),
            ("b", "GIFs and videos are reduced automatically (480 px, 150 frames max) to stay smooth on a Raspberry Pi. Video needs opencv-python."),
            ("b", "Live preview; “Cancel” restores the old background, “Save” keeps it."),
        ]),
        ("Troubleshooting", [
            ("b", "An action does not run: open “▤ Log” to read the exact error message."),
            ("b", "A global shortcut does not respond: another program may use it; try another combination."),
            ("b", "Image or text detection fails: check the region, the precision, the Windows display scaling and, for text, the Tesseract installation."),
            ("b", "Brightness has no effect: only built-in screens (laptops) accept it."),
            ("b", "A key stays pressed: “■ Stop macro” releases everything."),
        ]),
    ],
}


def action_blocks(language):
    """ "Available actions" section generated from the catalog (translated if the language is English)."""
    translate = i18n.tr if language == "en" else (lambda text: text)
    blocks, group = [], None
    for key, definition in ACTION_DEFINITIONS.items():
        if definition.get("group") != group:
            group = definition.get("group")
            blocks.append(("h", translate(group or "")))
        label = translate(definition.get("label", key))
        description = translate(definition.get("description", ""))
        blocks.append(("b", f"{label} — {description}" if description else label))
    return blocks


def build_sections(language):
    """[(title, blocks)] in the requested language ("fr" by default)."""
    language = language if language in SECTIONS else "fr"
    sections = []
    for title, blocks in SECTIONS[language]:
        sections.append((title, blocks or action_blocks(language)))
    return sections


def search_sections(sections, query):
    """Sections whose title or content contains `query` (case-insensitive)."""
    needle = (query or "").strip().casefold()
    if not needle:
        return list(range(len(sections)))
    return [
        number for number, (title, blocks) in enumerate(sections)
        if needle in title.casefold() or any(needle in text.casefold() for _kind, text in blocks)
    ]


class GuideWindow(ctk.CTkToplevel):
    """Guide window: contents on the left (on top on small screens), text on the right."""

    def __init__(self, parent, compact=False):
        super().__init__(parent)
        self.language = i18n.get_language()
        self.sections = build_sections(self.language)
        self.title(i18n.tr("Aide / guide"))
        self.geometry("980x680")
        self.minsize(460, 300)
        self.transient(parent)
        self.compact = compact
        self.current = 0
        self.visible = list(range(len(self.sections)))

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 4))
        self.search = ctk.CTkEntry(top, placeholder_text=i18n.tr("Rechercher dans le guide…"))
        self.search.pack(side="left", fill="x", expand=True)
        self.search.bind("<KeyRelease>", lambda _e: self.apply_search())
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        if compact:
            self.menu_var = ctk.StringVar(value=self.sections[0][0])
            self.menu = ctk.CTkOptionMenu(
                body, values=[title for title, _ in self.sections], variable=self.menu_var,
                command=self._menu_selected
            )
            self.menu.pack(fill="x", pady=(0, 6))
            self.nav = None
        else:
            self.nav = ctk.CTkScrollableFrame(body, width=230, fg_color="transparent")
            self.nav.pack(side="left", fill="y", padx=(0, 8))
            self.menu = None
        self.text = ctk.CTkTextbox(body, wrap="word", font=ctk.CTkFont(size=14))
        self.text.pack(side="left", fill="both", expand=True)
        widget = self.text._textbox
        light = ctk.get_appearance_mode() == "Light"
        widget.tag_configure("h", font=("Segoe UI", 15, "bold"), spacing1=12, spacing3=4,
                             foreground="#1D4ED8" if light else "#60A5FA")
        widget.tag_configure("title", font=("Segoe UI", 20, "bold"), spacing3=6)
        widget.tag_configure("b", lmargin1=16, lmargin2=30, spacing3=3)
        widget.tag_configure("k", font=("Consolas", 13), background="#E5E7EB" if light else "#1F2937",
                             foreground="#111827" if light else "#E5E7EB",
                             lmargin1=10, lmargin2=10, spacing1=4, spacing3=4)
        widget.tag_configure("hit", background="#FBBF24", foreground="#111827")
        self.nav_buttons = []
        self.rebuild_nav()
        self.show(0)
        self.after(150, lambda: self.winfo_exists() and self.lift())

    def rebuild_nav(self):
        if self.nav is None:
            self.menu.configure(values=[self.sections[n][0] for n in self.visible] or [""])
            return
        for button in self.nav_buttons:
            button.destroy()
        self.nav_buttons = []
        for number in self.visible:
            button = ctk.CTkButton(
                self.nav, text=self.sections[number][0], anchor="w", height=34,
                fg_color="transparent", hover_color=("#D1D5DB", "#374151"),
                text_color=("#111827", "#E5E7EB"), command=lambda n=number: self.show(n)
            )
            button.pack(fill="x", pady=1)
            self.nav_buttons.append(button)

    def _menu_selected(self, title):
        for number, (name, _blocks) in enumerate(self.sections):
            if name == title:
                self.show(number)
                return

    def apply_search(self):
        self.visible = search_sections(self.sections, self.search.get())
        self.rebuild_nav()
        if self.visible:
            self.show(self.visible[0] if self.current not in self.visible else self.current)
        else:
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert("1.0", i18n.tr("Aucun résultat."))
            self.text.configure(state="disabled")

    def show(self, number):
        self.current = number
        title, blocks = self.sections[number]
        if self.menu is not None:
            self.menu_var.set(title)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        widget = self.text._textbox
        widget.insert("end", title + "\n", "title")
        for kind, content in blocks:
            if kind == "b":
                widget.insert("end", "•  " + content + "\n", "b")
            elif kind == "k":
                widget.insert("end", content + "\n", "k")
            elif kind == "h":
                widget.insert("end", content + "\n", "h")
            else:
                widget.insert("end", content + "\n\n")
        needle = self.search.get().strip()
        if needle:
            start = "1.0"
            while True:
                found = widget.search(needle, start, stopindex="end", nocase=True)
                if not found:
                    break
                end = f"{found}+{len(needle)}c"
                widget.tag_add("hit", found, end)
                start = end
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)
