# Changelog

## 1.5 (trial)

- A curve drawn on a SubD piece whose symmetry is on gets its mirror curve on the other side (kept in symmetry), and pulling or extruding a curve drawn on a piece goes straight out of the surface (along the surface normal under each point), with the yellow arrow pointing that way. / Une courbe dessinée sur une pièce symétrique a son miroir ; son extrusion sort de la surface.
- Symmetry on a cage that is not quite symmetric (a piece made from curves, a turned curve…): turning it on says how many points have no mirror point, and right-click ▸ Make symmetric (keep this side) gives each one its exact mirror, so edits mirror again. / Symétrie sur une cage presque symétrique : le nombre de points sans miroir est indiqué, et « Rendre symétrique » les corrige.
- Circles, ellipses and arcs are drawn as smooth control-point curves (8 control points for a full turn by default) instead of 24-segment polylines: a loft or an extrusion of circles gives a light, round cage. / Cercles, ellipses et arcs sont des courbes lisses à points de contrôle (8 par tour) au lieu de polylignes.
- Sketch curves turn in 3D: a ring about each axis on the curve handles (Ctrl: steps of 15°, then type the exact angle). A curve turned out of its plane goes to the plane it now lies in, and Extrude follows its own tilted plane. / Les courbes d'esquisse tournent en 3D : un anneau par axe, angle exact à taper ; l'extrusion suit leur plan incliné.
- The Points box on a control-point curve sets its number of control points and keeps it smooth (as Fewer control points does), instead of turning it into a polyline; a polyline keeps its kept mirror. / Le champ Points d'une courbe à points de contrôle règle leur nombre et la garde lisse.
- A flipped piece made from curves stays flipped when its curves change (it was made again with the curve's own side out). / Une pièce retournée le reste quand ses courbes changent.
- Lifting the symmetry of curves also frees the mirror pieces made from them: each piece then follows its own curves. Lifting it on a piece keeps the curves tied but stops mirroring cage edits. / Lever la symétrie des courbes libère aussi les pièces miroirs : chacune suit ses propres courbes.
- Copies of curves kept in symmetry (move with Ctrl, Ctrl+C / Ctrl+V) keep it: a copy gets its own kept mirror, a curve copied with its mirror stays tied to that copy, and the originals are never moved by the copies. Lofting the sections of one side then makes the piece and its mirror. / Les copies de courbes symétriques gardent leur symétrie : chaque copie a son miroir, et un loft des sections d'un côté donne la pièce et son miroir.
- Loft, sweep and revolve of control-point curves: one cage point per control point (8 control points give 8 points per curve, not one per drawn segment), and the strip's corners reach the curves' ends. / Loft, balayage et révolution de courbes à points de contrôle : un point de cage par point de contrôle.
- A piece made from curves keeps following them after an extrusion or other added faces: the new points move with the points they hang from, and the piece's own edits are kept across several curve moves. / Une pièce faite de courbes continue de les suivre après une extrusion : les nouveaux points suivent, et les retouches de la pièce sont gardées.
- Kept symmetry goes on to the pieces: extruding (or lofting, sweeping…) a curve kept in symmetry also makes its mirror piece, in the same undo step. The two pieces stay mirrors (a cage edit of one is made on the other) until the symmetry is lifted from the right-click menu. / La symétrie conservée passe aux pièces : extruder une courbe liée crée aussi la pièce miroir, dans la même étape d'annulation ; les deux restent miroirs jusqu'à « Lever la symétrie ».
- Kept symmetry: Mirror makes a copy that stays the mirror of its curve both ways (live while a point is dragged; the pieces made from either follow), marked ⇋ in the list, until Lift the symmetry (right-click). Option Keep the symmetry in Values, on by default.
- The snap marker shows before the first click too (it was missing while the sketch had no curve).
- Ctrl+C / Ctrl+V for curves: with SubD edges selected, Ctrl+C copies their curves and Ctrl+V pastes them as sketch curves; with sketch curves chosen, Ctrl+V pastes a copy. Faces still copy as faces.
- Fewer control points (sketch palette and curve right-click): the chosen curves become smooth curves through that many evenly spread control points, with a live preview while the number is typed; a curve taken from a piece is light to edit then.
- Curves taken from a SubD piece get the Top, Side or Front plane they are flattest across, so Block from silhouettes, Fill and Extrude take them; the block also finds the plane of any 3D curve on its own.
- Sketch curves can be hidden: right-click a curve, Hide the other curves / Hide these curves / Show all curves (Show all of the SubD menu shows them too).
- The SubD right-click menu opens again on IngeTrazo 0.6.6+ (it opens its menu on the right button's release, which the extension did not catch).
- Weld: with several curves chosen, those are joined end to end (gaps up to 2 % of their size closed); a closed curve says it has no end to weld.
- Extract the curves (sketch), right-click menu: the selected edges, or the outline of the selected faces, become sketch curves lying on the smooth surface (one per chain, closed for a loop), to cut, move, use as a profile, path or guide.
- Right-click anywhere on a SubD body (another piece, a tile, the rest of a work zone) opens the SubD menu directly (that piece becomes the active one); the model's menu stays for everything else. The highlight under the mouse is quiet again: no halo, nothing over what is already selected, no corner dots while a filter is on.
- Selected faces are drawn as one outline each on the surface (not every small triangle of it): a loop of faces on a fine body no longer slows the view (64 ms to 2 ms per frame).
- Selection: with the filter on points, edges or faces a click takes only that kind (anywhere on a face: its nearest point or edge, or the face). Double-click an edge: its loop; a face: the loop of faces across its nearest edge; Shift+double-click adds a loop. Double-click a sketch curve: every curve joined to it end to end. The highlight under the mouse is easier to read (a white halo, a face's outline).
- Pictures behind the SubD bodies: the cut-out follows the body smoothed once (not every facet of the finished surface) and all pictures are cut in one go: the view turns smoothly again (0.5 s to 0.01 s per frame on a 70,000-facet body).
- Pictures behind the SubD bodies: the whole body stays in front again when it is cut into tiles or in a work zone (only its own group was cut out of the pictures).
- Hide the others hides the rest of the work zone too again (the zone stays alone); Show all brings it back.
- Close the volume along a guide: a sketch curve (or curves welded end to end, as after a cut) whose two ends lie on two points of an opening's border cuts it into two lids that meet along it; its inner points become points of the cage. With several curves, the chosen ones are used.
- Cut at point is picked in the view: click the curve where to cut it (it snaps to the middle near it; Enter cuts the chosen curve at its middle). The new point is chosen, with X, Y and Z arrows to move it along the world axes (Ctrl: steps of 1 cm); the ends of curves lying on a dragged point follow it.
- Sketch tools catch the SubD pieces: the points of the smooth surface over the cage points, the curves of the cage edges on it (open borders included) and their middles, plus the model's points and edges and the sketch. A Line or Spline goes exactly through what it caught, in 3D: between two caught points it runs straight (across an opening), a stretch that starts or ends on the surface is laid on it.
- A sketch curve pulled (yellow arrow, Extrude, Loft, Sweep, Revolve) gives a surface: "Close the ends" is now off by default. For a volume: Fill, then pull the filled sheet (or tick Close the ends, or Close the volume afterwards).
- Pulling or extruding a whole open sheet with one contour (a piece filled from a curve, a lid on its own) makes a closed volume, as extruding the curve does: the sheet stays as the bottom. A tube or part of a piece is pulled as before.
- Sketch on the SubD surfaces: when the first click of a sketch tool lands on a SubD piece, the shape is drawn on it (laid on the surface as it is seen on screen, with points in between so it follows the curvature); the preview follows the surface; dragging a point of such a curve keeps it on the surface. The faces no longer light up under the mouse while a sketch tool is on.
- Delete on a clicked sketch point removes that point only (the curve stays); a curve left too short goes whole.
- The selection box and the lasso with the Pieces filter also take the sketch curves under them (before, with no SubD piece in the model, IngeTrazo's own box ignored them).
- Chosen sketch curves get the scale squares too (one per in-plane axis, one in the middle), about the middle of the curves (Alt: the handles' point); pieces made from them follow; the factor can be typed.
- Brush size: Ctrl + mouse wheel, or + / - (the [ ] keys are awkward on an AZERTY keyboard; they still work), and the brush's tooltip says so.
- Sketch: the blue box shows one field per value (width and height, radius and points, radius and sides); Tab goes to the next one (Shift+Tab back), the field it is on is blue, and a plain number typed goes in it (no more "24p" / "8s", which still work); Tab inside the typed field keeps the value and goes on, Enter applies them all.
- Shift while dragging a sketch point keeps it on one axis of its plane (it did that for a whole curve only); Shift while dragging cage points freely keeps them on one axis of the handles.
- Delete removes the chosen sketch curves (one clicked, or several chosen with Ctrl / Shift) with any tool, not only Move points; Ctrl+Z brings them back. The Delete curve icon is gone from the sketch palette (still in the right-click menu).
- A piece made from sketch curves (the yellow arrow on a curve, Fill, Loft, Sweep, Revolve, Block) follows them: move a point of the curve (or the axis line of a Revolve) and the piece is made again from it. The edits made on the piece since are kept, each point keeping its own move, as long as its cage still has the faces it was made with; once its faces change (an extrusion, a deletion), it stops following and says so. While the curve is dragged the piece shows as it will be (a light wireframe), and the curve and its pieces are one undo step (IngeTrazo 0.6.6; two on older versions). A press on a sketch point lying on a piece drags the point, not the cage, and does not start a box selection.
- Sketch, from his list of 2026-12-20: a click anywhere on a sketch line selects it (only its points did); Mirror and Revolve ask for their axis in the view: click a sketch line (any line in the curve's plane for Mirror, any line for Revolve) or press X, Y or Z (Esc cancels); the Extrude icon is gone (the Move tool's yellow arrow does it); the number of points of a circle or an ellipse shows in the blue readout while drawing, + / - change it, and it can be typed (24p, 24 pts); a new Point tool drops a point on a SubD surface, on a face, an edge or a point of the model, on a sketch line or on the working plane, and Move until snaps to it.
- From his tests of 2026-12-19 evening: the light wireframe shown while dragging covers only the part of the surface the change reaches (it smoothed and drew the whole body on every mouse move: seconds of orange lines on a body); a drag preview reuses its cage's edges; cutting a large piece the first time is about 2.5 times faster (the faces around each point are worked out once for all the tiles).
- Close the volume: two boxes pulled out of one zigzag wall each get their own lid, along the wall's edges, and the wall between them stays a sheet (with a box's edge picked: only that box).
- On a body the surface clicks are picked on is one level of smoothing and is rebuilt while the mouse rests after an edit (a click waited about a second for it); an edit that only moves points skips the winding check.
- Scale: the selection scales about its own middle (an edge grows from its centre); it scaled about the handles' anchor, so with the anchor placed at one end the far end moved. Alt + a square: about the anchor.
- Pull on faces (or open edges) that look different ways, such as both ends of a piece: the yellow arrow sits on the first one instead of disappearing (their normals cancelled out), and each goes along its own normal.
- Pull: Ctrl+Alt on the yellow arrow extrudes each selected face on its own, along its own normal (Ctrl alone extrudes them as one block); the press with Alt held is no longer left to IngeTrazo's navigation there.
- From his tests on 0.6.6 (2026-12-19): **a large piece rebuilds only what an edit reaches.** Past about 24 000 triangles the piece's surface is cut into tiles (its own group around the last edits, and plain groups of about 5 000 triangles, all from the one cage, so they meet exactly); an edit rebuilds its own part and only the tiles within two rings of what changed, and each part is smoothed on its own (the cage around it only). On his body (10 962 cage faces, 87 000 triangles): an extrusion 11 s -> 0.7 s here, a move 0.06 s of work; the first edit cuts the piece (about 3 s, once). The tiles go with the piece: selected, hidden, deleted, saved, undone with it; a whole rebuild (Update look, Finish, Join, a work zone) takes them away. / Une grande pièce ne recalcule que ce qu'une modification atteint (découpage automatique en parties).
- Close the volume never joins two openings (two openings touching at a corner point are closed each on its own), closes only the opening of a selected border edge when there is one, and leaves an opening open rather than putting a lid that crosses itself. / Fermer le volume : chaque ouverture séparément, seulement celle de l'arête choisie, jamais de couvercle vrillé.
- Scale in the Move handles: a small square on each arrow stretches along that axis, the white square in the middle scales every way (drag up / right to grow, Ctrl: steps of 5 %); the factor shows in the tag and can be typed (1.5, x2, 150 %) or given as a size with its unit (500 mm, 2'); Ctrl + a square scales a copy. / Mise à l'échelle dans Déplacer (carrés sur les flèches et au centre).
- Icons that did what the Move handles, Delete or Close the volume already do are gone from the palette and the right-click menu: Edit cage (move by a value), Grow F, Grow E, Delete F, Close, Stretch. / Icônes en double retirées.
- IngeTrazo 0.6.6: SubD now uses the public calls made for it (`pixel_to_ray`, `ray_plane` for every pick and drag, `amend_last` for the full smoothing that follows the light surface: still one undo step, refused cleanly when another step came in between); on 0.5.7-0.6.5 it falls back to the older viewport methods. Checked in the real window on 0.6.6 and 0.6.5.1. / IngeTrazo 0.6.6 : SubD passe par les appels publics (rayons, `amend_last`), avec repli sur les versions précédentes.
- Close the volume (More, right-click): an open box becomes a closed volume in one click; a flat opening gets one lid, an opening that turns a corner (two or three faces of a box missing) is cut into flat lids; a lone wall is left with a message. Isolate / Sew back removed (the work zone does the same job without a seam). / Fermer le volume ; Isoler / Recoudre retiré au profit de la zone de travail.
- From his tests (2026-12-05): work zone as fluid as a detached piece (the column no longer copies every face of the plain groups at each change: 1.08 s -> 0.12 s for a pull on a hand); handles keep their size up close (measured with a millimetre step, a metre could fall behind the eye); Esc also drops the chosen sketch curves, and after Ctrl + move the copies are the chosen curves; Delete removes every selected item, and deleting every face deletes the piece; Shift + click on an edge, face or point of another SubD piece joins it to the one being edited (any tool), and SubD items come before sketch curves for Shift / Ctrl + click. / Retours d'essais : zone de travail fluide, poignées à la bonne taille, Échap et copie des courbes, Suppr multiple, Maj+clic joint une autre pièce.
- Pull and Move on everything: the yellow Pull arrow now also takes points, inner edges and mixed selections (each point along the surface's normal there: a bulge or a dent), besides faces and open edges. Sketch curves get the same handles as the cage: arrows to move them along the plane's axes or off their plane, a ring to turn them in their plane, Ctrl for a copy, and the yellow arrow to pull them into a surface; every value can be typed. / Tirer et Déplacer partout : points, arêtes intérieures, sélections mixtes, et courbes d'esquisse (déplacer, tourner, copier, tirer en surface), valeur tapée.
- Work zone (More, right-click: Work on the selection / End the work zone): edit a part of a large piece without detaching it. The piece stays one SubD piece; only its display is cut in two, the zone (with two rings of faces around it) and the rest, both from the whole cage, so they meet exactly. Edits rebuild only the zone (a hand on a whole body: about 1-1.6 s instead of 6 s), the rest is rebuilt only when a change reaches it (a mirrored move, a loop round the body); only the zone's cage is drawn and picked; Finish ends the zone first; it is saved with the file. / Zone de travail : modifier une partie d'une grande pièce sans la détacher.
- Box and lasso take only what is seen, like the brush (a coarse depth test leaves out the far side of an arm and what the body hides); the new Select through button takes everything again. On a dense cage the two box directions now differ where you expect (wholly inside / touching) instead of both taking thousands of hidden faces. Hidden pieces are left out. / Cadre et lasso : seulement le visible, bouton « Sélectionner à travers ».
- Brush refined: it paints live, under a circle that follows the cursor, and takes only what is seen (each spot is checked with a ray, so the far side of an arm or a part hidden behind the body is left out); faces, points and edges as they lie on the surface; [ and ] change its size (remembered); with Select through it takes the hidden side too. Checking many selected edges no longer rebuilds the edge list each time (a 700-edge selection took minutes to draw). / Pinceau affiné : peinture en direct, seulement le visible, taille avec [ et ].
- The box works like the lasso with the Pieces filter when there are SubD pieces: left to right it takes the pieces wholly inside, else the faces wholly inside; right to left the faces it touches (or the pieces, when it touches no SubD face). / Le cadre fonctionne comme le lasso avec le filtre Pièces.
- Esc leaves SubD editing: the picked faces, edges or points, the handles of a piece selected whole and a sketch tool go away, and IngeTrazo's plain Select arrow is back (a tool or a drag under way is still cancelled first). / Échap quitte l'édition SubD et rend la flèche de sélection.
- Hide the others, Hide this one, Show all (More and right-click), undoable: work on an isolated zone alone on screen (the rest of a body costs nothing to draw while hidden); a hidden piece is neither drawn nor picked; sewing back shows the whole piece again. / Cacher les autres, Cacher celui-ci, Afficher tout.
- Pieces filter made smart: a lasso holding no whole piece, or a brush stroke over a SubD piece, selects that piece's faces (the lasso around an arm takes the arm). Selected faces show in blue over the cage; a dense cage (a whole body) is drawn with lighter lines and no dots, in one call per kind (it was an orange blob, and 20 000 single lines a frame). / Filtre Pièces intelligent (lasso ou pinceau sur une pièce SubD = ses faces), faces sélectionnées en bleu, cage dense allégée.
- Box, lasso and brush selection fixed: they did nothing while a sketch tool was still chosen (after drawing a curve); pressing a selection button now leaves the sketch tool and comes back to Select. With the Pieces filter, the lasso takes whole groups lying inside it and the brush the groups it passes over (the box stays IngeTrazo's own). / Sélection cadre, lasso, pinceau corrigée (inactive tant qu'un outil d'esquisse restait choisi) ; lasso et pinceau prennent aussi des pièces entières.
- Import: choose the smoothing level (Auto, 0 = the cage itself, 1, 2, 3, 4) with the triangle count it gives (orange past 200 000), and whether the cage shows after import; both remembered. / Import : niveau de lissage (Auto, 1 à 4, avec le nombre de triangles) et « Afficher la cage après l'import », mémorisés.
- Moving, pulling or turning points of a SubD piece (same faces) moves the surface's points in place instead of rebuilding it: on a whole body (11 000 quads) the SubD work of an edit drops from 3.4 s to 0.26 s, undo is instant; what remains is IngeTrazo's own smooth shading of the surface. / Déplacer, tirer, tourner des points met à jour la surface sur place au lieu de la reconstruire (3,4 s → 0,26 s sur un corps entier).
- (removed later) Isolate the selection (More, right-click): the selected faces and one ring around them become a piece of their own, the rest waits beside it untouched; edits rebuild only the zone (a hand: about 1 s instead of 6 s). Sew the isolated zone back merges them again and joins the seam (new faces made in the zone come along); Ctrl+Z returns to the isolated zone. / Isoler la sélection puis Recoudre la zone isolée.
- A large inactive cage is no longer drawn line by line on every frame (0.9 s a frame for the rest of a body). / Une grande cage inactive n'est plus redessinée trait par trait.
- Slow view with reference images fixed: the mask that keeps SubD bodies in front of the pictures was rebuilt face by face on every frame (0.6 s a frame on the test car); it is now projected in one call and kept until the camera or the model changes (about 10× faster while hovering, extrusion 1.8 s → 0.3 s). / Lenteur avec les images de référence corrigée (masque des corps recalculé à chaque image).
- A control-point curve counts and extrudes by its control points: the panel shows "9 control points" (not the 49 drawn segments), Number of points starts there, and Extrude / Fill make one cage point per control point, placed so the smooth surface passes through the clicked points (within 0.1 mm); an open strip keeps its corners, so it reaches the ends of the curve. / Une courbe à points de contrôle se compte et s'extrude par ses points de contrôle ; la surface passe par les points cliqués.
- Column ▾ chooses what the SubD column shows, block by block: the tool settings and Apply, the palette choice, the selection / cage / symmetry / soft rows, and each section (join, move by values, sketch, reference images, analysis, smoothing); the menu stays open while you tick, the choice is remembered; Show everything / Simple column in one click; the same list is under More ▸ Column. / Colonne ▾ choisit bloc par bloc ce que la colonne affiche (ex. seulement Esquisse et Images de référence), choix mémorisé.
- A whole body imported from a modeller (11 000 quads, Hexagon OBJ) is read as it is: the import limit for a cage file goes from 7 000 to 40 000 faces (converting a dense mesh keeps 7 000); on such a cage an edit shows the cage itself until the pause, then the smooth surface (a commit 3.4 s → 1.1 s on the test body). The join distance of the import follows the document's unit. / Un corps entier (11 000 quads) s'importe tel quel ; sur une si grosse cage, l'édition montre la cage puis la surface lisse à la pause ; la distance de soudure suit l'unité du document.
- Selection box, lasso and brush in the SubD palette, with a filter (pieces, faces, edges, points, sketch curves): left-to-right box takes what is wholly inside, right-to-left takes what it touches; Shift adds, Ctrl removes; a plain click still selects as before. / Sélection par cadre, lasso et pinceau avec filtre (pièces, faces, arêtes, points, courbes) : gauche→droite = entièrement dedans, droite→gauche = touché ; Maj ajoute, Ctrl retire.
- Several sketch curves can be chosen together (Ctrl/Shift + click in the view, or the curves filter) and extruded at once. / Plusieurs courbes d'esquisse se choisissent ensemble (Ctrl/Maj + clic ou filtre courbes) et s'extrudent d'un coup.
- Loft between two open edges: select the free border of each surface (same SubD piece) and Loft makes the surface between them, with as many rows as asked; inner edges caught by the box or brush are ignored. / Loft entre deux bords libres : la surface entre deux bandes.
- Every project tab works: the handles, Pull, the guides, the value box and the sketch tools listened to the first view only, so in a file opened in a new tab (IngeTrazo 0.6.4) they did nothing; each view is watched now. / Chaque onglet fonctionne : les outils n'écoutaient que la première vue.
- Sketch tools take typed values: a box beside the cursor shows the length, the two sizes, the radius or the sides; type a length, `600;400`, or `8s` (sides / segments); just after a rectangle, ellipse, polygon or circle, a typed value still changes it. / Les outils d'esquisse prennent des valeurs tapées (longueur, `600;400`, `8s` pour les côtés), modifiables juste après le tracé.
- Fill follows its sketch: the outline's corners stay corners and a smooth outline passes through its points (a hexagon used to come out as a disc 16 % smaller). / Combler suit l'esquisse (coins vifs, bord passant par les points).
- Several pieces selected whole (a selection box) move, turn and copy together with the handles, in one undo step; Ctrl + drag copies a piece selected whole (it only worked on selected faces); the piece stays selected after the smoothing is refined; a handle under the cursor wins over the value box. / Plusieurs pièces sélectionnées se déplacent, tournent et se copient ensemble ; Ctrl copie une pièce sélectionnée entière.
- Zebra stripes stay on while the view turns and while a handle, a pull or a live tool changes the piece: a light version (coarser surface, fewer pixels) follows every frame, the fine one comes back once the motion stops; the dragged wireframe is left out while the stripes show the new surface. / Les zébrures restent affichées pendant la rotation de la vue et pendant les déplacements (version allégée, puis fine à l'arrêt).
- Import of a modeller's cage (tested on a 1 256-quad hand from Hexagon): no automatic creases by default (they made 930 sharp edges on the hand; a "Crease edges over" box in the import dialog brings them back for a boxy CAD mesh); the automatic smoothing never stays at 0 on a dense cage (level 1 to edit, More ▸ Smoothing to look closer); the file's unit is remembered, the size after import follows the document's units, and a guessed unit giving something over 2.5 m or under 2 cm is flagged "Check the unit". / Import d'une cage de modeleur : pas de plis automatiques par défaut (case dans la boîte d'import), lissage automatique jamais à 0, unité mémorisée, taille dans les unités du document, alerte « Vérifiez l'unité ».
- Simpler modelling, after the move and pull tools of a well-known direct modeller (behaviour only, our own code and names). / Modélisation simplifiée :
  - Value box on the handles: the distance (or angle) shows while dragging, stays in a blue box after the release, and can be typed (a digit, `-` or `=` opens it; Enter applies, one undo step), in the document's units. / Case de valeur sur les poignées, à taper sur place, une seule annulation.
  - Arrow tips on the move handles; no blue "Whole piece" box: the handles show on a cage selection, or on the piece selected whole (triple-click), and the piece stays selected after the move. / Pointes de flèche ; plus de boîte bleue : poignées sur la sélection ou sur la pièce sélectionnée entière.
  - Guides in the corner of the view: Up to (along an arrow or free, to a point, edge or face), Place the handle, Orient the handle (edge or face), World axes. / Guides dans la vue : Jusqu'à, Placer la poignée, Orienter la poignée, Axes du monde.
  - Pull: a yellow arrow on selected faces (along their normal) or open edges (outward); Ctrl extrudes a new block. / Tirer : flèche jaune sur les faces ou les arêtes de bord ; Ctrl extrude.
  - Simple column (cage, symmetry, soft selection, the answer line) with a More menu; Full column brings every setting back. One palette: the tools plus cage, sketch palette, More and Finish; a palette icon runs its tool at once. / Colonne simple avec menu Plus (option Colonne complète) ; une seule palette.

- Finish keeps the cage: the finished group stores it (`ext["subdiv_source"]`, carried along when the group is moved), and Convert, with that group chosen («cage kept»), brings the SubD cage back untouched. The STEP export can read it from there. (This was announced for 1.4 but never shipped.)

- Palettes: sketch icons drawn at the same scale as the SubD ones (twice as sharp). The palettes stay floating (docking in the host's toolbars was tried and dropped).

- Palettes: the sketch icons have the same size as the SubD ones; both palettes start on one line. Drag the strip at their far end to spread the icons over 2-4 lines (or back to one); double-click that strip, or right-click ▸ Original size, to go back to the original size.

- Sketch operations: the small value box (Offset, Fillet, Chamfer, Extrude, Cut at plane, Weld) can be dragged by its title strip, and the result is previewed live (dotted) in the view while you type the value; Esc restores the previous value.

- Interface: the side column is now the parameters palette. The SubD tool icons and the sketch icons (drawing tools, curve operations, make-a-SubD) live in two small independent floating palettes: drag them by their grip, flip them horizontal / vertical (⇄), close them (✕) and call them back from the «Palettes» check boxes of the column (↺ puts them back at their first place). Position, orientation and visibility are remembered.
- Grow F on several faces: pulled along their normals (no new edge); with Ctrl (or the "Separating edge" box) extruded as one block with a separating loop of edges. Bridge on several faces or groups of faces: paired by what faces what, one tube per pair. / Pousser F sur plusieurs faces : tirées selon leurs normales ; avec Ctrl, extrusion d'un bloc avec boucle d'arêtes de séparation. Pont sur plusieurs faces ou groupes de faces : appariés automatiquement, un tube par paire.
- Move by values: typed X / Y / Z (relative or absolute) for the selection or the whole piece; a visible "Whole piece" mode (blue box, label, check box); "Move until…" (point, edge or face of another piece, the model or a sketch, any direction or along one axis). The polygon's number of sides is shown beside the tool. / Déplacement par valeurs (relatif ou absolu), mode « Pièce entière » visible, « Déplacer jusqu'à… », nombre de côtés du polygone près de l'outil.
- Zebra: 2x supersampling (smooth silhouette and stripe edges) and a finer smoothing (up to 120k triangles). / Zébrures : suréchantillonnage x2 et lissage plus fin.
- Own mesh import: OBJ, PLY and OFF read straight into SubD cages (polygons kept, quads stay quads) with unit, up axis, turn, scale / length, mirror, placement (ground / origin), weld, one group per object; export of the cage or the smooth surface as OBJ or PLY. / Import maison OBJ, PLY, OFF en cage SubD (quads conservés) avec unité, axe vertical, rotation, échelle / longueur, miroir, placement, soudure ; export de la cage ou de la surface lissée en OBJ ou PLY.
- Handles can be hidden (Handles: Hidden). / Poignées masquables (Poignées : Masquées).
- "Centre on origin" and "Set on the ground" move the whole piece. / « Centrer sur l'origine » et « Poser au sol » déplacent toute la pièce.
- Zebra on the selected faces only. / Zébrures sur les faces sélectionnées seulement.
- Convert: an imported OBJ made of parts (a container of groups) or loose faces now appears in "Convert group" and becomes one cage. / Convertir : un OBJ importé en plusieurs parties ou en faces libres apparaît dans « Convertir le groupe ».
- Reference pictures are drawn behind the SubD bodies (option "Pictures behind the SubD bodies", on by default): the body shows in full whatever the picture's opacity. / Les photos passent derrière les corps SubD (option activée par défaut).
- The SubD handles move (and rotate) the whole body when nothing is selected. / Sans sélection, les poignées déplacent (et pivotent) le corps entier.
- Sketch: "Import sketches" adds the curves saved in another .igz. / Esquisse : importer les courbes d'un autre .igz.
- Zebra: full resolution, anti-aliased stripes, 12 stripes by default. / Zébrures : pleine résolution, bords lissés, 12 bandes par défaut.

- Block from silhouettes: closed, regular quad block from closed curves on the Top / Side / Front planes (at least two): the extruded silhouettes are intersected and a quad grid is shrunk on to the result (divisions X / Y / Z). On the Trezor test, within 5 cm on average of the original body.

- Zebra stripes (Analysis section): black and white stripes mirrored on the SubD piece to check the continuity of surfaces; direction X / Y / Z and number of stripes; redrawn when the camera stops.

- Bridge / Drill: a tube between two facing faces (or openings) with Rings, Tube % (collar), Curved, and faces with different numbers of sides matched; works between two SubD bodies (Shift+click). New tools Loops (N evenly spaced edge loops) and Delete loop.

- Sketch panel made compact: icon buttons for every operation, values folded (and asked in a small box at the cursor); right-click on a curve gives its menu (offset, mirror, fillet, chamfer, cut here / at plane / at crossings, weld, project, points, fill, extrude, loft, sweep, revolve, delete); Sketch submenu in the model's right-click menu; Ctrl-click picks several curves.

- Curves to SubD, full set: extrude (plane normal or X / Y / Z, both sides, taper, several curves at once), loft through several curves, sweep a profile along a path, revolve around a world axis, fill.

- Sketch palette, second round: ellipse, regular polygon, control-point curve; number of points of the selected curve; offset, mirror, fillet, chamfer, cut at point / plane / crossings, weld, project; Fill and Extrude a curve into a SubD cage (closed block or open band); the SubD move now also grabs sketch points and curves.

- Sketch palette (first tools): polyline, rectangle, circle, circle by 3 points, arc by 3 points, move points / delete curve, on a Top / Side / Front working plane with an offset in document units; snapping to curve points and the origin, Shift keeps a segment horizontal or vertical, saved in the .igz.

- Reference images: add photos or plans (profile, top, front, rear), each on its own view plane with its real width, position, plane offset, opacity, flip, visible and lock; centre on the symmetry axis; saved inside the document (scaled down to 1800 px). New "Reference images" block of the panel, en / fr / es. A picture can be dragged with the mouse (Select tool, on an empty spot of the selected picture). The tool icons fold away (Tools button) to leave room. Two sizes per picture (Length and Width for a plan, Length and Height for a profile, Width and Height for a front or rear view), with Keep proportions. Three placement buttons put a picture's plane at the low end, middle or high end of the box the other pictures make. While dragging, a picture snaps (edges, middle, origin) to the other pictures, with dashed guides, and a tick box to switch it off. Fixed: an edit made to a picture could be undone by the next document change before it was saved.

## 1.4

- Faster modelling: each edit shows a light surface at once (at most about 2 500 triangles, so only big pieces get one) and the full smoothing is built when you pause (0.45 s), inside the same undo step. Can be switched off ("Light surface while editing"). The surface is also filled with the host's bulk builder when it has one.
- Loft and Bridge between two SubD groups: Shift+click a face of the other group (on its skin or its cage); it is joined into the active group (one undo step) and the face is added to the selection. A plain click on another group's skin now makes it the active one too.
- Loft twist is a real twist: rings in between keep their radius (no pinched waist), and a twist with fewer than 3 segments uses 4 so that it shows.
- Loft, Sweep and Revolve show a preview of their result as soon as what they need is selected, before Apply.
- Esc leaves the tool and makes nothing (back to Edit cage, selection cleared).
- Loft has a Twist setting (degrees, in steps of one point of the section), in the panel and in the right-click box.
- Flip faces turns over only the connected part that holds the selected face (a group can hold several bodies); with nothing selected it still flips the whole group.
- The symmetry plane is drawn whether the cage is shown or not.
- Hover detection: the last mouse move is always handled (a fast exit to empty space no longer leaves the highlight on the surface), and the point zone is back to a smaller size so it no longer reaches for far-away points.
- Slice shows its cutting plane as a see-through sheet (it follows the offset and the X/Y/Z choice, also while you adjust); the tool starts on Z.
- The move and rotate handles always show the three axes: the direction list (X/Y/Z) no longer reduces them to one ring and one arrow.
- Sweep from a face of the piece: the tube now grows out of that face and is welded to it (the face goes), so the piece is no longer cut in two.
- Faster: "Automatic" smoothing aims at 4 000 triangles (it was 25 000), the hover highlight no longer builds every skin point, and the pick works on the arrays directly.
- Points are easier to grab on the skin: bigger zone, and the points of the face or edge under the cursor are shown as small dots.
- The value box can be dragged by any of its text and is moved by the system (smoother).
- Delete (Supr) on a picked SubD face, edge or point removes just that part (one undo step); before, it could erase the whole piece. Loft / Sweep / Revolve show the plain drawing they will use ("Drawing: n face(s), n line(s)").
- Triple click on a SubD piece selects the whole piece (move it, Ctrl+drag to copy it, Delete to remove it). The second click of a double-click no longer enters the host's group editing, which hid the SubD handles.
- Compact panel: icon-only tool buttons (name and description shown above the value), "Join, split, convert" and "Smoothing, finish, handles" are collapsible and closed at first.
- "Pick on the skin" is now on by default and sits under the status line; with the cage shown, a cage point or edge you aim at still wins, otherwise the skin is picked. Edge picking on the skin also considers the neighbouring faces and is more tolerant.
- The SubD panel tab now has an icon.
- Right-click on a point, edge or face (on the cage or on the skin) opens a SubD menu with the tools that suit it, run with the panel's value.
- Revolve, Loft and Sweep accept plain faces and lines from the drawing (select them in the model, then Apply); no SubD group is needed first.
- Tools that take a value or a choice (Bevel, Offset, Shell side, Divide cut, Loft ends, direction…) ask for it in a small box at the cursor when run from the right-click menu; the last value typed per tool is remembered. Symmetry and Soft are toggles in that menu.
- Ctrl+C / Ctrl+V (and menu entries) copy selected SubD faces and paste them as a new SubD piece.
- Right-click on the SubD piece opens a menu of SubD tools only (switchable in "Smoothing, finish, handles"), with Smoothing 0 to 4 / Auto.
- Live adjustment: a tool chosen from the right-click menu (Edit cage, Crease, Grow, Stretch, Offset, Squeeze, Shell, Bevel, Slice, Slide, Merge) follows the mouse with a live wireframe preview and the value shown at the cursor; click applies, Enter types an exact value, Esc cancels, Shift = finer, Ctrl = snap, X/Y/Z set the direction.
- Ctrl + drag a move handle copies the selected faces (in place), or the whole piece as a new SubD group when every face is selected (right-click: Select all faces).
- The value box shows a live wireframe preview while you type, with an Apply button; the mouse-following mode is now optional and a right-click validates it.
- Picking on the skin is steadier: the item under the cursor lights up in blue before you click, and the point / edge / face zones scale with the size of the face on screen.
- Loft grows out of the cage faces: welded to their points, an attached face (or a middle one) is removed so the new surface joins the piece, a free face at an end stays as the cap (or goes with open ends).
- The value window can be dragged anywhere with the mouse, stays open while you turn the view, and reopens where you left it.
- Move / rotate handles are drawn (and usable) with the cage hidden.

- **Eight new tools**: Revolve, Bevel, Loft, Sweep, Slice, Merge, Dissolve and Slide
  (22 tools in all), each with its icon and English, French and Spanish texts.
  Lengths follow the document's unit.
- **Faster smoothing**: the Catmull-Clark step now runs on NumPy. Tests prove the
  result equal to the previous plain-Python version (kept as the reference) on boxes,
  open pieces, triangles, n-gons, non-manifold edges and random creases.
- **Soft selection**: tick *Soft* and set a radius; a drag or Edit cage also moves
  the points around, fading out smoothly. Works with symmetry.
- **Pick on the skin**: tick *Pick on the skin* and click the smooth surface itself;
  the cage point, edge or face behind the spot is selected (a point near a cage point,
  an edge near its curve on the skin, otherwise the face), even with the cage hidden,
  where the selection is drawn on the skin. Click again to reach the face behind.
- **Click again for the Ring** of an edge (after Edge and Loop).
- **Fractional creases** (1.5, 0.5...) and **corner creases** (Crease on a selected
  point), following DeRose, Kass and Truong (1998). Corner creases are saved with
  the cage; older documents load unchanged.

## 1.3

- **Spanish**: the panel now also speaks Spanish when IngeTrazo is in Spanish
  (`es`, `es-MX`...). English, French and Spanish are all covered; other languages
  stay in English (`SUBD_LANG=es|fr|en` forces one). A test checks that every text
  exists in French and Spanish with the same placeholders.
- The Bridge message now translates the words "face" / "opening".

## 1.2

- **The panel follows IngeTrazo's language**: French when IngeTrazo is in
  French, English otherwise (`SUBD_LANG=fr|en` forces one). Tools, help texts,
  messages and the checks before Finish.
- The volume after Finish is given in the document's unit (cubic metres in
  brackets).
- Tests for both.

## 1.1

- The help line and tooltips of the Create tool now follow the document's unit
  (mm, cm, m, in...) instead of always saying "metres", matching the value box.
  Reported on the IngeTrazo 0.5.8 unit settings.

## 1.0

First release as a standalone extension.

- Fourteen cage tools with their own icons: Create, Edit cage, Crease, Grow F,
  Grow E, Stretch, Offset F, Offset E, Squeeze, Divide, Delete F, Close,
  Bridge, Shell. Drag points, edges and faces with the mouse (axis constraint,
  Esc cancels).
- **Divide** is a loop cut (whole loop or only the chosen face); **Bridge** by
  two clicks; **Grow E** on a whole open contour (axis X/Y/Z or Auto);
  **Squeeze** and **Crease** on open edges and contours.
- Symmetry about a plane; Join two SubD pieces; conversion of ordinary groups
  with automatic creases above a chosen angle.
- **Finish**: one button. A closed, sound cage gives a Solid Group and its
  volume; an open one gives the plain surface and says why. Flat patches
  become single polygons; the default detail level keeps the result under
  about 6000 faces so the native tools stay fast.
- Fixed-size gizmos, compact panel, values in the document's unit.
- The cage follows the group when it is moved, rotated or scaled.
