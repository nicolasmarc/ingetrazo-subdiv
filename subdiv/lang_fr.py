"""French for the SubD panel (see subdiv/lang.py). Keys: the English text
as written in the code, placeholders included."""

FR = {
    # -- tools ---------------------------------------------------------------------
    "Create": "Créer",
    "New box cage (size in {unit}), with its lower corner on the origin.":
        "Nouvelle cage en boîte (taille en {unit}), son coin inférieur sur l'origine.",
    "Size": "Taille",
    "Edit cage": "Modifier",
    "Move the selected point, edge or face along an axis.":
        "Déplace le point, l'arête ou la face sélectionnée le long d'un axe.",
    "Move by": "Déplacer de",
    "Crease": "Pli",
    "Keep the selected edge (or the edges of a face) sharp for N levels; 0 clears. A fraction (1.5, 0.5...) gives a softer edge, and a selected point becomes a corner. With nothing selected it applies to every edge; with several selected (Shift+click, or click an edge again for its contour) to all their edges. The value starts at the smoothing level, which keeps the edge crisp; a smaller one leaves a small radius.":
        "Garde l'arête sélectionnée (ou les arêtes d'une face) vive sur N niveaux ; 0 l'efface. Une fraction (1,5 ; 0,5...) donne une arête plus douce, et un point sélectionné devient un coin. Sans sélection, s'applique à toutes les arêtes ; avec plusieurs (Maj+clic, ou un nouveau clic sur une arête pour son contour), à toutes leurs arêtes. La valeur part du niveau de lissage, qui garde l'arête nette ; une plus petite laisse un petit rayon.",
    "Sharpness": "Netteté",
    "Grow F": "Pousser F",
    "Push the selected face out along its normal.": "Pousse la face sélectionnée le long de sa normale.",
    "Height": "Hauteur",
    "Grow E": "Pousser A",
    "Extend the selected open edge into a new strip (Auto). With a whole contour selected "
    "(click an edge again for its contour) it is extruded outwards; with X, Y or Z chosen the "
    "whole contour of the edge goes along that axis (negative distance goes the other way).":
        "Prolonge l'arête ouverte sélectionnée par une nouvelle bande (Auto). Avec tout un "
        "contour sélectionné (nouveau clic sur une arête pour son contour), il est extrudé vers "
        "l'extérieur ; avec X, Y ou Z, tout le contour de l'arête part le long de cet axe (une "
        "distance négative va dans l'autre sens).",
    "Distance": "Distance",
    "Stretch": "Étirer",
    "Scale the selection along an axis. A face stretched along its own normal stretches the "
    "whole piece that way, the far side staying put.":
        "Met la sélection à l'échelle le long d'un axe. Une face étirée le long de sa normale "
        "étire toute la pièce dans ce sens, le côté opposé restant en place.",
    "Factor": "Facteur",
    "Offset F": "Décaler F",
    "Add a smaller copy of the selected face inside it.":
        "Ajoute une copie plus petite de la face sélectionnée, à l'intérieur.",
    "Inset (0-0.95)": "Retrait (0-0,95)",
    "Offset E": "Décaler A",
    "Run a new loop inside the open border the selected edge belongs to.":
        "Trace une nouvelle boucle à l'intérieur du bord ouvert de l'arête sélectionnée.",
    "Squeeze": "Pincer",
    "Pinch the selected face's ring (or the open contour of the selected edge, or the contour "
    "selected with repeated clicks) towards its axis.":
        "Resserre l'anneau de la face sélectionnée (ou le contour ouvert de l'arête "
        "sélectionnée, ou le contour choisi par clics répétés) vers son axe.",
    "Divide": "Diviser",
    "Cut the selected face in four (each cut runs on round the piece as a loop, or this face "
    "only), or select an edge to cut across it (the whole loop, or only the faces touching "
    "that edge).":
        "Coupe la face sélectionnée en quatre (chaque coupe fait le tour de la pièce en boucle, "
        "ou cette face seule), ou sélectionner une arête pour couper en travers (toute la "
        "boucle, ou seulement les faces qui touchent cette arête).",
    "Delete F": "Supprimer F",
    "Remove the selected face, leaving an opening to Close or Bridge.":
        "Retire la face sélectionnée et laisse une ouverture à Fermer ou à Relier.",
    "Close": "Fermer",
    "Fill the open border the selected edge belongs to.": "Bouche le bord ouvert de l'arête sélectionnée.",
    "Bridge": "Relier",
    "Click a face (or an edge of an opening), then click the other one: the bridge is made at "
    "the second click, the faces removed and joined by a ring of quads. (Shift+click then "
    "Apply, or Apply after each, also work.) Twist turns the ring by that many points; set it "
    "before the second click.":
        "Cliquer une face (ou une arête d'une ouverture), puis l'autre : le pont se fait au "
        "second clic, les faces sont retirées et reliées par un anneau de quadrangles. (Maj+clic "
        "puis Appliquer, ou Appliquer après chaque clic, marchent aussi.) Torsion tourne "
        "l'anneau d'autant de points ; à régler avant le second clic.",
    "Twist": "Torsion",
    "Shell": "Coque",
    "Give the whole piece a wall: choose Inside, Outside or Centred, then Apply. An open piece "
    "becomes a thick sheet, a closed one a hollow body.":
        "Donne une paroi à toute la pièce : choisir Intérieur, Extérieur ou Centré, puis "
        "Appliquer. Une pièce ouverte devient une plaque épaisse, une pièce fermée un corps creux.",
    "Thickness": "Épaisseur",
    "metres": "mètres", "centimetres": "centimètres", "millimetres": "millimètres",
    "inches": "pouces", "feet": "pieds",
    "outside": "extérieur", "inside": "intérieur", "center": "centré",
    # -- panel ---------------------------------------------------------------------
    "SubD group": "Groupe SubD",
    "Auto": "Auto",
    "Direction for Edit, Stretch and Squeeze (Auto: the face's normal / ring)":
        "Direction pour Modifier, Étirer et Pincer (Auto : la normale de la face / l'anneau)",
    "Outside": "Extérieur", "Inside": "Intérieur", "Centred": "Centré",
    "Where the wall grows from the current surface": "De quel côté de la surface la paroi pousse",
    "Whole loop": "Toute la boucle", "Only this face": "Cette face seule",
    "Divide a face or an edge. Whole loop: the cut runs on round the piece through the quads "
    "beyond (clean quads). Only this face: just the face (or the faces touching the edge) is "
    "cut; the neighbours get an extra point.":
        "Diviser une face ou une arête. Toute la boucle : la coupe fait le tour de la pièce à "
        "travers les quadrangles suivants (quadrangles propres). Cette face seule : seule la "
        "face (ou les faces qui touchent l'arête) est coupée ; les voisines reçoivent un point "
        "de plus.",
    "Apply": "Appliquer",
    "Symmetry": "Symétrie",
    "Repeat every edit on the other side of the plane.": "Répète chaque modification de l'autre côté du plan.",
    "Axis the plane is perpendicular to.": "Axe perpendiculaire au plan.",
    "Centre": "Centrer",
    "Put the plane through the middle of the piece.": "Place le plan au milieu de la pièce.",
    "From face": "Depuis la face",
    "Use the plane of the selected face.": "Prend le plan de la face sélectionnée.",
    "Join with": "Joindre à",
    "Another SubD group to merge into this one, so Bridge can link their openings.":
        "Un autre groupe SubD à fusionner avec celui-ci, pour que Relier puisse joindre leurs ouvertures.",
    "Join": "Joindre",
    "Split": "Séparer",
    "Undo a Join: every separate piece of this group becomes its own SubD group again.":
        "Défait une jonction : chaque morceau séparé de ce groupe redevient un groupe SubD.",
    "Convert group": "Convertir le groupe",
    "Groups not made by this plugin. Their faces become the cage, so use a coarse one (under "
    "7000 faces; editing gets slow above a few hundred).":
        "Groupes qui ne viennent pas de cette extension. Leurs faces deviennent la cage : en "
        "choisir un grossier (moins de 7000 faces ; l'édition ralentit au-delà de quelques centaines).",
    "Crease edges over": "Arêtes vives au-delà de",
    "Edges where two faces meet at more than this angle stay sharp. 0 = no automatic creases "
    "(everything rounds).":
        "Les arêtes où deux faces font plus que cet angle restent vives. 0 = pas de pli "
        "automatique (tout s'arrondit).",
    "Convert to SubD": "Convertir en SubD",
    "Replace the chosen group by a SubD group built on its faces. Ctrl+Z brings the original back.":
        "Remplace le groupe choisi par un groupe SubD construit sur ses faces. Ctrl+Z rend l'original.",
    "Create with sharp edges (angle above)": "Créer à arêtes vives (angle ci-dessus)",
    "Create then gives a crisp box instead of a rounded block: the edges of the new box stay "
    "sharp when the angle above is below 90 degrees (30 is fine). Stretch, Grow and Shell then "
    "work on a rectilinear piece.":
        "Créer donne alors une boîte nette au lieu d'un bloc arrondi : les arêtes de la nouvelle "
        "boîte restent vives quand l'angle ci-dessus est sous 90 degrés (30 convient). Étirer, "
        "Pousser et Coque travaillent alors sur une pièce rectiligne.",
    "Smoothing": "Lissage",
    "Subdivision steps: 0 is the cage itself.": "Pas de subdivision : 0 est la cage elle-même.",
    "Smoothest level that keeps the surface under about 25 000 triangles; uncheck to choose it yourself.":
        "Le niveau le plus lisse qui garde la surface sous environ 25 000 triangles ; décocher "
        "pour le choisir soi-même.",
    "Cage lines": "Lignes de la cage", "All edges": "Toutes les arêtes", "No lines": "Aucune ligne",
    "Update look": "Mettre à jour l'aspect",
    "Rebuild the surface with this smoothing and these lines.":
        "Reconstruit la surface avec ce lissage et ces lignes.",
    "Flip faces": "Retourner les faces",
    "Blue faces are seen from behind. Flip turns the whole piece inside out so the front and "
    "the back swap.":
        "Les faces bleues sont vues de dos. Retourner inverse toute la pièce : l'endroit et "
        "l'envers s'échangent.",
    "Finish detail": "Finesse de la finition",
    "Automatic (light)": "Automatique (léger)",
    "Same as the view": "Comme la vue",
    "Light (1)": "Léger (1)", "Medium (2)": "Moyen (2)", "Fine (3)": "Fin (3)",
    "How finely the curved parts are cut when the piece is finished. Automatic keeps the result "
    "under about %d faces so ordinary tools stay fast (the smoothest level that fits). Each "
    "step up multiplies the triangles by four. Flat faces are always single polygons, whatever "
    "you choose.":
        "Finesse du découpage des parties courbes à la finition. Automatique garde le résultat "
        "sous environ %d faces pour que les outils ordinaires restent rapides (le niveau le plus "
        "lisse qui tient). Chaque niveau de plus multiplie les triangles par quatre. Les faces "
        "planes restent toujours des polygones uniques, quel que soit le choix.",
    "Finish": "Terminer",
    "Finish (no longer SubD): keep the smooth surface as an ordinary group; the cage stays stored in it (Convert brings it back). "
    "If the cage is closed and sound, the result is a Solid Group (usable with Solid Tools) and "
    "its volume is reported; if it is still open, you get the surface and the reason. Undo "
    "brings the SubD group back.":
        "Terminer (ce n'est plus du SubD) : garde la surface lisse comme un groupe ordinaire ; la "
        "cage y reste enregistrée (Convertir la ramène). Si la cage est fermée et saine, le résultat est un Groupe solide "
        "(utilisable avec les Outils de solides) et son volume est donné ; si elle est encore "
        "ouverte, on obtient la surface et la raison. Annuler rend le groupe SubD.",
    "Handles": "Poignées",
    "Move + Rotate": "Déplacer + Tourner", "Move only": "Déplacer seulement",
    "Rotate only (protractor)": "Tourner seulement (rapporteur)",
    "Move: drag a coloured tip to slide the selection along that axis.\nRotate: drag a coloured "
    "ring to turn the selection around that axis (hold Ctrl to snap to 15 degrees).\nBoth are "
    "shown by default; pick one to keep the view clear.":
        "Déplacer : tirer une pointe colorée pour faire glisser la sélection le long de cet axe.\n"
        "Tourner : tirer un anneau coloré pour tourner la sélection autour de cet axe (Ctrl : "
        "pas de 15 degrés).\nLes deux sont affichés par défaut ; en choisir un pour dégager la vue.",
    "Show cage": "Afficher la cage",
    "SubD panel": "Panneau SubD",
    "Show the subdivision-modelling panel.": "Affiche le panneau de modélisation par subdivision.",
    # -- messages ------------------------------------------------------------------
    "  (waiting for the second opening)": "  (en attente de la seconde ouverture)",
    "Could not apply: {err}": "Impossible d'appliquer : {err}",
    "Several items are selected: use Edit cage, Crease, Bevel, Slide, Loft or Sweep on them, or click one item for this tool":
        "Plusieurs éléments sont sélectionnés : utiliser Modifier, Pli, Chanfrein, Glisser, Loft ou Balayage, ou cliquer un seul élément pour cet outil",
    "Choose X, Y or Z to move several items together": "Choisir X, Y ou Z pour déplacer plusieurs éléments ensemble",
    "Sharp-edged SubD box created — click a point, edge or face of the cage":
        "Boîte SubD à arêtes vives créée — cliquer un point, une arête ou une face de la cage",
    "SubD box created — click a point, edge or face of the cage":
        "Boîte SubD créée — cliquer un point, une arête ou une face de la cage",
    "Create or choose a SubD group first": "Créer ou choisir d'abord un groupe SubD",
    "Symmetry on": "Symétrie activée", "Symmetry off": "Symétrie désactivée",
    "Plane set through the centre": "Plan placé au centre",
    "Plane set from the face": "Plan pris sur la face",
    "Select a face first: its plane becomes the symmetry plane":
        "Sélectionner d'abord une face : son plan devient le plan de symétrie",
    "Choose a second SubD group under \"Join with\"": "Choisir un second groupe SubD dans « Joindre à »",
    "Could not join: {err}": "Impossible de joindre : {err}",
    "Joined. Choose Bridge, then click a face on each piece (Apply after each)":
        "Joint. Choisir Relier, puis cliquer une face sur chaque morceau (Appliquer après chacune)",
    "No SubD group to split": "Aucun groupe SubD à séparer",
    "Nothing to split: this is one connected piece. After a Bridge, delete the bridge's faces "
    "(Delete F) to separate the pieces first":
        "Rien à séparer : c'est une seule pièce. Après un Relier, supprimer d'abord les faces "
        "du pont (Supprimer F) pour séparer les morceaux",
    "Could not split: {err}": "Impossible de séparer : {err}",
    "Split into {n} separate SubD groups (Ctrl+Z to join them back)":
        "Séparé en {n} groupes SubD (Ctrl+Z pour les rejoindre)",
    "No group to convert: make or import one first": "Aucun groupe à convertir : en créer ou en importer un d'abord",
    " ({n} faces lost their holes)": " ({n} faces ont perdu leurs trous)",
    "Converted: {n} faces, {k} sharp edges": "Converti : {n} faces, {k} arêtes vives",
    "No SubD group to update": "Aucun groupe SubD à mettre à jour",
    "Look updated": "Aspect mis à jour",
    "No SubD group to flip": "Aucun groupe SubD à retourner",
    "Faces flipped": "Faces retournées",
    "No SubD group to finish": "Aucun groupe SubD à terminer",
    "Could not finish: {err}": "Impossible de terminer : {err}",
    "Finished, solid group ({n} faces): volume {v} {u}³": "Terminé, groupe solide ({n} faces) : volume {v} {u}³",
    " — not counted as a solid by Solid Tools; check for coincident points":
        " — non compté comme solide par les Outils de solides ; vérifier les points confondus",
    "Finished, surface only ({n} faces), not a solid: {why}":
        "Terminé, surface seule ({n} faces), pas un solide : {why}",
    " (Ctrl+Z to edit the cage again)": " (Ctrl+Z pour reprendre la cage)",
    "Moved {v} - type a value to change it": "Déplacé de {v} - tapez une valeur pour la changer",
    "Rotated {a}° around {axis}": "Tourné de {a}° autour de {axis}",
    "Bridge: now click the other face (or an edge of the other opening)":
        "Relier : cliquer maintenant l'autre face (ou une arête de l'autre ouverture)",
    "Bridge: select two faces (click one, Shift+click the other)":
        "Relier : sélectionner deux faces (cliquer l'une, Maj+clic sur l'autre)",
    "Create a SubD box first, or choose a SubD group": "Créer d'abord une boîte SubD, ou choisir un groupe SubD",
    "{note} ({n} edges) - click again for the next contour":
        "{note} ({n} arêtes) - cliquer de nouveau pour le contour suivant",
    "{note} ({n} edge) - click again for the next contour":
        "{note} ({n} arête) - cliquer de nouveau pour le contour suivant",
    "SubD drag failed": "Échec du glisser SubD",
    "Loop": "Boucle", "Face outline": "Contour de la face",
    # -- tool results ------------------------------------------------------------------
    "{n} items selected (Shift+click adds or removes one)":
        "{n} éléments sélectionnés (Maj+clic en ajoute ou en retire un)",
    "Nothing selected": "Rien de sélectionné",
    "Point {i}": "Point {i}", "Edge {a}-{b}": "Arête {a}-{b}", "Face {i}": "Face {i}",
    "Select {what} first": "Sélectionner d'abord {what}",
    "an open edge": "une arête ouverte",
    "a point, edge or face": "un point, une arête ou une face",
    "an edge or a face": "une arête ou une face",
    "a face": "une face",
    "a face, or an edge of an open contour": "une face, ou une arête d'un contour ouvert",
    "a face or an edge": "une face ou une arête",
    "That edge is not on an open border": "Cette arête n'est pas sur un bord ouvert",
    "All creases cleared": "Tous les plis effacés",
    "Every edge creased {value}": "Toutes les arêtes pliées {value}",
    "Crease cleared": "Pli effacé",
    "Crease {value}": "Pli {value}",
    "Select edges or faces first": "Sélectionner d'abord des arêtes ou des faces",
    "{n} edges rounded off": "{n} arêtes arrondies",
    "{n} edge rounded off": "{n} arête arrondie",
    "{n} edges creased {value}": "{n} arêtes pliées {value}",
    "{n} edge creased {value}": "{n} arête pliée {value}",
    "Face grown": "Face poussée",
    "along {v0}": "le long de {v0}",
    "Cannot tell which way is outward for that contour: choose X, Y or Z":
        "Impossible de savoir où est l'extérieur pour ce contour : choisir X, Y ou Z",
    "Open contour of {v0} edges extruded {where}": "Contour ouvert de {v0} arêtes extrudé {where}",
    "Cannot tell which way is outward for that edge": "Impossible de savoir où est l'extérieur pour cette arête",
    "Edge grown": "Arête poussée",
    "Grow E: select edges of an open contour": "Pousser A : sélectionner des arêtes d'un contour ouvert",
    "Select the whole open contour (click an edge again for its contour), or a single edge":
        "Sélectionner tout le contour ouvert (nouveau clic sur une arête pour son contour), "
        "ou une seule arête",
    "Whole piece stretched (the selection alone has no length along that direction)":
        "Toute la pièce étirée (la sélection seule n'a pas de longueur dans cette direction)",
    "Face offset": "Face décalée",
    "Border offset": "Bord décalé",
    "Open contour squeezed": "Contour ouvert pincé",
    "Select a face or the edges of a contour first": "Sélectionner d'abord une face ou les arêtes d'un contour",
    "Select at least three points to squeeze": "Sélectionner au moins trois points à pincer",
    "Loop cut": "Boucle coupée",
    "Cut across the face": "Coupe en travers de la face",
    "Face divided": "Face divisée",
    "A cage needs at least one face": "Une cage a besoin d'au moins une face",
    "Face deleted — Close it again or Bridge it to another opening":
        "Face supprimée — la Fermer de nouveau ou la Relier à une autre ouverture",
    "Hole closed": "Trou fermé",
    "Now select the other {what} (a face or an edge of an opening) and press Apply again":
        "Sélectionner maintenant l'autre {what} (une face ou une arête d'une ouverture) et "
        "Appliquer de nouveau",
    "Pick a different face": "Choisir une autre face",
    "Pick an edge of a different opening": "Choisir une arête d'une autre ouverture",
    "Both ends need the same number of sides ({v0} and {v1})":
        "Les deux bouts doivent avoir le même nombre de côtés ({v0} et {v1})",
    "The two ends touch each other: pick faces that do not share a point":
        "Les deux bouts se touchent : choisir des faces sans point commun",
    "The cage changed since the first click: start the Bridge again":
        "La cage a changé depuis le premier clic : recommencer le Relier",
    "face": "face", "opening": "ouverture",
    "Bridged": "Relié",
    "Openings bridged": "Ouvertures reliées",
    "Wall added ({mode}). Smooth it, or use Finish": "Paroi ajoutée ({mode}). La lisser, ou Terminer",
    "Unknown tool {tool}": "Outil inconnu {tool}",
    "The selection no longer exists": "La sélection n'existe plus",
    "That is not an edge of the cage": "Ce n'est pas une arête de la cage",
    # -- checks before Finish ------------------------------------------------------------
    "fewer than 4 faces": "moins de 4 faces",
    "{v0} opening(s) left ({open_edges} open edges): Close or Bridge them":
        "{v0} ouverture(s) restante(s) ({open_edges} arêtes ouvertes) : les Fermer ou les Relier",
    "{bad_edges} edge(s) shared by more than two faces": "{bad_edges} arête(s) partagée(s) par plus de deux faces",
    "faces wind in mixed directions (they will be re-oriented)":
        "faces orientées dans des sens différents (elles seront réorientées)",
    "{twins} point(s) sit exactly on another point": "{twins} point(s) exactement sur un autre point",
    "{flat} face(s) have no area": "{flat} face(s) sans aire",
    "the cage encloses no volume": "la cage n'enferme aucun volume",
    "Shell side must be outside, inside or centred": "Le côté de la coque doit être extérieur, intérieur ou centré",
    "The wall thickness must be above zero": "L'épaisseur de paroi doit être supérieure à zéro",
    "Nothing to shell": "Rien à mettre en coque",
    "That group has no faces to convert": "Ce groupe n'a aucune face à convertir",
    "That group has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.":
        "Ce groupe a {v0} faces : une cage doit rester grossière (moins de {max_faces}). Le "
        "simplifier d'abord.",
    # -- Revolve, Bevel, Loft, Sweep, Slice, Merge, Dissolve, Slide, soft selection --
    "Segments":
        "Segments",
    "Revolve":
        "Révolution",
    "Bevel":
        "Chanfrein",
    "Replace the selected edge by a narrow flat strip, to give a corner a support or a chamfer. Click an edge again for its loop to bevel the whole loop.":
        "Remplace l'arête sélectionnée par une bande plate étroite, pour donner un appui à un angle ou un chanfrein. Cliquer à nouveau sur une arête pour sa boucle chanfreine toute la boucle.",
    "Width":
        "Largeur",
    "Loft":
        "Loft",
    "Sweep":
        "Balayage",
    "Twist (deg)":
        "Torsion (°)",
    "Slice":
        "Trancher",
    "Cut the cage with a plane perpendicular to X, Y or Z through the selected item (or the middle of the piece), moved by the value.":
        "Coupe la cage par un plan perpendiculaire à X, Y ou Z passant par l'élément sélectionné (ou le milieu de la pièce), décalé de la valeur.",
    "Offset":
        "Décalage",
    "Merge":
        "Fusionner",
    "Select an edge or a face to merge its points at the middle, or a point to merge every point within the distance into it.":
        "Sélectionner une arête ou une face pour fusionner ses points en leur milieu, ou un point pour y fusionner tous les points situés à moins de la distance.",
    "Dissolve":
        "Dissoudre",
    "Remove the selected edge (its two faces become one) or point, keeping the surface closed.":
        "Supprime l'arête sélectionnée (ses deux faces n'en font plus qu'une) ou le point, en gardant la surface fermée.",
    "Slide":
        "Glisser",
    "Slide the loop through the selected edge sideways, by a fraction of the way to its neighbour (negative goes the other way). Click an edge again for its loop.":
        "Fait glisser latéralement la boucle passant par l'arête sélectionnée, d'une fraction du chemin vers sa voisine (négatif : dans l'autre sens). Cliquer à nouveau sur une arête pour sa boucle.",
    "Slide (-0.9..0.9)":
        "Glissement (-0,9..0,9)",
    "Loft and Sweep: close the two ends with a face, or leave the surface open.":
        "Loft et Balayage : fermer les deux extrémités par une face, ou laisser la surface ouverte.",
    "Soft":
        "Doux",
    "Soft selection: moving a point also drags the points around it, fading out at the radius.":
        "Sélection douce : déplacer un point entraîne aussi les points autour, de moins en moins jusqu'au rayon.",
    "Radius of the soft selection.":
        "Rayon de la sélection douce.",
    "Closed ends":
        "Extrémités fermées",
    "Open ends":
        "Extrémités ouvertes",
    "a point, an edge or a face":
        "un point, une arête ou une face",
    "a face (the profile)":
        "une face (le profil)",
    "Revolved: {n} faces added":
        "Révolution : {n} faces ajoutées",
    "an edge":
        "une arête",
    "Bevelled: {n} faces added":
        "Chanfrein : {n} faces ajoutées",
    "Lofted through {k} sections: {n} faces added":
        "Loft par {k} sections : {n} faces ajoutées",
    "Swept along {k} points: {n} faces added":
        "Balayage le long de {k} points : {n} faces ajoutées",
    "Loft: select two or more faces (click one, Shift+click the others)":
        "Loft : sélectionner deux faces ou plus (cliquer l'une, Maj+clic sur les autres)",
    "Sweep: select one face (the profile), then Shift+click the edges of the path":
        "Balayage : sélectionner une face (le profil), puis Maj+clic sur les arêtes du chemin",
    "Sliced: {n} edges in the cut":
        "Tranché : {n} arêtes dans la coupe",
    "{n} points merged":
        "{n} points fusionnés",
    "an edge or a point":
        "une arête ou un point",
    "Point dissolved":
        "Point dissous",
    "Loop slid: {n} points":
        "Boucle glissée : {n} points",
    "Select edges to bevel":
        "Sélectionner les arêtes à chanfreiner",
    "Choose X, Y or Z: the plane is perpendicular to that axis":
        "Choisir X, Y ou Z : le plan est perpendiculaire à cet axe",
    "The plane does not cut the cage":
        "Le plan ne coupe pas la cage",
    "Edge merged at its middle":
        "Arête fusionnée en son milieu",
    "Face merged into one point":
        "Face fusionnée en un point",
    "Edge dissolved":
        "Arête dissoute",
    "Select the edges of a loop to slide":
        "Sélectionner les arêtes d'une boucle à faire glisser",
    "Ring":
        "Anneau",
    "Corner cleared":
        "Coin effacé",
    "Corner {value}":
        "Coin {value}",
    "{n} corners rounded off":
        "{n} coins arrondis",
    "{n} corners creased {value}":
        "{n} coins marqués {value}",
    "An edge section must be a closed loop":
        "Une section en arêtes doit être une boucle fermée",
    "Choose X, Y or Z: the axis the profile turns around":
        "Choisir X, Y ou Z : l'axe autour duquel le profil tourne",
    "A revolution needs at least 3 segments":
        "Une révolution demande au moins 3 segments",
    "The angle must be between 0 and 360 degrees":
        "L'angle doit être compris entre 0 et 360 degrés",
    "The profile lies on the axis: move it away first":
        "Le profil est sur l'axe : l'éloigner d'abord",
    "The bevel width must be above zero":
        "La largeur du chanfrein doit être supérieure à zéro",
    "Select an edge to bevel":
        "Sélectionner une arête à chanfreiner",
    "The distance must be above zero":
        "La distance doit être supérieure à zéro",
    "No other point lies within that distance":
        "Aucun autre point à moins de cette distance",
    "Dissolve needs an edge between two faces":
        "Dissoudre demande une arête entre deux faces",
    "Dissolving that edge would pinch the face":
        "Dissoudre cette arête pincerait la face",
    "That point belongs to no face":
        "Ce point n'appartient à aucune face",
    "Slide by a fraction between -1 and 1":
        "Glisser d'une fraction entre -1 et 1",
    "Loft needs at least two sections":
        "Le loft demande au moins deux sections",
    "Segments between sections must be at least 1":
        "Il faut au moins 1 segment entre les sections",
    "A section needs at least 3 points":
        "Une section demande au moins 3 points",
    "The path must be one chain of edges, without branches":
        "Le chemin doit être une seule chaîne d'arêtes, sans branches",
    "The path needs at least two points":
        "Le chemin demande au moins deux points",
    "The profile needs at least 3 points":
        "Le profil demande au moins 3 points",
    "The path has two points in the same place":
        "Le chemin a deux points au même endroit",
    "Bevel needs an edge inside the surface, not on a border":
        "Le chanfrein demande une arête à l'intérieur de la surface, pas sur un bord",
    "Bevel needs the edge's end points to be inside the surface":
        "Le chanfrein demande que les extrémités de l'arête soient à l'intérieur de la surface",
    "The bevel is too wide for this edge: use a smaller width":
        "Le chanfrein est trop large pour cette arête : prendre une largeur plus petite",
    "Dissolve a point inside the surface (not on a border)":
        "Dissoudre un point à l'intérieur de la surface (pas sur un bord)",
    "Dissolving that point would pinch the face":
        "Dissoudre ce point pincerait la face",
    "Slide needs a loop inside the surface, not on a border":
        "Glisser demande une boucle à l'intérieur de la surface, pas sur un bord",
    "A face is not convex where the plane cuts it: divide it first":
        "Une face n'est pas convexe là où le plan la coupe : la diviser d'abord",
    "Dissolving that point would leave a face with two sides":
        "Dissoudre ce point laisserait une face à deux côtés",
    # -- picking on the skin --
    "Pick on the skin":
        "Sélection sur la peau",
    "Click the smooth surface itself: the point, edge or face of the cage that shapes the spot you click is selected, even with the cage hidden.":
        "Cliquer sur la surface lissée elle-même : le point, l'arête ou la face de la cage qui façonne l'endroit cliqué est sélectionné, même avec la cage cachée.",
    "Join, split, convert":
        "Joindre, séparer, convertir",
    "Smoothing, finish, handles":
        "Lissage, finition, poignées",
    "Hide cage":
        "Masquer la cage",
    "Pass a surface through several faces used as sections: SubD faces (click one, Shift+click the others) or plain faces from your drawing (select them, then Apply). They are taken in the order they lie along the piece. The sections stay where they are. Choose whether the ends are closed.":
        "Fait passer une surface par plusieurs faces servant de sections : faces SubD (cliquer l'une, Maj+clic sur les autres) ou faces simples de votre dessin (les sélectionner, puis Appliquer). Elles sont prises dans l'ordre où elles se suivent. Les sections restent en place. Choisir si les extrémités sont fermées.",
    "Carry a face (the profile) along a path: select the face, then Shift+click the edges of the path, which must be one chain. The profile turns to follow the path. The profile and the path can also be a plain face and plain lines from your drawing (select them in the model, then Apply).":
        "Fait avancer une face (le profil) le long d'un chemin : sélectionner la face, puis Maj+clic sur les arêtes du chemin, qui doivent former une seule chaîne. Le profil tourne pour suivre le chemin. Le profil et le chemin peuvent aussi être une face simple et des lignes simples de votre dessin (les sélectionner dans le modèle, puis Appliquer).",
    "Copy faces":
        "Copier les faces",
    "Paste faces":
        "Coller les faces",
    "Copied {n} faces: Ctrl+V pastes them as a new SubD piece":
        "{n} faces copiées : Ctrl+V les colle comme une nouvelle pièce SubD",
    "Nothing to paste: select SubD faces and press Ctrl+C first":
        "Rien à coller : sélectionner des faces SubD et appuyer sur Ctrl+C d'abord",
    "Pasted {n} faces as a new SubD piece: move it with the handles":
        "{n} faces collées en nouvelle pièce SubD : la déplacer avec les poignées",
    "Turn the selected face (the profile, drawn away from the axis) round the X, Y or Z axis through the origin into a body of revolution. Points on the axis become poles. The profile can also be a plain face or plain lines from your drawing (select them in the model, then Apply).":
        "Fait tourner la face sélectionnée (le profil, dessiné à l'écart de l'axe) autour de l'axe X, Y ou Z passant par l'origine pour en faire un corps de révolution. Les points sur l'axe deviennent des pôles. Le profil peut aussi être une face simple ou des lignes simples de votre dessin (les sélectionner dans le modèle, puis Appliquer).",
    "Right-click: SubD tools only":
        "Clic droit : outils SubD seulement",
    "Right-click on the SubD piece shows a menu of SubD tools only (smoothing 0 to 4, cage, copy, paste). Untick to get the model's usual menu with the SubD tools inside.":
        "Un clic droit sur la pièce SubD n'affiche que les outils SubD (lissage de 0 à 4, cage, copier, coller). Décocher pour retrouver le menu habituel du modèle, avec les outils SubD à l'intérieur.",
    "Move the mouse to set the value. Click to apply, Enter for an exact value, Esc to cancel":
        "Bouger la souris pour régler la valeur. Clic pour appliquer, Entrée pour une valeur exacte, Échap pour annuler",
    "Cancelled":
        "Annulé",
    "Right-click tools: adjust with the mouse":
        "Outils du clic droit : régler à la souris",
    "A tool chosen from the right-click menu follows the mouse: move to set the value and see the result, click to apply, Enter to type an exact value, Esc to cancel. Shift = finer, Ctrl = snap to steps. Untick to always get the value box.":
        "Un outil choisi dans le menu clic droit suit la souris : bouger pour régler la valeur et voir le résultat, cliquer pour appliquer, Entrée pour saisir une valeur exacte, Échap pour annuler. Maj = plus fin, Ctrl = par pas. Décocher pour toujours avoir la boîte de saisie.",
    "Ctrl: dragging a copy":
        "Ctrl : copie en cours de déplacement",
    "Copy made: {n} faces":
        "Copie faite : {n} faces",
    "Enter applies, Esc cancels":
        "Entrée applique, Échap annule",
    "Select all faces":
        "Tout sélectionner",
    "All {n} faces selected: Ctrl + drag a move handle copies the piece":
        "Les {n} faces sont sélectionnées : Ctrl + tirer une poignée de déplacement copie la pièce",
    "Whole piece selected: move it, copy it, or press Delete to remove it":
        "Pièce entière sélectionnée : la déplacer, la copier, ou appuyer sur Suppr pour l'effacer",
    "Deleted — Ctrl+Z brings it back":
        "Supprimé — Ctrl+Z pour annuler",
    "Drawing: {f} face(s), {l} line(s)":
        "Dessin : {f} face(s), {l} ligne(s)",
    "Selected faces flipped":
        "Faces sélectionnées retournées",
    "Whole piece flipped (select faces to flip only those)":
        "Pièce entière retournée (sélectionne des faces pour ne retourner qu'elles)",
    "Loft: turn each section against the one before, in steps of one point of the section (a 4-point section turns by 90°).":
        "Loft : tourne chaque section par rapport à la précédente, par pas d'un point de la section (une section à 4 points tourne de 90°).",
    "Blue faces are seen from behind. Flip turns the selected faces over; with no face selected it turns the whole piece inside out.":
        "Les faces bleues sont vues de dos. Retourner inverse les faces sélectionnées ; sans face sélectionnée, toute la pièce est retournée.",
    "Cancelled — nothing made":
        "Annulé — rien n'a été créé",
    "Flipped the connected part of the selected face(s): {n} faces":
        "Partie connectée de la face sélectionnée retournée : {n} faces",
    "Whole piece flipped (select a face to flip only its part)":
        "Groupe entier retourné (sélectionne une face pour ne retourner que sa partie)",
    "Blue faces are seen from behind. Flip turns over the connected part that holds the selected face; with nothing selected, the whole group.":
        "Les faces bleues sont vues de dos. Retourner inverse la partie connectée qui contient la face sélectionnée ; sans sélection, tout le groupe.",
    "Joined the other piece: now Apply to {tool} between them":
        "Autre pièce jointe : appliquer maintenant {tool} entre elles",
    "Light surface while editing":
        "Surface allégée pendant l'édition",
    "Each edit shows a lighter surface at once and finishes the full smoothing when you pause (about a second). Faster to model with; untick to always build the full surface.":
        "Chaque modification affiche tout de suite une surface plus légère et termine le lissage complet quand tu fais une pause (environ une seconde). Plus rapide pour modéliser ; décoche pour toujours construire la surface complète.",
    "Light surface kept: press Update look for the full smoothing":
        "Surface allégée conservée : « Mettre à jour l'aspect » donne le lissage complet",
    "Sketch": "Esquisse",
    "Plane": "Plan",
    "Top (XY)": "Dessus (XY)",
    "Side (XZ)": "Côté (XZ)",
    "Front (YZ)": "Face (YZ)",
    "Distance of the working plane from the origin.": "Distance du plan de travail à l'origine.",
    "Polyline": "Polyligne",
    "Rectangle": "Rectangle",
    "Circle": "Cercle",
    "Circle, 3 points": "Cercle, 3 points",
    "Arc, 3 points": "Arc, 3 points",
    "Arc": "Arc",
    "Move points": "Déplacer les points",
    "Click the points; Enter, double click or right click ends it; click the first point to close.": "Cliquez les points ; Entrée, double-clic ou clic droit termine ; cliquez le premier point pour fermer.",
    "Click two opposite corners.": "Cliquez deux coins opposés.",
    "Click the centre, then a point on the circle.": "Cliquez le centre, puis un point du cercle.",
    "Click three points on the circle.": "Cliquez trois points du cercle.",
    "Click the start, a point on the arc, then the end.": "Cliquez le début, un point de l'arc, puis la fin.",
    "Drag a point to move it; click a curve to select it; Delete removes the selected curve.": "Glissez un point pour le déplacer ; cliquez une courbe pour la choisir ; Suppr efface la courbe choisie.",
    "Segments in a circle": "Segments par cercle",
    "A circle is cut into this many straight segments.": "Un cercle est découpé en ce nombre de segments droits.",
    "Delete curve": "Supprimer la courbe",
    "The three points line up: no circle.": "Les trois points sont alignés : pas de cercle.",
    "The three points line up: no arc.": "Les trois points sont alignés : pas d'arc.",
    "Control-point curve": "Courbe à points de contrôle",
    "Click the control points of a smooth curve (cut into straight segments); Enter or right click ends it; click the first point to close.": "Cliquez les points de contrôle d'une courbe lisse (découpée en segments droits) ; Entrée ou clic droit termine ; cliquez le premier point pour fermer.",
    "Ellipse": "Ellipse",
    "Click two opposite corners of its box.": "Cliquez deux coins opposés de sa boîte.",
    "Regular polygon": "Polygone régulier",
    "Click the centre, then a corner.": "Cliquez le centre, puis un sommet.",
    "Drag a point to move it, drag a selected curve to move it whole; click a curve to select it; Delete removes the selected curve.": "Glissez un point pour le déplacer, glissez une courbe choisie pour la déplacer entière ; cliquez une courbe pour la choisir ; Suppr efface la courbe choisie.",
    "Polygon sides": "Côtés du polygone",
    "Points": "Points",
    "points": "points",
    "Number of points of the selected curve: they are spread evenly along it.": "Nombre de points de la courbe choisie : ils sont répartis régulièrement le long de celle-ci.",
    "Parallel copy of the selected curve at this distance (outward for a closed shape; negative: inward).": "Copie parallèle de la courbe choisie à cette distance (vers l'extérieur pour une forme fermée ; négatif : vers l'intérieur).",
    "Mirror": "Miroir",
    "Copy of the selected curve reflected through this plane.": "Copie de la courbe choisie réfléchie par ce plan.",
    "Fillet": "Congé",
    "Round the selected point (Move points tool), or every sharp corner of the selected curve, with this radius.": "Arrondit le point choisi (outil Déplacer les points), ou chaque angle vif de la courbe choisie, avec ce rayon.",
    "Chamfer": "Chanfrein",
    "Cut the selected point, or every sharp corner, at this distance.": "Coupe le point choisi, ou chaque angle vif, à cette distance.",
    "Cut at point": "Couper au point",
    "Cut the selected curve in two at the selected point.": "Coupe la courbe choisie en deux au point choisi.",
    "Cut at plane": "Couper au plan",
    "Cut the selected curve where it crosses this plane.": "Coupe la courbe choisie là où elle traverse ce plan.",
    "Cut at crossings": "Couper aux intersections",
    "Cut the selected curve and the curves it crosses, on the same plane, at the crossing points.": "Coupe la courbe choisie et les courbes qu'elle croise, sur le même plan, aux points d'intersection.",
    "Weld": "Souder",
    "Join the selected curve to the curves whose ends are within this distance of its own.": "Joint la courbe choisie aux courbes dont les extrémités sont à cette distance des siennes.",
    "Project onto the plane": "Projeter sur le plan",
    "Copy of the selected curve flattened onto the working plane chosen above.": "Copie de la courbe choisie aplatie sur le plan de travail choisi plus haut.",
    "Make a SubD from the selected curve": "Faire un SubD depuis la courbe choisie",
    "Close the ends": "Fermer les extrémités",
    "Fill": "Combler",
    "A flat SubD face inside the closed selected curve.": "Une face SubD plane dans la courbe fermée choisie.",
    "Extrude": "Extruder",
    "Extrude the selected curve along the plane's normal by this distance: a closed block, or an open band without the ends.": "Extrude la courbe choisie selon la normale du plan de cette distance : un bloc fermé, ou une bande ouverte sans les extrémités.",
    "Select a curve first.": "Choisissez d'abord une courbe.",
    "No corner to round: pick a point first.": "Aucun angle à arrondir : choisissez d'abord un point.",
    "Pick a point first (Move points tool).": "Choisissez d'abord un point (outil Déplacer les points).",
    "The curve does not cross that plane.": "La courbe ne traverse pas ce plan.",
    "No crossing found on this plane.": "Aucune intersection trouvée sur ce plan.",
    "Nothing to weld within that distance.": "Rien à souder à cette distance.",
    "A flat face needs a closed curve.": "Une face plane demande une courbe fermée.",
    "Give a distance for the extrusion.": "Donnez une distance pour l'extrusion.",
    "SubD made from the curve — click a point, edge or face of the cage": "SubD créé depuis la courbe — cliquez un point, une arête ou une face de la cage",
    "Projection": "Projection",
    "Ctrl-click or Shift-click several curves to loft or sweep them.": "Ctrl-clic ou Maj-clic sur plusieurs courbes pour les lisser (loft) ou les balayer.",
    "Make a SubD from the selected curve(s)": "Faire un SubD depuis la ou les courbes choisies",
    "Direction": "Direction",
    "Plane normal": "Normale au plan",
    "X axis": "Axe X",
    "Y axis": "Axe Y",
    "Z axis": "Axe Z",
    "Both sides": "Des deux côtés",
    "Size at the end (%)": "Taille au bout (%)",
    "100 keeps the shape; less narrows it towards the far end.": "100 garde la forme ; moins la rétrécit vers le bout.",
    "Extrude the selected curve by this distance: a closed block, or an open band without the ends.": "Extrude la courbe choisie de cette distance : un bloc fermé, ou une bande ouverte sans les extrémités.",
    "A smooth surface through the selected curves, in order along the direction they are spread in (use Segments between them).": "Une surface lisse à travers les courbes choisies, dans l'ordre le long de leur étalement (Segments = intervalles entre elles).",
    "Carry the selected closed curve (profile) along the other selected curve (path).": "Fait glisser la courbe fermée choisie (profil) le long de l'autre courbe choisie (chemin).",
    "Around X": "Autour de X",
    "Around Y": "Autour de Y",
    "Around Z": "Autour de Z",
    "Segments around the axis.": "Segments autour de l'axe.",
    "Turn the selected curve around a world axis through the origin (a wheel, a rim, a body of revolution).": "Fait tourner la courbe choisie autour d'un axe du monde passant par l'origine (roue, jante, corps de révolution).",
    "Select at least two curves (Ctrl-click in the list).": "Choisissez au moins deux courbes (Ctrl-clic dans la liste).",
    "Loft needs curves that are all closed or all open.": "Le loft demande des courbes toutes fermées ou toutes ouvertes.",
    "Select two curves: a closed profile and a path.": "Choisissez deux courbes : un profil fermé et un chemin.",
    "One of the two curves must be closed (the profile).": "Une des deux courbes doit être fermée (le profil).",
    "Values": "Valeurs",
    "Edit the selected curve": "Modifier la courbe choisie",
    "Radius": "Rayon",
    "Position": "Position",
    "Cut here": "Couper ici",
    "Number of points…": "Nombre de points…",
    "Right-click the curve where it must be cut.": "Clic droit sur la courbe à l'endroit de la coupe.",
    "Copy of the selected curve reflected through a plane (X = 0, Y = 0 or Z = 0: see Values).": "Copie de la courbe choisie réfléchie par un plan (X = 0, Y = 0 ou Z = 0 : voir Valeurs).",
    "Cut the selected curve where it crosses a plane (axis and position: see Values).": "Coupe la courbe choisie là où elle traverse un plan (axe et position : voir Valeurs).",
    "Round the selected point (Move points tool), or every sharp corner of the selected curve.": "Arrondit le point choisi (outil Déplacer les points), ou chaque angle vif de la courbe choisie.",
    "Cut the selected point, or every sharp corner.": "Coupe le point choisi, ou chaque angle vif.",
    "Delete the selected curve.": "Supprime la courbe choisie.",
    "Use the plane of the picture selected in Reference images.": "Utiliser le plan de l'image choisie dans Images de référence.",
    "Select a reference picture first.": "Choisissez d'abord une image de référence.",
    "Bridge / Drill": "Relier / Percer",
    "Click a face (or an edge of an opening), then click the other one, facing it: the faces are removed and joined by a tube (a hole through the piece). Rings = rows of quads along the tube, Tube % = its size against the faces, Curved follows the faces' directions; faces with a different number of sides are matched. Twist turns the tube by that many points; set it before the second click.": "Cliquez une face (ou une arête d'une ouverture), puis l'autre en face : les faces sont retirées et reliées par un tube (un trou traversant). Anneaux = rangées de quads le long du tube, Tube % = sa taille par rapport aux faces, Courbe suit la direction des faces ; des faces à nombre de côtés différent sont accordées. Torsion tourne le tube de ce nombre de points ; réglez-la avant le second clic.",
    "Rings": "Anneaux",
    "Tube": "Tube",
    "Curved": "Courbe",
    "Bridge / Drill: rows of quads along the tube.": "Relier / Percer : rangées de quads le long du tube.",
    "Bridge / Drill: size of the tube against the faces (less than 100 leaves a flat collar around it).": "Relier / Percer : taille du tube par rapport aux faces (moins de 100 laisse un collier plat autour).",
    "Bridge / Drill: the tube leaves each face along its direction and curves to meet the other.": "Relier / Percer : le tube part de chaque face selon sa direction et se courbe pour rejoindre l'autre.",
    "An opening needs at least 3 points": "Une ouverture demande au moins 3 points",
    "Loops": "Boucles",
    "Click an edge: this many evenly spaced edge loops are cut across the ring of faces it belongs to. Slide moves a loop afterwards.": "Cliquez une arête : ce nombre de boucles d'arêtes régulièrement espacées est coupé à travers l'anneau de faces auquel elle appartient. Glisser déplace une boucle ensuite.",
    "Delete loop": "Supprimer la boucle",
    "Click an edge: the whole edge loop through it is removed (the faces on its two sides join), keeping the surface closed.": "Cliquez une arête : toute la boucle d'arêtes qui la traverse est supprimée (les faces de ses deux côtés se joignent), la surface reste fermée.",
    "{n} loops cut": "{n} boucles coupées",
    "Loop deleted ({n} edges)": "Boucle supprimée ({n} arêtes)",
    "That loop cannot be deleted here (it needs faces on both sides)": "Cette boucle ne peut pas être supprimée ici (il faut des faces des deux côtés)",
    "Analysis": "Analyse",
    "Zebra stripes": "Zébrures",
    "Black and white stripes mirrored on the piece: stripes that run on smoothly across a join show continuity; a kink or a jump shows a crease or a gap. Redrawn when the camera stops.": "Bandes noires et blanches réfléchies sur la pièce : des bandes qui se poursuivent sans à-coup à travers un raccord montrent la continuité ; un coude ou un saut montre un pli ou un écart. Redessiné quand la caméra s'arrête.",
    "Stripes across (Y)": "Bandes en travers (Y)",
    "Stripes along (X)": "Bandes en long (X)",
    "Stripes up (Z)": "Bandes verticales (Z)",
    "Stripes": "Bandes",
    "Block from silhouettes": "Bloc depuis les silhouettes",
    "A closed, regular SubD block from the selected closed curves drawn on the Top, Side and Front planes (at least two views): the extruded silhouettes are intersected and a quad grid is shrunk on to the result. Set the divisions in Values.": "Un bloc SubD fermé et régulier depuis les courbes fermées choisies, dessinées sur les plans Dessus, Côté et Face (au moins deux vues) : les silhouettes extrudées sont intersectées et une grille de quads est ajustée sur le résultat. Réglez les divisions dans Valeurs.",
    "Block": "Bloc",
    "Block from silhouettes: number of quads along this axis.": "Bloc depuis les silhouettes : nombre de quads le long de cet axe.",
    "Select closed curves on at least two of the Top, Side and Front planes (Ctrl-click in the list).": "Choisissez des courbes fermées sur au moins deux des plans Dessus, Côté et Face (Ctrl-clic dans la liste).",
    "The silhouettes do not overlap": "Les silhouettes ne se recouvrent pas",
    "Pictures behind the SubD bodies": "Photos derrière les corps SubD",
    "The SubD bodies are drawn in full over the pictures, whatever the picture's opacity.": "Les corps SubD sont dessinés en entier par-dessus les photos, quelle que soit l'opacité de la photo.",
    'Import sketches': 'Importer des esquisses',
    'Add the sketch curves saved in another IngeTrazo document (.igz). The curves stay editable; nothing else is imported.': "Ajoute les courbes d'esquisse enregistrées dans un autre document IngeTrazo (.igz). Les courbes restent modifiables ; rien d'autre n'est importé.",
    'No sketch curves in {name}.': "Aucune courbe d'esquisse dans {name}.",
    '{n} sketch curves imported.': "{n} courbes d'esquisse importées.",
    'Loose faces of the model ({n})': 'Faces libres du modèle ({n})',
    'The loose faces are still there: hide or erase them.': 'Les faces libres sont toujours là : masque-les ou efface-les.',
    'Hidden': 'Masquées',
    'Centre on origin': "Centrer sur l'origine",
    'Move the whole piece so that the middle of its bounding box sits on the origin.': "Déplace toute la pièce pour que le centre de sa boîte englobante soit sur l'origine.",
    'Set on the ground': 'Poser au sol',
    'Move the whole piece so that it is centred on the origin sideways and lengthways, and rests on the ground plane (lowest point at Z = 0).': "Déplace toute la pièce : centrée sur l'origine en largeur et en longueur, posée sur le plan du sol (point le plus bas à Z = 0).",
    'No SubD group to move': 'Aucun groupe SubD à déplacer',
    'Already there': 'Déjà en place',
    'Piece moved to the origin': "Pièce centrée sur l'origine",
    'Piece set on the ground': 'Pièce posée au sol',
    'Selected faces only': 'Faces sélectionnées seulement',
    'Stripes only on the faces selected in the cage (Shift+click adds faces); with no face selected, the whole piece.': 'Zébrures seulement sur les faces sélectionnées de la cage (Maj+clic en ajoute) ; sans face sélectionnée, toute la pièce.',
    'Import mesh…': 'Importer un maillage…',
    'Read an OBJ, PLY or OFF file straight into a SubD cage (polygons are kept, quads stay quads), with unit, up axis, turn, mirror and placement options.': "Lit un fichier OBJ, PLY ou OFF directement en cage SubD (les polygones sont gardés, les quads restent des quads), avec options d'unité, d'axe vertical, de rotation, de miroir et de placement.",
    'Export…': 'Exporter…',
    'Write the active SubD piece as OBJ or PLY: its cage, or the smooth surface.': 'Écrit la pièce SubD active en OBJ ou PLY : sa cage ou la surface lissée.',
    'Import a mesh as a SubD cage': 'Importer un maillage en cage SubD',
    'Auto (from the size)': "Auto (d'après la taille)",
    'Metres': 'Mètres',
    'Centimetres': 'Centimètres',
    'Millimetres': 'Millimètres',
    'Inches': 'Pouces',
    'Feet': 'Pieds',
    'Z is up (IngeTrazo)': 'Z vers le haut (IngeTrazo)',
    'Y is up (many modellers)': 'Y vers le haut (beaucoup de modeleurs)',
    'X is up': 'X vers le haut',
    'On the ground, centred': 'Au sol, centré',
    'Middle on the origin': "Milieu sur l'origine",
    'As in the file': 'Comme dans le fichier',
    'Mirror left-right (X)': 'Miroir gauche-droite (X)',
    'Flip the faces': 'Inverser les faces',
    'One SubD group per object of the file': 'Un groupe SubD par objet du fichier',
    'Points closer than this are joined into one.': 'Les points plus proches que cela sont fusionnés.',
    'Unit of the file': 'Unité du fichier',
    'Up axis': 'Axe vertical',
    'Turn about Z': 'Rotation autour de Z',
    'Scale': 'Échelle',
    'Placement': 'Placement',
    'Join points within': 'Souder les points à moins de',
    'Import': 'Importer',
    '{name}: {faces} faces, {points} points': '{name} : {faces} faces, {points} points',
    'unit guessed: {u}': 'unité devinée : {u}',
    'Size after import: {x} × {y} × {z}': 'Taille après import : {x} × {y} × {z}',
    'Could not read the file: {err}': 'Lecture du fichier impossible : {err}',
    'That mesh has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.': "Ce maillage a {v0} faces : une cage doit rester grossière (moins de {max_faces}). Simplifie-le d'abord.",
    'Imported {n} SubD group(s) from the file': '{n} groupe(s) SubD importé(s) depuis le fichier',
    'Export the SubD piece': 'Exporter la pièce SubD',
    'The cage (quads)': 'La cage (quads)',
    'The smooth surface': 'La surface lissée',
    'Write': 'Écrire',
    'Smoothing levels': 'Niveaux de lissage',
    'Format': 'Format',
    'Unit': 'Unité',
    'Export': 'Exporter',
    'No SubD group to export': 'Aucun groupe SubD à exporter',
    'Exported {n} faces to {name}': '{n} faces exportées vers {name}',
    'Length along X': 'Longueur selon X',
    'Type the length you want along X: the scale follows.': "Tape la longueur voulue selon X : l'échelle suit.",
    'Number of sides': 'Nombre de côtés',
    'Move by values': 'Déplacer par valeurs',
    'Whole piece': 'Pièce entière',
    'Handles and values act on the whole piece, even when points, edges or faces are selected. The handles also appear on the piece when you select it whole (triple-click).': 'Les poignées et les valeurs agissent sur toute la pièce, même si des points, arêtes ou faces sont sélectionnés. Les poignées apparaissent aussi sur la pièce quand vous la sélectionnez entière (triple-clic).',
    'Relative (move by)': 'Relatif (déplacer de)',
    'Absolute (go to)': 'Absolu (aller à)',
    'Relative: move by the typed amounts. Absolute: put the middle of the selection (or of the piece) at the typed coordinates.': 'Relatif : déplace des valeurs tapées. Absolu : met le milieu de la sélection (ou de la pièce) aux coordonnées tapées.',
    'Press Enter to move.': 'Entrée pour déplacer.',
    'Move': 'Déplacer',
    'Move until…': "Déplacer jusqu'à…",
    'Click a point, an edge or a face of another piece, of the model or of a sketch: the selection (or, for the whole piece, the point you first click on it) goes there. Esc cancels.': "Clique un point, une arête ou une face d'une autre pièce, du modèle ou d'une esquisse : la sélection (ou, pour la pièce entière, le point que tu cliques d'abord dessus) va là. Échap annule.",
    'Any direction': 'Toute direction',
    'Along X only': 'Selon X seulement',
    'Along Y only': 'Selon Y seulement',
    'Along Z only': 'Selon Z seulement',
    'Along one axis only, the piece slides until it reaches the coordinate of the target on that axis.': "Selon un seul axe, la pièce glisse jusqu'à la coordonnée de la cible sur cet axe.",
    'No SubD piece selected': 'Aucune pièce SubD sélectionnée',
    'whole piece (nothing selected)': 'pièce entière (rien de sélectionné)',
    'whole piece': 'pièce entière',
    '<b>Acts on:</b> {what}': '<b>Agit sur :</b> {what}',
    '<b>Acts on:</b> {n} point(s) of the selection': '<b>Agit sur :</b> {n} point(s) de la sélection',
    'Moved by {x}, {y}, {z}': 'Déplacé de {x}, {y}, {z}',
    'Click the point of the piece to bring (Esc cancels)': 'Clique le point de la pièce à amener (Échap annule)',
    'Click the target: a point, an edge or a face (Esc cancels)': 'Clique la cible : un point, une arête ou une face (Échap annule)',
    'Cancelled': 'Annulé',
    'Nothing to snap to here': 'Rien à accrocher ici',
    'Now click the target: a point, an edge or a face': 'Clique maintenant la cible : un point, une arête ou une face',
    'Point': 'Point',
    'Midpoint': 'Milieu',
    'Edge': 'Arête',
    'Face': 'Face',
    ' ({k} group(s) left without a partner)': ' ({k} groupe(s) sans partenaire)',
    'A group of faces closing on itself has no opening to bridge': "Un groupe de faces fermé sur lui-même n'a pas d'ouverture à relier",
    'A group of faces must have one simple contour (no hole, no pinch)': 'Un groupe de faces doit avoir un seul contour simple (ni trou, ni pincement)',
    'Bridge: select at least two separate faces or groups of faces': 'Pont : sélectionne au moins deux faces ou groupes de faces séparés',
    'Bridge: select faces': 'Pont : sélectionne des faces',
    'Grow F: select faces': 'Pousser F : sélectionne des faces',
    '{n} faces extruded with a separating edge': '{n} faces extrudées avec une arête de séparation',
    '{n} faces pulled along their normals': '{n} faces tirées le long de leurs normales',
    '{n} bridges made': '{n} ponts faits',
    'Separating edge (Ctrl)': 'Arête de séparation (Ctrl)',
    'Several faces selected: without it they are pulled along their normals (no new edge, the faces around follow); with it, or with Ctrl held, they are extruded as one block and a separating loop of edges is made along their contour.': "Plusieurs faces sélectionnées : sans cette option elles sont tirées le long de leurs normales (aucune arête nouvelle, les faces voisines suivent) ; avec elle, ou avec Ctrl maintenu, elles sont extrudées d'un bloc et une boucle d'arêtes de séparation est créée le long de leur contour.",
    'The groups touch each other: pick faces that do not share a point': 'Les groupes se touchent : choisis des faces qui ne partagent aucun point',
    'Palettes': 'Palettes',
    'SubD tools': 'Outils SubD',
    'SubD sketch': 'Esquisse SubD',
    'Put the palettes back at their first place': "Remettre les palettes à leur place d'origine",
    'The tool icons live in small floating palettes: drag them by their grip, flip them horizontal / vertical, close them here or with their cross.': "Les icônes d'outils sont dans de petites palettes flottantes : déplacez-les par leur poignée, passez-les en horizontal / vertical, fermez-les ici ou avec leur croix.",
    'Drag to move the palette': 'Glisser pour déplacer la palette',
    'Horizontal / vertical': 'Horizontal / vertical',
    'Close the palette (call it back from the SubD column)': 'Fermer la palette (la rappeler depuis la colonne SubD)',
    'Original size': "Taille d'origine",
    'Drag to change the number of lines, double-click: original size': "Glisser pour changer le nombre de lignes, double-clic : taille d'origine",
    'Float the palette': 'Rendre la palette flottante',
    'Dock in the toolbars': "Ancrer dans les barres d'outils",
    'cage kept ({n} faces)': 'cage conservée ({n} faces)',
    'Cage restored: {n} faces': 'Cage rétablie : {n} faces',
    "Reference images": "Images de référence",
    "Photos or plans placed on a view plane, to model over. Give each one its view and its real width.": "Photos ou plans posés sur un plan de vue, pour modéliser par-dessus. Donne à chacune sa vue et sa largeur réelle.",
    "Add image…": "Ajouter une image…",
    "Remove": "Retirer",
    "Side (profile)": "Profil",
    "Top (plan)": "Dessus",
    "Front": "Face",
    "Rear": "Arrière",
    "View": "Vue",
    "Left edge": "Bord gauche",
    "Bottom edge": "Bord bas",
    "Plane offset": "Décalage du plan",
    "Moves the picture's plane along its normal.": "Déplace le plan de l'image le long de sa normale.",
    "Opacity": "Opacité",
    "Flip": "Inverser",
    "Visible": "Visible",
    "Lock": "Verrouiller",
    "Center on the symmetry axis": "Centrer sur l'axe de symétrie",
    "Puts the picture's middle on the origin, sideways (and lengthways for a plan).": "Place le milieu de l'image sur l'origine, dans le sens de la largeur (et de la longueur pour un plan).",
    "Could not read the image.": "Impossible de lire l'image.",
    "Tools": "Outils",
    "Show or hide the tool icons.": "Affiche ou masque les icônes des outils.",
    "Length": "Longueur",
    "Keep proportions": "Garder les proportions",
    "Snap to the other pictures": "Aimanter aux autres images",
    "While you drag a picture, its edges and middle line up with those of the other pictures and with the origin.": "Quand tu fais glisser une image, ses bords et son milieu s'alignent sur ceux des autres images et sur l'origine.",
    "-Y side": "Côté -Y",
    "+Y side": "Côté +Y",
    "Middle": "Milieu",
    "Bottom": "Bas",
    "Top": "Haut",
    "-X end": "Bout -X",
    "+X end": "Bout +X",
    "Puts this picture's plane at the {where} of the other pictures' box.": "Place le plan de cette image au {where} de la boîte des autres images.",
    "low end": "bas",
    "middle": "milieu",
    "high end": "haut",
    "No other picture gives a box to place it in.": "Aucune autre image ne donne de boîte pour la placer.",
    'Up to': "Jusqu'à",
    'Place the handle': 'Placer la poignée',
    'Orient the handle': 'Orienter la poignée',
    'World axes': 'Axes du monde',
    'Click an arrow of the handle (optional), then a point, an edge or a face: the selection travels until its handle reaches it. The distance stays in the value box.': "Cliquez une flèche de la poignée (facultatif), puis un point, une arête ou une face : la sélection avance jusqu'à ce que sa poignée l'atteigne. La distance reste dans la case de valeur.",
    'Click a point, an edge or a face: the handles sit there, and turning goes round it.': "Cliquez un point, une arête ou une face : les poignées s'y placent, et la rotation se fait autour.",
    'Click an edge: the red arrow follows it. Click a face: the blue arrow goes along its normal.': 'Cliquez une arête : la flèche rouge la suit. Cliquez une face : la flèche bleue suit sa normale.',
    'The handle back in the middle of the selection, along X, Y and Z.': 'La poignée revient au milieu de la sélection, selon X, Y et Z.',
    'Handle back on the world axes': 'Poignée remise sur les axes du monde',
    'Click an arrow of the handle to go along it, or the target directly (Esc cancels)': 'Cliquez une flèche de la poignée pour aller selon elle, ou directement la cible (Échap annule)',
    'Click where the handle goes: a point, an edge or a face (Esc cancels)': 'Cliquez où va la poignée : un point, une arête ou une face (Échap annule)',
    'Click an edge or a face to turn the handle onto it (Esc cancels)': 'Cliquez une arête ou une face pour y orienter la poignée (Échap annule)',
    'Along {axis}: now click the target': 'Selon {axis} : cliquez maintenant la cible',
    'Click an edge or a face to orient the handle': 'Cliquez une arête ou une face pour orienter la poignée',
    'Handle placed: {what}': 'Poignée placée : {what}',
    'Handle turned onto: {what}': 'Poignée orientée : {what}',
    'Select something on the piece first': "Sélectionnez d'abord quelque chose sur la pièce",
    '{what} - type a value to change it': '{what} - tapez une valeur pour la changer',
    'Ctrl: extruding a new block': "Ctrl : extrusion d'un nouveau bloc",
    'Pulling': 'Tirer',
    'Pulled': 'Tiré',
    'More': 'Plus',
    'Join, convert, import, export, reference images, zebra stripes, smoothing, finish...': 'Joindre, convertir, importer, exporter, images de référence, zébrures, lissage, terminer…',
    'Full column': 'Colonne complète',
    'Show every setting of the panel, as before. Unticked, the column keeps only what the selection needs; the rest is under More and in the right-click menu.': 'Affiche tous les réglages du panneau, comme avant. Décochée, la colonne ne garde que ce dont la sélection a besoin ; le reste est sous Plus et dans le menu du clic droit.',
    'Convert the selected group to SubD': 'Convertir le groupe sélectionné en SubD',
    'Reference images…': 'Images de référence…',
    'Select a group in the model first': "Sélectionnez d'abord un groupe dans le modèle",
    'Show or hide the cage': 'Afficher ou masquer la cage',
    'Sketch tools (their own palette)': "Outils d'esquisse (leur propre palette)",
    'More: join, convert, import, export, smoothing, zebra stripes, reference images...': 'Plus : joindre, convertir, importer, exporter, lissage, zébrures, images de référence…',
    'Finish: keep the smooth surface as an ordinary group (the cage stays stored in it)': 'Terminer : garde la surface lisse comme un groupe ordinaire (la cage y reste stockée)',
    'Off (the default): every edge rounds, as in the modeller the cage comes from. On: edges where two faces meet at more than this angle stay sharp (useful for a boxy CAD mesh).': "Décoché (par défaut) : toutes les arêtes s'arrondissent, comme dans le modeleur d'où vient la cage. Coché : les arêtes où deux faces forment plus que cet angle restent vives (utile pour un maillage de CAO en boîte).",
    'Check the unit': "Vérifiez l'unité",
    '{n} sides': '{n} côtés',
    '{n} segments': '{n} segments',
    'A length, two sizes (600;400) or a number of sides (8s); Enter applies, Esc cancels': 'Une longueur, deux tailles (600;400) ou un nombre de côtés (8s) ; Entrée applique, Échap annule',
    'This tool takes clicks only': 'Cet outil se règle au clic seulement',
    'Click the first point, then type the value': 'Cliquez le premier point, puis tapez la valeur',
    '{n} pieces copied': '{n} pièces copiées',
    '{n} pieces turned {a}°': '{n} pièces tournées de {a}°',
    '{n} pieces moved {v} - type a value to change it': '{n} pièces déplacées de {v} - tapez une valeur pour la changer',
    'Piece copied - type a value to change the distance': 'Pièce copiée - tapez une valeur pour changer la distance',
    'Surface made between the two edges: {n} faces added': 'Surface créée entre les deux bords : {n} faces ajoutées',
    'Each edge must have at least one segment': 'Chaque bord doit avoir au moins un segment',
    'The two edges must not touch': 'Les deux bords ne doivent pas se toucher',
    'Loft: select two or more faces, or two open edges (click one, Shift+click the others)': "Loft : sélectionnez deux faces ou plus, ou deux bords ouverts (cliquez l'un, Maj+clic sur les autres)",
    'Select: whole pieces': 'Sélection : pièces entières',
    "A selection box picks whole pieces (IngeTrazo's own selection).": "Un cadre de sélection prend des pièces entières (la sélection d'IngeTrazo).",
    'Select: points': 'Sélection : points',
    'A selection box, a lasso or the brush picks points of the cage.': 'Un cadre, un lasso ou le pinceau prend des points de la cage.',
    'Select: edges': 'Sélection : arêtes',
    'A selection box, a lasso or the brush picks edges of the cage.': 'Un cadre, un lasso ou le pinceau prend des arêtes de la cage.',
    'Select: faces': 'Sélection : faces',
    'A selection box, a lasso or the brush picks faces of the cage.': 'Un cadre, un lasso ou le pinceau prend des faces de la cage.',
    'Select: sketch curves': "Sélection : courbes d'esquisse",
    'A selection box, a lasso or the brush picks sketch curves (to extrude, fill or loft them together).': "Un cadre, un lasso ou le pinceau prend des courbes d'esquisse (pour les extruder, combler ou relier ensemble).",
    'Selection box': 'Cadre de sélection',
    'Drag left to right: what lies wholly inside. Right to left: what it touches too.': "De gauche à droite : ce qui est entièrement dedans. De droite à gauche : aussi ce qu'il touche.",
    'Lasso': 'Lasso',
    'Draw a loop round what to pick.': "Tracez une boucle autour de ce qu'il faut prendre.",
    'Brush': 'Pinceau',
    'Paint over what to pick.': "Peignez sur ce qu'il faut prendre.",
    'Shift adds to the selection, Ctrl takes away.': 'Maj ajoute à la sélection, Ctrl retire.',
    '{n} {what} selected': '{n} {what} sélectionné(e)s',
    'points': 'points',
    'edges': 'arêtes',
    'faces': 'faces',
    '{n} curves chosen (Shift adds, Ctrl removes)': '{n} courbes choisies (Maj ajoute, Ctrl retire)',
    'Column': 'Colonne',
    'Choose what the column shows: tick the blocks you want (for example only Sketch and Reference images).': 'Choisir ce que la colonne affiche : cochez les blocs voulus (par exemple seulement Esquisse et Images de référence).',
    'Tool settings and Apply': "Réglages de l'outil et Appliquer",
    'Palette choice': 'Choix des palettes',
    'Selection on the skin, cage, symmetry, soft': 'Sélection sur la peau, cage, symétrie, doux',
    'Show everything': 'Tout afficher',
    'Simple column': 'Colonne simple',
    'control points': 'points de contrôle',
    'Isolate the selection': 'Isoler la sélection',
    'Sew the isolated zone back': 'Recoudre la zone isolée',
    'Select the faces to isolate first (click, box, lasso or brush)': "Sélectionnez d'abord les faces à isoler (clic, cadre, lasso ou pinceau)",
    'That is the whole piece: select only a part of it': "C'est la pièce entière : sélectionnez-en seulement une partie",
    'isolated': 'isolé',
    'Zone isolated: {n} faces (the rest, {m} faces, waits beside it). Work on it, then More ▸ Sew the isolated zone back': 'Zone isolée : {n} faces (le reste, {m} faces, attend à côté). Travaillez dessus, puis Plus ▸ Recoudre la zone isolée',
    'No isolated zone here': 'Pas de zone isolée ici',
    'Sewn back, but {k} of the {n} seam points had moved and stay apart (Ctrl+Z to go back to the isolated zone)': 'Recousue, mais {k} des {n} points de la couture avaient bougé et restent séparés (Ctrl+Z pour revenir à la zone isolée)',
    'Sewn back: one piece again ({n} faces)': 'Recousue : une seule pièce à nouveau ({n} faces)',
    'Subdivision steps the surface is built with. Auto keeps it light; each step multiplies the triangles by 4.': 'Nombre de subdivisions de la surface. Auto la garde légère ; chaque niveau multiplie les triangles par 4.',
    'Smoothing level': 'Niveau de lissage',
    'Show the cage after import': "Afficher la cage après l'import",
    'light, adapted to the size': 'léger, adapté à la taille',
    '≈ {n} triangles': '≈ {n} triangles',
    'slow': 'lent',
    'No SubD piece here: choose Pieces to select ordinary groups': 'Pas de pièce SubD ici : choisissez Pièces pour sélectionner des groupes ordinaires',
    '{n} pieces selected': '{n} pièce(s) sélectionnée(s)',
    'Nothing selected: the lasso must hold a whole piece': 'Rien de sélectionné : le lasso doit entourer une pièce entière',
    'Hide the others': 'Cacher les autres',
    'Hide this one': 'Cacher celui-ci',
    'Show all': 'Afficher tout',
    'Other groups hidden (Show all brings them back)': 'Autres groupes cachés (Afficher tout les fait revenir)',
    'Piece hidden (Show all brings it back)': 'Pièce cachée (Afficher tout la fait revenir)',
    'Everything shown': 'Tout est affiché',
    '0 (the cage itself, fastest)': '0 (la cage elle-même, le plus rapide)',
    'Brush size: {n} px ([ and ] to change it)': 'Taille du pinceau : {n} px ([ et ] pour la changer)',
    'Select through': 'Sélectionner à travers',
    'On: the box, the lasso and the brush also take what is hidden behind (the far side of an arm). Off: only what you see.': "Activé : le cadre, le lasso et le pinceau prennent aussi ce qui est caché derrière (l'autre côté d'un bras). Désactivé : seulement ce que vous voyez.",
    'Select through: on': 'Sélection à travers : activée',
    'Select through: off': 'Sélection à travers : désactivée',
    'rest': 'reste',
    'Select the faces to work on first (click, box, lasso or brush)': "Sélectionnez d'abord les faces à travailler (clic, cadre, lasso ou pinceau)",
    'Work zone: {n} faces to edit (the rest of the piece stays as it is). More ▸ End the work zone when done': "Zone de travail : {n} faces à modifier (le reste de la pièce reste tel quel). Plus ▸ Fin de la zone de travail quand c'est fini",
    'No work zone here': 'Pas de zone de travail ici',
    'Work zone ended: the whole piece again ({n} faces)': 'Zone de travail terminée : la pièce entière à nouveau ({n} faces)',
    'End the work zone': 'Fin de la zone de travail',
    'Work on the selection': 'Travailler sur la sélection',
    'Select points, edges or faces to pull': 'Sélectionnez des points, arêtes ou faces à tirer',
    "{n} points pulled along the surface's normal": '{n} points tirés selon la normale de la surface',
    'Moving the curves': 'Déplacement des courbes',
    'Turning the curves': 'Rotation des courbes',
    'Pulling the curves into a surface': 'Les courbes tirées en surface',
    '{n} curves moved': '{n} courbe(s) déplacée(s)',
    '{n} curves turned': '{n} courbe(s) tournée(s)',
    '{n} curves copied': '{n} courbe(s) copiée(s)',
    'Piece deleted — Ctrl+Z brings it back': 'Pièce supprimée — Ctrl+Z la fait revenir',
    'The other piece joined this one, so both can be worked on together (Ctrl+Z to undo)': "L'autre pièce a rejoint celle-ci, pour les travailler ensemble (Ctrl+Z pour annuler)",
    'Close the volume': 'Fermer le volume',
    'No flat opening to close: select the edges of an opening and use Close or Bridge': "Aucune ouverture plane à fermer : sélectionnez les arêtes d'une ouverture et utilisez Fermer ou Relier",
    '{n} lids put on the openings': '{n} couvercle(s) posé(s) sur les ouvertures',
    '{n} not flat left open (Close or Bridge on their edges)': '{n} non plane(s) laissée(s) ouverte(s) (Fermer ou Relier sur leurs arêtes)',
    'the piece is a closed volume': 'la pièce est un volume fermé',
    'part': 'partie',
    'No opening could be closed cleanly here: try Bridge on its edges': 'Aucune ouverture ne peut être fermée proprement ici : essayez Relier sur ses arêtes',
    '{n} left open (Bridge on their edges)': '{n} laissée(s) ouverte(s) (Relier sur leurs arêtes)',
    'Scaled {f} - type a factor or a size to change it': "Mis à l'échelle {f} - tapez un facteur ou une taille pour le changer",
    '{n} pieces scaled {f}': "{n} pièces mises à l'échelle {f}",
    'Move: drag a coloured tip to slide the selection along that axis.\nScale: drag a small square on an arrow to stretch along that axis, or the white square in the middle to scale every way, about the middle of the selection (Alt: about the anchor point; Ctrl: steps of 5 %); type a factor (1.5, 150%) or a size with its unit.\nRotate: drag a coloured ring to turn the selection around that axis (hold Ctrl to snap to 15 degrees).\nBoth are shown by default; pick one to keep the view clear.': 'Déplacer : tirer une pointe colorée pour faire glisser la sélection le long de cet axe.\nÉchelle : tirer un petit carré sur une flèche pour étirer le long de cet axe, ou le carré blanc au centre pour agrandir ou réduire dans tous les sens, autour du milieu de la sélection (Alt : autour du point d\'ancrage ; Ctrl : pas de 5 %) ; taper un facteur (1,5, 150%) ou une taille avec son unité.\nTourner : tirer un anneau coloré pour tourner la sélection autour de cet axe (Ctrl : pas de 15 degrés).\nLes deux sont affichés par défaut ; en choisir un pour dégager la vue.',
    'Ctrl+Alt: extruding each face along its own normal': 'Ctrl+Alt : extrusion de chaque face selon sa propre normale',
    '{n} faces extruded each along its own normal': '{n} faces extrudées chacune selon sa normale',
    'Pick a sketch line as the axis…': "Choisir une ligne d'esquisse comme axe…",
    'Mirror: click a sketch line (the mirror runs along it), or press X, Y or Z for the plane X = 0, Y = 0 or Z = 0 — Esc cancels': "Symétrie : cliquez une ligne d'esquisse (le miroir passe par elle), ou X, Y ou Z pour le plan X = 0, Y = 0 ou Z = 0 — Échap annule",
    'Revolve: click a sketch line (the axis), or press X, Y or Z for a world axis through the origin — Esc cancels': "Révolution : cliquez une ligne d'esquisse (l'axe), ou X, Y ou Z pour un axe passant par l'origine — Échap annule",
    'No sketch line there: click a line, or press X, Y or Z': "Pas de ligne d'esquisse ici : cliquez une ligne, ou X, Y ou Z",
    'That line crosses the sketch plane: pick a line lying in it': "Cette ligne traverse le plan d'esquisse : choisissez une ligne contenue dans ce plan",
    '{n} pts': '{n} pts',
    '{n} points — + / - to change': '{n} points — + / - pour changer',
    'Copy of the selected curve reflected across a line: click a sketch line in the view, or press X, Y or Z for the plane X = 0, Y = 0 or Z = 0.': "Copie de la courbe choisie, en miroir par rapport à une ligne : cliquez une ligne d'esquisse dans la vue, ou X, Y ou Z pour le plan X = 0, Y = 0 ou Z = 0.",
    'Turn the selected curve around an axis: click a sketch line in the view, or press X, Y or Z for a world axis through the origin (a wheel, a rim, a body of revolution). Angle and segments: see Values.': "Fait tourner la courbe choisie autour d'un axe : cliquez une ligne d'esquisse dans la vue, ou X, Y ou Z pour un axe passant par l'origine (une roue, une jante, un corps de révolution). Angle et segments : voir Valeurs.",
    'Click to drop a point: on a face, an edge or a point of a piece or of the model, on a sketch line, or on the working plane. Move until snaps to it.': "Cliquez pour poser un point : sur une face, une arête ou un point d'une pièce ou du modèle, sur une ligne d'esquisse, ou sur le plan de travail. Déplacer jusqu'à s'y accroche.",
    'Point dropped on: {what}': 'Point posé sur : {what}',
    'the working plane': 'le plan de travail',
    'SubD surface': 'surface SubD',
    '{name} no longer follows its curve: its faces were changed': '{name} ne suit plus sa courbe : ses faces ont été modifiées',
    'The axis line is gone': "La ligne d'axe n'existe plus",
    'Select closed curves on at least two of the Top, Side and Front planes (Ctrl-click in the list).': 'Sélectionnez des courbes fermées sur au moins deux des plans Dessus, Côté et Face (Ctrl+clic dans la liste).',
    '{n} curve(s) deleted': '{n} courbe(s) supprimée(s)',
    'Type the value; Tab goes to the next one (size, points, sides), Enter applies, Esc cancels': 'Tapez la valeur ; Tab passe à la suivante (taille, points, côtés), Entrée applique, Échap annule',
    'Paint over what to pick. Its size: Ctrl + mouse wheel, or + / - (also [ and ]).': "Peignez sur ce qu'il faut prendre. Sa taille : Ctrl + molette, ou + / - (aussi [ et ]).",
    'Brush size: {n} px (Ctrl + wheel, + / - or [ ] to change it)': 'Taille du pinceau : {n} px (Ctrl + molette, + / - ou [ ] pour la changer)',
    'Scaling the curves (Alt: about the middle of the handles)': "Mise à l'échelle des courbes (Alt : autour du centre des poignées)",
    '{n} curves scaled': "{n} courbes mises à l'échelle",
    'Point deleted ({n} left)': 'Point supprimé (il en reste {n})',
    'Nothing selected': 'Rien de sélectionné',
    'Drag a point to move it, drag a selected curve to move it whole; click a curve to select it. Delete: the clicked point (in red), else the selected curve.': 'Glissez un point pour le déplacer, glissez une courbe choisie pour la déplacer entière ; cliquez une courbe pour la choisir. Suppr : le point cliqué (en rouge), sinon la courbe choisie.',
    'Drawing on the SubD surface': 'Dessin sur la surface SubD',
    'Most of it is off the SubD surface: drawn on its plane': "L'essentiel sort de la surface SubD : dessiné sur son plan",
    'Sheet of {n} faces pulled into a closed volume': 'Feuille de {n} faces tirée en volume fermé',
    'Cut: click the curve where to cut it (it snaps to its middle near it) — Enter: the middle of the chosen curve — Esc cancels': 'Couper : cliquez la courbe là où la couper (près de son milieu, elle se cale au milieu) — Entrée : le milieu de la courbe choisie — Échap annule',
    'Nothing to cut there (an end of the curve)': 'Rien à couper ici (une extrémité de la courbe)',
    'Cut: drag the new point, or its arrows to move it along X, Y or Z': 'Coupée : tirez le nouveau point, ou ses flèches pour le déplacer selon X, Y ou Z',
    'No sketch curve there: click on a curve': "Pas de courbe d'esquisse ici : cliquez sur une courbe",
    'Middle': 'Milieu',
    'Moving the point along {v0}': 'Déplacement du point selon {v0}',
    'Cut a curve in two where you click it (near its middle: the middle; Enter: the middle). The new point gets X, Y, Z arrows.': 'Coupe une courbe en deux là où vous la cliquez (près du milieu : au milieu ; Entrée : au milieu). Le nouveau point reçoit des flèches X, Y, Z.',
    '{n} lids put along the guide curve': '{n} couvercles posés le long de la courbe guide',
    'Loop of {n} edges': 'Boucle de {n} arêtes',
    'Loop of {n} faces': 'Boucle de {n} faces',
    'Shift+double-click adds a loop': 'Maj+double-clic ajoute une boucle',
    '{n} joined curves chosen (Shift+double-click adds)': '{n} courbes reliées choisies (Maj+double-clic ajoute)',
    'Extract the curves (sketch)': 'Extraire les courbes (esquisse)',
    'Select edges (double-click: a loop) or faces first': "Sélectionnez d'abord des arêtes (double-clic : une boucle) ou des faces",
    'SubD curve': 'Courbe SubD',
    '{n} sketch curves taken from the piece (chosen)': "{n} courbes d'esquisse tirées de la pièce (choisies)",
    'A closed curve has no end to weld.': "Une courbe fermée n'a pas d'extrémité à souder.",
    '{n} curves welded into one': '{n} courbes soudées en une seule',
    'closed': 'fermée',
    'Join the selected curve to the curves whose ends are within this distance of its own. With several curves chosen: those are joined end to end (small gaps closed).': 'Joint la courbe choisie aux courbes dont les extrémités sont à moins de cette distance des siennes. Avec plusieurs courbes choisies : celles-ci sont jointes bout à bout (petits écarts refermés).',
    'Other curves hidden (Show all curves brings them back)': 'Autres courbes masquées (Afficher toutes les courbes les ramène)',
    'All sketch curves shown': "Toutes les courbes d'esquisse affichées",
    'Hide the other curves': 'Masquer les autres courbes',
    'Hide these curves': 'Masquer ces courbes',
    'Show all curves': 'Afficher toutes les courbes',
    'Fewer control points': 'Moins de points de contrôle',
    'The chosen curves become smooth curves through that many control points, evenly spread (a curve taken from a piece is light to edit then). Live preview while you type.': "Les courbes choisies deviennent des courbes lisses passant par ce nombre de points de contrôle, répartis régulièrement (une courbe extraite d'une pièce devient légère à modifier). Aperçu en direct pendant la saisie.",
    'Control points': 'Points de contrôle',
    '{n} curves now have {k} control points': '{n} courbes ont maintenant {k} points de contrôle',
    'Copied {n} curves of the piece: Ctrl+V pastes them as sketch curves': "{n} courbes de la pièce copiées : Ctrl+V les colle en courbes d'esquisse",
    'Copied {n} sketch curves: Ctrl+V pastes a copy': "{n} courbes d'esquisse copiées : Ctrl+V en colle une copie",
    'Pasted {n} sketch curves (chosen)': "{n} courbes d'esquisse collées (choisies)",
    'Keep the symmetry': 'Garder la symétrie',
    'Mirror: the copy stays the mirror of its curve, both ways, until you lift it (right-click on the curve).': "Symétrie : la copie reste le miroir de sa courbe, dans les deux sens, jusqu'à ce que vous leviez le lien (clic droit sur la courbe).",
    'Lift the symmetry': 'Lever la symétrie',
    'Symmetry lifted ({n})': 'Symétrie levée ({n})',
    'No kept symmetry on these curves': 'Aucune symétrie gardée sur ces courbes',
    'Number of points of the selected curve, spread evenly along it (a control-point curve keeps its smooth shape).': 'Nombre de points de la courbe sélectionnée, répartis régulièrement (une courbe à points de contrôle reste lisse).',
    'Control points in a circle': "Points de contrôle d'un cercle",
    'Circles, ellipses and arcs are smooth curves with this many control points for a full turn (light to make SubD from).': 'Cercles, ellipses et arcs sont des courbes lisses avec ce nombre de points de contrôle pour un tour complet (légères pour en faire des SubD).',
    'Symmetry on — {n} points have no mirror point and move alone: right-click ▸ Make symmetric': "Symétrie activée — {n} points n'ont pas de point miroir et bougent seuls : clic droit ▸ Rendre symétrique",
    'Make symmetric (keep this side)': 'Rendre symétrique (garder ce côté)',
    'Nothing to make symmetric': 'Rien à rendre symétrique',
    '{n} points made symmetric': '{n} points rendus symétriques',
    '{n} points too far from any mirror point were left': '{n} points trop loin de tout point miroir ont été laissés',
    'Booleans: make the first piece active, then right-click the second one': 'Booléennes : rends la première pièce active, puis clic droit sur la seconde',
    'Booleans: refine the cages {n}×': 'Booléennes : affiner les cages {n}×',
    'Close the cut': 'Refermer la coupe',
    'Cut and booleans': 'Coupe et booléennes',
    'Cut with the plane of the selected face': 'Couper avec le plan de la face sélectionnée',
    'Cut with the sketch plane': "Couper avec le plan d'esquisse",
    'Cut «{a}» with «{b}»': 'Couper «{a}» avec «{b}»',
    'Cut: one side kept': 'Coupe : un côté gardé',
    'Cut: {n} pieces': 'Coupe : {n} pièces',
    'Intersection done': 'Intersection faite',
    'Intersection of «{a}» and «{b}»': 'Intersection de «{a}» et «{b}»',
    'Keep both sides': 'Garder les deux côtés',
    'Keep the back side': 'Garder le côté arrière',
    'Keep the front side': 'Garder le côté avant',
    'Keep the second piece': 'Garder la seconde pièce',
    'Options': 'Options',
    'Select a face first': "Sélectionne d'abord une face",
    'Sharp seam': 'Jonction vive',
    'Smooth seam': 'Jonction lisse',
    'Softened seam': 'Jonction adoucie',
    'Subtraction done': 'Soustraction faite',
    'The boolean failed': 'La booléenne a échoué',
    'The cut failed': 'La coupe a échoué',
    'The plane does not cross the piece': 'Le plan ne traverse pas la pièce',
    'The two pieces do not cross': 'Les deux pièces ne se croisent pas',
    'Union done': 'Union faite',
    'Union of «{a}» and «{b}»': 'Union de «{a}» et «{b}»',
    'the result is not closed': "le résultat n'est pas fermé",
    '{n} small crossings could not be cut': "{n} petits croisements n'ont pas pu être coupés",
    '«{a}» minus «{b}»': '«{a}» moins «{b}»',
    '«{b}» does not go right through «{a}»': '«{b}» ne traverse pas entièrement «{a}»',
    'Booleans: refine the cages when light (auto)': 'Booléennes : affiner les cages légères (auto)',
    'First click the piece to keep, then the second piece.': "Clique d'abord la pièce à garder, puis la seconde pièce.",
    'Cut the active piece with the sketch plane (the plane of the selected face if a face is selected). Options on the arrow.': "Couper la pièce active avec le plan d'esquisse (le plan de la face sélectionnée si une face est sélectionnée). Options sur la flèche.",
    'Union of the two pieces': 'Union des deux pièces',
    'Subtraction: the first piece minus the second': 'Soustraction : la première pièce moins la seconde',
    'Intersection: only what the two pieces share': 'Intersection : seulement ce que les deux pièces ont en commun',
    'Cut the first piece with the second one (a piece or an open surface): two pieces': 'Couper la première pièce avec la seconde (une pièce ou une surface ouverte) : deux pièces',
    'Booleans: click the first piece, then the second one': 'Booléennes : clique la première pièce, puis la seconde',
    'Click the icon, then the pieces: the active piece (or the first one clicked) is kept, the next one clicked is the second. Esc cancels.': "Clique l'icône, puis les pièces : la pièce active (ou la première cliquée) est gardée, la suivante cliquée est la seconde. Échap annule.",
    '{op}: click the first piece (the one kept) — Esc cancels': '{op} : clique la première pièce (celle qui est gardée) — Échap annule',
    '{op}: «{a}» is the first piece — click the second piece (Esc cancels)': '{op} : «{a}» est la première pièce — clique la seconde pièce (Échap annule)',
    'Union': 'Union',
    'Subtraction': 'Soustraction',
    'Intersection': 'Intersection',
    'Cut with a piece': 'Couper avec une pièce',
    'Choose a sketch curve first': "Choisis d'abord une courbe d'esquisse",
    'No SubD piece to cut': 'Aucune pièce SubD à couper',
    'The curve does not cut the piece right through': 'La courbe ne coupe pas la pièce de part en part',
    'The curve does not cross the piece': 'La courbe ne traverse pas la pièce',
    'Cut along the curve: {n} pieces': 'Coupe le long de la courbe : {n} pièces',
    'New edges along {n} curves': 'Nouvelles arêtes le long de {n} courbes',
    'Cut along the chosen curve (pieces)': 'Couper le long de la courbe choisie (pièces)',
    'Knife along the chosen curve (new edges)': 'Couteau le long de la courbe choisie (nouvelles arêtes)',
    'Knife: new edges on the active piece along the chosen sketch curve (drawn on the piece or seen through it); the piece stays one piece': "Couteau : nouvelles arêtes sur la pièce active le long de la courbe d'esquisse choisie (dessinée sur la pièce ou vue à travers) ; la pièce reste une seule pièce",
    'Knife: crease the new edges': 'Couteau : arêtes vives sur les nouvelles arêtes',
    'Cut the active piece: along the chosen sketch curve, else with the plane of the selected face, else with the sketch plane. Options on the arrow.': "Couper la pièce active : le long de la courbe d'esquisse choisie, sinon avec le plan de la face sélectionnée, sinon avec le plan d'esquisse. Options sur la flèche.",
    'Knife': 'Couteau',
    'Cut along a curve': "Couper le long d'une courbe",
    '{op}: click the sketch curve — Esc cancels': "{op} : clique la courbe d'esquisse — Échap annule",
    '{op}: click the piece to cut — Esc cancels': '{op} : clique la pièce à couper — Échap annule',
    'Knife: new edges on the piece where the sketch curve crosses it (one point on each cage edge crossed); the piece stays one piece. Click the icon, then the curve and the piece if they are not chosen yet.': "Couteau : nouvelles arêtes sur la pièce là où la courbe d'esquisse la traverse (un point sur chaque arête de cage traversée) ; la pièce reste une seule pièce. Clique l'icône, puis la courbe et la pièce si elles ne sont pas déjà choisies.",
    '{op}: «{a}» is the piece to cut — click the piece or the sketch curve that cuts it (Esc cancels)': "{op} : «{a}» est la pièce à couper — clique la pièce ou la courbe d'esquisse qui la coupe (Échap annule)",
    'Cut a piece in two: click it, then the piece, open surface or sketch curve that cuts it': "Couper une pièce en deux : clique-la, puis la pièce, la surface ouverte ou la courbe d'esquisse qui la coupe",
    'New edges along {n} curves (the piece stays whole — to cut it in two, use Cut a piece in two)': 'Nouvelles arêtes le long de {n} courbes (la pièce reste entière — pour la couper en deux, utilise Couper une pièce en deux)',
    'Knife: new edges on the piece where the sketch curve crosses it (one point on each cage edge crossed); the piece stays whole (it is not cut in two). Click the icon, then the curve, then the piece.': "Couteau : nouvelles arêtes sur la pièce là où la courbe d'esquisse la traverse (un point sur chaque arête de cage traversée) ; la pièce reste entière (elle n'est pas coupée en deux). Clique l'icône, puis la courbe, puis la pièce.",
    'Cut a piece in two': 'Couper une pièce en deux',
    '{n} curves moved with it': '{n} courbes déplacées avec',
    '{n} pieces and {c} curves selected': '{n} pièces et {c} courbes sélectionnées',
    'cage made {n}x denser so the edges follow the curve': 'cage densifiée {n} fois pour que les arêtes suivent la courbe',
    '{op}: click the profile (a closed curve) — Esc cancels': '{op} : clique le profil (une courbe fermée) — Échap annule',
    '{op}: click the path — Esc cancels': '{op} : clique le chemin — Échap annule',
    '{op}: click the curve — Esc cancels': '{op} : clique la courbe — Échap annule',
    '{op}: click the curves, in order ({n} of at least {lo}) — Esc cancels': '{op} : clique les courbes, dans l’ordre ({n} sur au moins {lo}) — Échap annule',
    '{op}: {n} curves — click more, or Enter / right-click to build (a click on a chosen curve takes it back; Esc cancels)': '{op} : {n} courbes — clique-en d’autres, ou Entrée / clic droit pour construire (un clic sur une courbe choisie la retire ; Échap annule)',
    'The profile must be a closed curve': 'Le profil doit être une courbe fermée',
    'Not enough curves': 'Pas assez de courbes',
    'Option: dragging a copy': 'Option : copie en cours de déplacement',
    'All {n} faces selected: Option + drag a move handle copies the piece': 'Les {n} faces sont sélectionnées : Option + tirer une poignée de déplacement copie la pièce',
}
