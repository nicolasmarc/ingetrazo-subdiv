"""Spanish for the SubD panel (see subdiv/lang.py). Keys: the English text
as written in the code, placeholders included."""

ES = {
    # -- tools ---------------------------------------------------------------------
    "Create": "Crear",
    "New box cage (size in {unit}), with its lower corner on the origin.":
        "Nueva jaula en forma de caja (tamaño en {unit}), con su esquina inferior en el origen.",
    "Size": "Tamaño",
    "Edit cage": "Modificar",
    "Move the selected point, edge or face along an axis.":
        "Mueve el punto, la arista o la cara seleccionada a lo largo de un eje.",
    "Move by": "Mover",
    "Crease": "Pliegue",
    "Keep the selected edge (or the edges of a face) sharp for N levels; 0 clears. A fraction (1.5, 0.5...) gives a softer edge, and a selected point becomes a corner. With nothing selected it applies to every edge; with several selected (Shift+click, or click an edge again for its contour) to all their edges. The value starts at the smoothing level, which keeps the edge crisp; a smaller one leaves a small radius.":
        "Mantiene viva la arista seleccionada (o las aristas de una cara) durante N niveles; 0 la borra. Una fracción (1,5; 0,5...) da una arista más suave, y un punto seleccionado se convierte en esquina. Sin selección se aplica a todas las aristas; con varias seleccionadas (Mayús+clic, o un nuevo clic en una arista para su contorno), a todas ellas. El valor parte del nivel de suavizado, que mantiene la arista nítida; uno menor deja un radio pequeño.",
    "Sharpness": "Nitidez",
    "Grow F": "Empujar C",
    "Push the selected face out along its normal.": "Empuja la cara seleccionada a lo largo de su normal.",
    "Height": "Altura",
    "Grow E": "Empujar A",
    "Extend the selected open edge into a new strip (Auto). With a whole contour selected "
    "(click an edge again for its contour) it is extruded outwards; with X, Y or Z chosen the "
    "whole contour of the edge goes along that axis (negative distance goes the other way).":
        "Prolonga la arista abierta seleccionada con una nueva banda (Auto). Con todo un contorno "
        "seleccionado (nuevo clic en una arista para su contorno) se extruye hacia fuera; con X, Y "
        "o Z, todo el contorno de la arista sigue ese eje (una distancia negativa va en sentido "
        "contrario).",
    "Distance": "Distancia",
    "Stretch": "Estirar",
    "Scale the selection along an axis. A face stretched along its own normal stretches the "
    "whole piece that way, the far side staying put.":
        "Escala la selección a lo largo de un eje. Una cara estirada a lo largo de su normal "
        "estira toda la pieza en ese sentido, y el lado opuesto se queda en su sitio.",
    "Factor": "Factor",
    "Offset F": "Desfasar C",
    "Add a smaller copy of the selected face inside it.":
        "Añade, en su interior, una copia más pequeña de la cara seleccionada.",
    "Inset (0-0.95)": "Retranqueo (0-0,95)",
    "Offset E": "Desfasar A",
    "Run a new loop inside the open border the selected edge belongs to.":
        "Traza un nuevo bucle dentro del borde abierto al que pertenece la arista seleccionada.",
    "Squeeze": "Pellizcar",
    "Pinch the selected face's ring (or the open contour of the selected edge, or the contour "
    "selected with repeated clicks) towards its axis.":
        "Estrecha el anillo de la cara seleccionada (o el contorno abierto de la arista "
        "seleccionada, o el contorno elegido con clics repetidos) hacia su eje.",
    "Divide": "Dividir",
    "Cut the selected face in four (each cut runs on round the piece as a loop, or this face "
    "only), or select an edge to cut across it (the whole loop, or only the faces touching "
    "that edge).":
        "Corta la cara seleccionada en cuatro (cada corte da la vuelta a la pieza en bucle, o "
        "solo esta cara), o selecciona una arista para cortar a través de ella (todo el bucle, o "
        "solo las caras que tocan esa arista).",
    "Delete F": "Eliminar C",
    "Remove the selected face, leaving an opening to Close or Bridge.":
        "Quita la cara seleccionada y deja una abertura para Cerrar o Unir con un puente.",
    "Close": "Cerrar",
    "Fill the open border the selected edge belongs to.": "Rellena el borde abierto al que pertenece la arista seleccionada.",
    "Bridge": "Puente",
    "Click a face (or an edge of an opening), then click the other one: the bridge is made at "
    "the second click, the faces removed and joined by a ring of quads. (Shift+click then "
    "Apply, or Apply after each, also work.) Twist turns the ring by that many points; set it "
    "before the second click.":
        "Haz clic en una cara (o en una arista de una abertura) y luego en la otra: el puente se "
        "hace en el segundo clic, las caras se quitan y se unen con un anillo de cuadriláteros. "
        "(Mayús+clic y luego Aplicar, o Aplicar tras cada clic, también funcionan.) Giro hace "
        "girar el anillo ese número de puntos; ajústalo antes del segundo clic.",
    "Twist": "Giro",
    "Shell": "Vaciado",
    "Give the whole piece a wall: choose Inside, Outside or Centred, then Apply. An open piece "
    "becomes a thick sheet, a closed one a hollow body.":
        "Da un grosor de pared a toda la pieza: elige Interior, Exterior o Centrado y luego "
        "Aplicar. Una pieza abierta se convierte en una lámina gruesa, una cerrada en un cuerpo "
        "hueco.",
    "Thickness": "Espesor",
    "metres": "metros", "centimetres": "centímetros", "millimetres": "milímetros",
    "inches": "pulgadas", "feet": "pies",
    "outside": "exterior", "inside": "interior", "center": "centrado",
    # -- panel ---------------------------------------------------------------------
    "SubD group": "Grupo SubD",
    "Auto": "Auto",
    "Direction for Edit, Stretch and Squeeze (Auto: the face's normal / ring)":
        "Dirección para Modificar, Estirar y Pellizcar (Auto: la normal de la cara / el anillo)",
    "Outside": "Exterior", "Inside": "Interior", "Centred": "Centrado",
    "Where the wall grows from the current surface": "Hacia qué lado de la superficie crece la pared",
    "Whole loop": "Todo el bucle", "Only this face": "Solo esta cara",
    "Divide a face or an edge. Whole loop: the cut runs on round the piece through the quads "
    "beyond (clean quads). Only this face: just the face (or the faces touching the edge) is "
    "cut; the neighbours get an extra point.":
        "Divide una cara o una arista. Todo el bucle: el corte da la vuelta a la pieza a través "
        "de los cuadriláteros siguientes (cuadriláteros limpios). Solo esta cara: solo se corta "
        "la cara (o las caras que tocan la arista); las vecinas reciben un punto más.",
    "Apply": "Aplicar",
    "Symmetry": "Simetría",
    "Repeat every edit on the other side of the plane.": "Repite cada modificación al otro lado del plano.",
    "Axis the plane is perpendicular to.": "Eje al que el plano es perpendicular.",
    "Centre": "Centrar",
    "Put the plane through the middle of the piece.": "Coloca el plano por el centro de la pieza.",
    "From face": "Desde la cara",
    "Use the plane of the selected face.": "Usa el plano de la cara seleccionada.",
    "Join with": "Unir con",
    "Another SubD group to merge into this one, so Bridge can link their openings.":
        "Otro grupo SubD que se fusiona con este, para que Puente pueda unir sus aberturas.",
    "Join": "Unir",
    "Split": "Separar",
    "Undo a Join: every separate piece of this group becomes its own SubD group again.":
        "Deshace una unión: cada pieza separada de este grupo vuelve a ser su propio grupo SubD.",
    "Convert group": "Convertir el grupo",
    "Groups not made by this plugin. Their faces become the cage, so use a coarse one (under "
    "7000 faces; editing gets slow above a few hundred).":
        "Grupos que no vienen de esta extensión. Sus caras pasan a ser la jaula: elige uno poco "
        "denso (menos de 7000 caras; la edición se ralentiza por encima de unos cientos).",
    "Crease edges over": "Aristas vivas a partir de",
    "Edges where two faces meet at more than this angle stay sharp. 0 = no automatic creases "
    "(everything rounds).":
        "Las aristas donde dos caras forman un ángulo mayor que este se quedan vivas. 0 = sin "
        "pliegues automáticos (todo se redondea).",
    "Convert to SubD": "Convertir a SubD",
    "Replace the chosen group by a SubD group built on its faces. Ctrl+Z brings the original back.":
        "Sustituye el grupo elegido por un grupo SubD construido sobre sus caras. Ctrl+Z recupera el original.",
    "Create with sharp edges (angle above)": "Crear con aristas vivas (ángulo de arriba)",
    "Create then gives a crisp box instead of a rounded block: the edges of the new box stay "
    "sharp when the angle above is below 90 degrees (30 is fine). Stretch, Grow and Shell then "
    "work on a rectilinear piece.":
        "Crear da entonces una caja nítida en lugar de un bloque redondeado: las aristas de la "
        "nueva caja se quedan vivas cuando el ángulo de arriba es inferior a 90 grados (30 va "
        "bien). Estirar, Empujar y Vaciado trabajan entonces sobre una pieza rectilínea.",
    "Smoothing": "Suavizado",
    "Subdivision steps: 0 is the cage itself.": "Pasos de subdivisión: 0 es la propia jaula.",
    "Smoothest level that keeps the surface under about 25 000 triangles; uncheck to choose it yourself.":
        "El nivel más suave que mantiene la superficie por debajo de unos 25 000 triángulos; "
        "desmarca para elegirlo tú.",
    "Cage lines": "Líneas de la jaula", "All edges": "Todas las aristas", "No lines": "Sin líneas",
    "Update look": "Actualizar el aspecto",
    "Rebuild the surface with this smoothing and these lines.":
        "Reconstruye la superficie con este suavizado y estas líneas.",
    "Flip faces": "Invertir las caras",
    "Blue faces are seen from behind. Flip turns the whole piece inside out so the front and "
    "the back swap.":
        "Las caras azules se ven por detrás. Invertir da la vuelta a toda la pieza: el anverso y "
        "el reverso se intercambian.",
    "Finish detail": "Detalle del acabado",
    "Automatic (light)": "Automático (ligero)",
    "Same as the view": "Igual que la vista",
    "Light (1)": "Ligero (1)", "Medium (2)": "Medio (2)", "Fine (3)": "Fino (3)",
    "How finely the curved parts are cut when the piece is finished. Automatic keeps the result "
    "under about %d faces so ordinary tools stay fast (the smoothest level that fits). Each "
    "step up multiplies the triangles by four. Flat faces are always single polygons, whatever "
    "you choose.":
        "Con qué finura se cortan las partes curvas al terminar la pieza. Automático mantiene el "
        "resultado por debajo de unas %d caras para que las herramientas habituales sigan siendo "
        "rápidas (el nivel más suave que cabe). Cada nivel más multiplica los triángulos por "
        "cuatro. Las caras planas son siempre un único polígono, elijas lo que elijas.",
    "Finish": "Terminar",
    "Finish (no longer SubD): keep the smooth surface as an ordinary group; the cage stays stored in it (Convert brings it back). "
    "If the cage is closed and sound, the result is a Solid Group (usable with Solid Tools) and "
    "its volume is reported; if it is still open, you get the surface and the reason. Undo "
    "brings the SubD group back.":
        "Terminar (deja de ser SubD): conserva la superficie suave como un grupo normal; la "
        "jaula queda guardada en él (Convertir la recupera). Si la jaula está cerrada y sana, el resultado es un Grupo sólido "
        "(utilizable con las Herramientas de sólidos) y se indica su volumen; si sigue abierta, "
        "obtienes la superficie y el motivo. Deshacer devuelve el grupo SubD.",
    "Handles": "Tiradores",
    "Move + Rotate": "Mover + Girar", "Move only": "Solo mover",
    "Rotate only (protractor)": "Solo girar (transportador)",
    "Move: drag a coloured tip to slide the selection along that axis.\nRotate: drag a coloured "
    "ring to turn the selection around that axis (hold Ctrl to snap to 15 degrees).\nBoth are "
    "shown by default; pick one to keep the view clear.":
        "Mover: arrastra una punta de color para deslizar la selección a lo largo de ese eje.\n"
        "Girar: arrastra un anillo de color para girar la selección alrededor de ese eje (Ctrl: "
        "pasos de 15 grados).\nAmbos se muestran por defecto; elige uno para despejar la vista.",
    "Show cage": "Mostrar la jaula",
    "SubD panel": "Panel SubD",
    "Show the subdivision-modelling panel.": "Muestra el panel de modelado por subdivisión.",
    # -- messages ------------------------------------------------------------------
    "  (waiting for the second opening)": "  (esperando la segunda abertura)",
    "Could not apply: {err}": "No se pudo aplicar: {err}",
    "Several items are selected: use Edit cage, Crease, Bevel, Slide, Loft or Sweep on them, or click one item for this tool":
        "Hay varios elementos seleccionados: usa Modificar, Pliegue, Chaflán, Deslizar, Loft o Barrido con ellos, o haz clic en un solo elemento para esta herramienta",
    "Choose X, Y or Z to move several items together": "Elige X, Y o Z para mover varios elementos a la vez",
    "Sharp-edged SubD box created — click a point, edge or face of the cage":
        "Caja SubD de aristas vivas creada — haz clic en un punto, una arista o una cara de la jaula",
    "SubD box created — click a point, edge or face of the cage":
        "Caja SubD creada — haz clic en un punto, una arista o una cara de la jaula",
    "Create or choose a SubD group first": "Primero crea o elige un grupo SubD",
    "Symmetry on": "Simetría activada", "Symmetry off": "Simetría desactivada",
    "Plane set through the centre": "Plano colocado en el centro",
    "Plane set from the face": "Plano tomado de la cara",
    "Select a face first: its plane becomes the symmetry plane":
        "Selecciona primero una cara: su plano pasa a ser el plano de simetría",
    "Choose a second SubD group under \"Join with\"": "Elige un segundo grupo SubD en «Unir con»",
    "Could not join: {err}": "No se pudo unir: {err}",
    "Joined. Choose Bridge, then click a face on each piece (Apply after each)":
        "Unido. Elige Puente y haz clic en una cara de cada pieza (Aplicar tras cada una)",
    "No SubD group to split": "No hay ningún grupo SubD que separar",
    "Nothing to split: this is one connected piece. After a Bridge, delete the bridge's faces "
    "(Delete F) to separate the pieces first":
        "Nada que separar: es una sola pieza conectada. Tras un Puente, elimina primero las caras "
        "del puente (Eliminar C) para separar las piezas",
    "Could not split: {err}": "No se pudo separar: {err}",
    "Split into {n} separate SubD groups (Ctrl+Z to join them back)":
        "Separado en {n} grupos SubD (Ctrl+Z para volver a unirlos)",
    "No group to convert: make or import one first": "No hay ningún grupo que convertir: crea o importa uno primero",
    " ({n} faces lost their holes)": " ({n} caras han perdido sus agujeros)",
    "Converted: {n} faces, {k} sharp edges": "Convertido: {n} caras, {k} aristas vivas",
    "No SubD group to update": "No hay ningún grupo SubD que actualizar",
    "Look updated": "Aspecto actualizado",
    "No SubD group to flip": "No hay ningún grupo SubD que invertir",
    "Faces flipped": "Caras invertidas",
    "No SubD group to finish": "No hay ningún grupo SubD que terminar",
    "Could not finish: {err}": "No se pudo terminar: {err}",
    "Finished, solid group ({n} faces): volume {v} {u}³": "Terminado, grupo sólido ({n} caras): volumen {v} {u}³",
    " — not counted as a solid by Solid Tools; check for coincident points":
        " — las Herramientas de sólidos no lo cuentan como sólido; comprueba si hay puntos coincidentes",
    "Finished, surface only ({n} faces), not a solid: {why}":
        "Terminado, solo superficie ({n} caras), no es un sólido: {why}",
    " (Ctrl+Z to edit the cage again)": " (Ctrl+Z para retomar la jaula)",
    "Moved {v} - type a value to change it": "Movido {v} - escriba un valor para cambiarlo",
    "Rotated {a}° around {axis}": "Girado {a}° alrededor de {axis}",
    "Bridge: now click the other face (or an edge of the other opening)":
        "Puente: haz clic ahora en la otra cara (o en una arista de la otra abertura)",
    "Bridge: select two faces (click one, Shift+click the other)":
        "Puente: selecciona dos caras (clic en una, Mayús+clic en la otra)",
    "Create a SubD box first, or choose a SubD group": "Primero crea una caja SubD, o elige un grupo SubD",
    "{note} ({n} edges) - click again for the next contour":
        "{note} ({n} aristas) - haz clic de nuevo para el contorno siguiente",
    "{note} ({n} edge) - click again for the next contour":
        "{note} ({n} arista) - haz clic de nuevo para el contorno siguiente",
    "SubD drag failed": "Falló el arrastre SubD",
    "Loop": "Bucle", "Face outline": "Contorno de la cara",
    # -- tool results ------------------------------------------------------------------
    "{n} items selected (Shift+click adds or removes one)":
        "{n} elementos seleccionados (Mayús+clic añade o quita uno)",
    "Nothing selected": "Nada seleccionado",
    "Point {i}": "Punto {i}", "Edge {a}-{b}": "Arista {a}-{b}", "Face {i}": "Cara {i}",
    "Select {what} first": "Selecciona primero {what}",
    "an open edge": "una arista abierta",
    "a point, edge or face": "un punto, una arista o una cara",
    "an edge or a face": "una arista o una cara",
    "a face": "una cara",
    "a face, or an edge of an open contour": "una cara, o una arista de un contorno abierto",
    "a face or an edge": "una cara o una arista",
    "That edge is not on an open border": "Esa arista no está en un borde abierto",
    "All creases cleared": "Todos los pliegues borrados",
    "Every edge creased {value}": "Todas las aristas plegadas {value}",
    "Crease cleared": "Pliegue borrado",
    "Crease {value}": "Pliegue {value}",
    "Select edges or faces first": "Selecciona primero aristas o caras",
    "{n} edges rounded off": "{n} aristas redondeadas",
    "{n} edge rounded off": "{n} arista redondeada",
    "{n} edges creased {value}": "{n} aristas plegadas {value}",
    "{n} edge creased {value}": "{n} arista plegada {value}",
    "Face grown": "Cara empujada",
    "along {v0}": "a lo largo de {v0}",
    "Cannot tell which way is outward for that contour: choose X, Y or Z":
        "No se puede saber dónde está el exterior para ese contorno: elige X, Y o Z",
    "Open contour of {v0} edges extruded {where}": "Contorno abierto de {v0} aristas extruido {where}",
    "Cannot tell which way is outward for that edge": "No se puede saber dónde está el exterior para esa arista",
    "Edge grown": "Arista empujada",
    "Grow E: select edges of an open contour": "Empujar A: selecciona aristas de un contorno abierto",
    "Select the whole open contour (click an edge again for its contour), or a single edge":
        "Selecciona todo el contorno abierto (nuevo clic en una arista para su contorno), o una "
        "sola arista",
    "Whole piece stretched (the selection alone has no length along that direction)":
        "Toda la pieza estirada (la selección sola no tiene longitud en esa dirección)",
    "Face offset": "Cara desfasada",
    "Border offset": "Borde desfasado",
    "Open contour squeezed": "Contorno abierto pellizcado",
    "Select a face or the edges of a contour first": "Selecciona primero una cara o las aristas de un contorno",
    "Select at least three points to squeeze": "Selecciona al menos tres puntos que pellizcar",
    "Loop cut": "Bucle cortado",
    "Cut across the face": "Corte a través de la cara",
    "Face divided": "Cara dividida",
    "A cage needs at least one face": "Una jaula necesita al menos una cara",
    "Face deleted — Close it again or Bridge it to another opening":
        "Cara eliminada — vuelve a Cerrarla o únela con un Puente a otra abertura",
    "Hole closed": "Agujero cerrado",
    "Now select the other {what} (a face or an edge of an opening) and press Apply again":
        "Selecciona ahora la otra {what} (una cara o una arista de una abertura) y pulsa "
        "Aplicar de nuevo",
    "Pick a different face": "Elige otra cara",
    "Pick an edge of a different opening": "Elige una arista de otra abertura",
    "Both ends need the same number of sides ({v0} and {v1})":
        "Ambos extremos necesitan el mismo número de lados ({v0} y {v1})",
    "The two ends touch each other: pick faces that do not share a point":
        "Los dos extremos se tocan: elige caras que no compartan ningún punto",
    "The cage changed since the first click: start the Bridge again":
        "La jaula ha cambiado desde el primer clic: empieza el Puente de nuevo",
    "face": "cara", "opening": "abertura",
    "Bridged": "Puenteado",
    "Openings bridged": "Aberturas unidas con un puente",
    "Wall added ({mode}). Smooth it, or use Finish": "Pared añadida ({mode}). Suavízala, o usa Terminar",
    "Unknown tool {tool}": "Herramienta desconocida {tool}",
    "The selection no longer exists": "La selección ya no existe",
    "That is not an edge of the cage": "Eso no es una arista de la jaula",
    # -- checks before Finish ------------------------------------------------------------
    "fewer than 4 faces": "menos de 4 caras",
    "{v0} opening(s) left ({open_edges} open edges): Close or Bridge them":
        "quedan {v0} abertura(s) ({open_edges} aristas abiertas): ciérralas o únelas con un Puente",
    "{bad_edges} edge(s) shared by more than two faces": "{bad_edges} arista(s) compartida(s) por más de dos caras",
    "faces wind in mixed directions (they will be re-oriented)":
        "caras orientadas en sentidos distintos (se reorientarán)",
    "{twins} point(s) sit exactly on another point": "{twins} punto(s) exactamente sobre otro punto",
    "{flat} face(s) have no area": "{flat} cara(s) sin área",
    "the cage encloses no volume": "la jaula no encierra ningún volumen",
    "Shell side must be outside, inside or centred": "El lado del vaciado debe ser exterior, interior o centrado",
    "The wall thickness must be above zero": "El espesor de la pared debe ser mayor que cero",
    "Nothing to shell": "Nada que vaciar",
    "That group has no faces to convert": "Ese grupo no tiene caras que convertir",
    "That group has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.":
        "Ese grupo tiene {v0} caras: una jaula debe ser poco densa (menos de {max_faces}). "
        "Simplifícala primero.",
    # -- Revolve, Bevel, Loft, Sweep, Slice, Merge, Dissolve, Slide, soft selection --
    "Segments":
        "Segmentos",
    "Revolve":
        "Revolución",
    "Bevel":
        "Chaflán",
    "Replace the selected edge by a narrow flat strip, to give a corner a support or a chamfer. Click an edge again for its loop to bevel the whole loop.":
        "Sustituye la arista seleccionada por una banda plana estrecha, para dar un apoyo a una esquina o un chaflán. Hacer clic otra vez en una arista elige su bucle y achaflana todo el bucle.",
    "Width":
        "Ancho",
    "Loft":
        "Loft",
    "Sweep":
        "Barrido",
    "Twist (deg)":
        "Torsión (°)",
    "Slice":
        "Cortar",
    "Cut the cage with a plane perpendicular to X, Y or Z through the selected item (or the middle of the piece), moved by the value.":
        "Corta la jaula con un plano perpendicular a X, Y o Z que pasa por el elemento seleccionado (o el centro de la pieza), desplazado por el valor.",
    "Offset":
        "Desplazamiento",
    "Merge":
        "Fusionar",
    "Select an edge or a face to merge its points at the middle, or a point to merge every point within the distance into it.":
        "Selecciona una arista o una cara para fusionar sus puntos en el medio, o un punto para fusionar con él todos los puntos que estén a menos de la distancia.",
    "Dissolve":
        "Disolver",
    "Remove the selected edge (its two faces become one) or point, keeping the surface closed.":
        "Elimina la arista seleccionada (sus dos caras pasan a ser una) o el punto, manteniendo la superficie cerrada.",
    "Slide":
        "Deslizar",
    "Slide the loop through the selected edge sideways, by a fraction of the way to its neighbour (negative goes the other way). Click an edge again for its loop.":
        "Desliza lateralmente el bucle que pasa por la arista seleccionada, una fracción del camino hacia su vecina (negativo: en el otro sentido). Haz clic otra vez en una arista para elegir su bucle.",
    "Slide (-0.9..0.9)":
        "Deslizamiento (-0,9..0,9)",
    "Loft and Sweep: close the two ends with a face, or leave the surface open.":
        "Loft y Barrido: cerrar los dos extremos con una cara, o dejar la superficie abierta.",
    "Soft":
        "Suave",
    "Soft selection: moving a point also drags the points around it, fading out at the radius.":
        "Selección suave: mover un punto arrastra también los puntos a su alrededor, cada vez menos hasta el radio.",
    "Radius of the soft selection.":
        "Radio de la selección suave.",
    "Closed ends":
        "Extremos cerrados",
    "Open ends":
        "Extremos abiertos",
    "a point, an edge or a face":
        "un punto, una arista o una cara",
    "a face (the profile)":
        "una cara (el perfil)",
    "Revolved: {n} faces added":
        "Revolución: {n} caras añadidas",
    "an edge":
        "una arista",
    "Bevelled: {n} faces added":
        "Chaflán: {n} caras añadidas",
    "Lofted through {k} sections: {n} faces added":
        "Loft por {k} secciones: {n} caras añadidas",
    "Swept along {k} points: {n} faces added":
        "Barrido a lo largo de {k} puntos: {n} caras añadidas",
    "Loft: select two or more faces (click one, Shift+click the others)":
        "Loft: selecciona dos o más caras (clic en una, Mayús+clic en las demás)",
    "Sweep: select one face (the profile), then Shift+click the edges of the path":
        "Barrido: selecciona una cara (el perfil) y luego Mayús+clic en las aristas del camino",
    "Sliced: {n} edges in the cut":
        "Cortado: {n} aristas en el corte",
    "{n} points merged":
        "{n} puntos fusionados",
    "an edge or a point":
        "una arista o un punto",
    "Point dissolved":
        "Punto disuelto",
    "Loop slid: {n} points":
        "Bucle deslizado: {n} puntos",
    "Select edges to bevel":
        "Selecciona las aristas a achaflanar",
    "Choose X, Y or Z: the plane is perpendicular to that axis":
        "Elige X, Y o Z: el plano es perpendicular a ese eje",
    "The plane does not cut the cage":
        "El plano no corta la jaula",
    "Edge merged at its middle":
        "Arista fusionada en su centro",
    "Face merged into one point":
        "Cara fusionada en un punto",
    "Edge dissolved":
        "Arista disuelta",
    "Select the edges of a loop to slide":
        "Selecciona las aristas de un bucle para deslizar",
    "Ring":
        "Anillo",
    "Corner cleared":
        "Esquina borrada",
    "Corner {value}":
        "Esquina {value}",
    "{n} corners rounded off":
        "{n} esquinas redondeadas",
    "{n} corners creased {value}":
        "{n} esquinas marcadas {value}",
    "An edge section must be a closed loop":
        "Una sección de aristas debe ser un bucle cerrado",
    "Choose X, Y or Z: the axis the profile turns around":
        "Elige X, Y o Z: el eje alrededor del cual gira el perfil",
    "A revolution needs at least 3 segments":
        "Una revolución necesita al menos 3 segmentos",
    "The angle must be between 0 and 360 degrees":
        "El ángulo debe estar entre 0 y 360 grados",
    "The profile lies on the axis: move it away first":
        "El perfil está sobre el eje: aléjalo primero",
    "The bevel width must be above zero":
        "El ancho del chaflán debe ser mayor que cero",
    "Select an edge to bevel":
        "Selecciona una arista para achaflanar",
    "The distance must be above zero":
        "La distancia debe ser mayor que cero",
    "No other point lies within that distance":
        "Ningún otro punto está a esa distancia",
    "Dissolve needs an edge between two faces":
        "Disolver necesita una arista entre dos caras",
    "Dissolving that edge would pinch the face":
        "Disolver esa arista pellizcaría la cara",
    "That point belongs to no face":
        "Ese punto no pertenece a ninguna cara",
    "Slide by a fraction between -1 and 1":
        "Desliza una fracción entre -1 y 1",
    "Loft needs at least two sections":
        "El loft necesita al menos dos secciones",
    "Segments between sections must be at least 1":
        "Debe haber al menos 1 segmento entre secciones",
    "A section needs at least 3 points":
        "Una sección necesita al menos 3 puntos",
    "The path must be one chain of edges, without branches":
        "El camino debe ser una sola cadena de aristas, sin ramas",
    "The path needs at least two points":
        "El camino necesita al menos dos puntos",
    "The profile needs at least 3 points":
        "El perfil necesita al menos 3 puntos",
    "The path has two points in the same place":
        "El camino tiene dos puntos en el mismo sitio",
    "Bevel needs an edge inside the surface, not on a border":
        "El chaflán necesita una arista dentro de la superficie, no en un borde",
    "Bevel needs the edge's end points to be inside the surface":
        "El chaflán necesita que los extremos de la arista estén dentro de la superficie",
    "The bevel is too wide for this edge: use a smaller width":
        "El chaflán es demasiado ancho para esta arista: usa un ancho menor",
    "Dissolve a point inside the surface (not on a border)":
        "Disuelve un punto dentro de la superficie (no en un borde)",
    "Dissolving that point would pinch the face":
        "Disolver ese punto pellizcaría la cara",
    "Slide needs a loop inside the surface, not on a border":
        "Deslizar necesita un bucle dentro de la superficie, no en un borde",
    "A face is not convex where the plane cuts it: divide it first":
        "Una cara no es convexa donde el plano la corta: divídela primero",
    "Dissolving that point would leave a face with two sides":
        "Disolver ese punto dejaría una cara con dos lados",
    # -- picking on the skin --
    "Pick on the skin":
        "Selección sobre la piel",
    "Click the smooth surface itself: the point, edge or face of the cage that shapes the spot you click is selected, even with the cage hidden.":
        "Haz clic en la propia superficie suave: se selecciona el punto, la arista o la cara de la jaula que da forma al lugar donde haces clic, incluso con la jaula oculta.",
    "Join, split, convert":
        "Unir, separar, convertir",
    "Smoothing, finish, handles":
        "Suavizado, acabado, tiradores",
    "Hide cage":
        "Ocultar la jaula",
    "Pass a surface through several faces used as sections: SubD faces (click one, Shift+click the others) or plain faces from your drawing (select them, then Apply). They are taken in the order they lie along the piece. The sections stay where they are. Choose whether the ends are closed.":
        "Hace pasar una superficie por varias caras usadas como secciones: caras SubD (clic en una, Mayús+clic en las demás) o caras simples de tu dibujo (selecciónalas y pulsa Aplicar). Se toman en el orden en que se suceden. Las secciones se quedan donde están. Elige si los extremos se cierran.",
    "Carry a face (the profile) along a path: select the face, then Shift+click the edges of the path, which must be one chain. The profile turns to follow the path. The profile and the path can also be a plain face and plain lines from your drawing (select them in the model, then Apply).":
        "Lleva una cara (el perfil) a lo largo de un camino: selecciona la cara y luego Mayús+clic en las aristas del camino, que deben formar una sola cadena. El perfil gira para seguir el camino. El perfil y el camino también pueden ser una cara simple y líneas simples de tu dibujo (selecciónalos en el modelo y pulsa Aplicar).",
    "Copy faces":
        "Copiar caras",
    "Paste faces":
        "Pegar caras",
    "Copied {n} faces: Ctrl+V pastes them as a new SubD piece":
        "{n} caras copiadas: Ctrl+V las pega como una pieza SubD nueva",
    "Nothing to paste: select SubD faces and press Ctrl+C first":
        "Nada que pegar: selecciona caras SubD y pulsa Ctrl+C antes",
    "Pasted {n} faces as a new SubD piece: move it with the handles":
        "{n} caras pegadas como pieza SubD nueva: muévela con los tiradores",
    "Turn the selected face (the profile, drawn away from the axis) round the X, Y or Z axis through the origin into a body of revolution. Points on the axis become poles. The profile can also be a plain face or plain lines from your drawing (select them in the model, then Apply).":
        "Gira la cara seleccionada (el perfil, dibujado lejos del eje) alrededor del eje X, Y o Z que pasa por el origen para hacer un cuerpo de revolución. Los puntos sobre el eje se convierten en polos. El perfil también puede ser una cara simple o líneas simples de tu dibujo (selecciónalas en el modelo y pulsa Aplicar).",
    "Right-click: SubD tools only":
        "Clic derecho: solo herramientas SubD",
    "Right-click on the SubD piece shows a menu of SubD tools only (smoothing 0 to 4, cage, copy, paste). Untick to get the model's usual menu with the SubD tools inside.":
        "El clic derecho sobre la pieza SubD muestra solo las herramientas SubD (suavizado de 0 a 4, jaula, copiar, pegar). Desmárcalo para recuperar el menú habitual del modelo, con las herramientas SubD dentro.",
    "Move the mouse to set the value. Click to apply, Enter for an exact value, Esc to cancel":
        "Mueve el ratón para fijar el valor. Clic para aplicar, Intro para un valor exacto, Esc para cancelar",
    "Cancelled":
        "Cancelado",
    "Right-click tools: adjust with the mouse":
        "Herramientas del clic derecho: ajustar con el ratón",
    "A tool chosen from the right-click menu follows the mouse: move to set the value and see the result, click to apply, Enter to type an exact value, Esc to cancel. Shift = finer, Ctrl = snap to steps. Untick to always get the value box.":
        "Una herramienta elegida en el menú del clic derecho sigue al ratón: mueve para fijar el valor y ver el resultado, clic para aplicar, Intro para escribir un valor exacto, Esc para cancelar. Mayús = más fino, Ctrl = por pasos. Desmarca para tener siempre el cuadro de valor.",
    "Ctrl: dragging a copy":
        "Ctrl: arrastrando una copia",
    "Copy made: {n} faces":
        "Copia hecha: {n} caras",
    "Enter applies, Esc cancels":
        "Intro aplica, Esc cancela",
    "Select all faces":
        "Seleccionar todo",
    "All {n} faces selected: Ctrl + drag a move handle copies the piece":
        "Las {n} caras están seleccionadas: Ctrl + arrastrar un tirador de movimiento copia la pieza",
    "Whole piece selected: move it, copy it, or press Delete to remove it":
        "Pieza entera seleccionada: muévela, cópiala o pulsa Supr para borrarla",
    "Deleted — Ctrl+Z brings it back":
        "Borrado — Ctrl+Z para deshacer",
    "Drawing: {f} face(s), {l} line(s)":
        "Dibujo: {f} cara(s), {l} línea(s)",
    "Selected faces flipped":
        "Caras seleccionadas invertidas",
    "Whole piece flipped (select faces to flip only those)":
        "Pieza entera invertida (selecciona caras para invertir solo esas)",
    "Loft: turn each section against the one before, in steps of one point of the section (a 4-point section turns by 90°).":
        "Loft: gira cada sección respecto a la anterior, en pasos de un punto de la sección (una sección de 4 puntos gira 90°).",
    "Blue faces are seen from behind. Flip turns the selected faces over; with no face selected it turns the whole piece inside out.":
        "Las caras azules se ven por detrás. Invertir da la vuelta a las caras seleccionadas; sin selección, a toda la pieza.",
    "Cancelled — nothing made":
        "Cancelado — no se creó nada",
    "Flipped the connected part of the selected face(s): {n} faces":
        "Parte conectada de la cara seleccionada invertida: {n} caras",
    "Whole piece flipped (select a face to flip only its part)":
        "Grupo entero invertido (selecciona una cara para invertir solo su parte)",
    "Blue faces are seen from behind. Flip turns over the connected part that holds the selected face; with nothing selected, the whole group.":
        "Las caras azules se ven por detrás. Invertir da la vuelta a la parte conectada de la cara seleccionada; sin selección, todo el grupo.",
    "Joined the other piece: now Apply to {tool} between them":
        "Otra pieza unida: aplica ahora {tool} entre ellas",
    "Light surface while editing":
        "Superficie ligera al editar",
    "Each edit shows a lighter surface at once and finishes the full smoothing when you pause (about a second). Faster to model with; untick to always build the full surface.":
        "Cada edición muestra al instante una superficie más ligera y termina el suavizado completo cuando haces una pausa (alrededor de un segundo). Más rápido para modelar; desmarca para construir siempre la superficie completa.",
    "Light surface kept: press Update look for the full smoothing":
        "Superficie ligera conservada: «Actualizar aspecto» da el suavizado completo",
    "Sketch": "Boceto",
    "Plane": "Plano",
    "Top (XY)": "Planta (XY)",
    "Side (XZ)": "Lateral (XZ)",
    "Front (YZ)": "Frente (YZ)",
    "Distance of the working plane from the origin.": "Distancia del plano de trabajo al origen.",
    "Polyline": "Polilínea",
    "Rectangle": "Rectángulo",
    "Circle": "Círculo",
    "Circle, 3 points": "Círculo, 3 puntos",
    "Arc, 3 points": "Arco, 3 puntos",
    "Arc": "Arco",
    "Move points": "Mover puntos",
    "Click the points; Enter, double click or right click ends it; click the first point to close.": "Haga clic en los puntos; Intro, doble clic o clic derecho termina; clic en el primer punto para cerrar.",
    "Click two opposite corners.": "Haga clic en dos esquinas opuestas.",
    "Click the centre, then a point on the circle.": "Haga clic en el centro y luego en un punto del círculo.",
    "Click three points on the circle.": "Haga clic en tres puntos del círculo.",
    "Click the start, a point on the arc, then the end.": "Haga clic en el inicio, un punto del arco y luego el final.",
    "Drag a point to move it; click a curve to select it; Delete removes the selected curve.": "Arrastre un punto para moverlo; haga clic en una curva para elegirla; Supr borra la curva elegida.",
    "Segments in a circle": "Segmentos por círculo",
    "A circle is cut into this many straight segments.": "Un círculo se corta en este número de segmentos rectos.",
    "Delete curve": "Borrar curva",
    "The three points line up: no circle.": "Los tres puntos están alineados: no hay círculo.",
    "The three points line up: no arc.": "Los tres puntos están alineados: no hay arco.",
    "Control-point curve": "Curva de puntos de control",
    "Click the control points of a smooth curve (cut into straight segments); Enter or right click ends it; click the first point to close.": "Haga clic en los puntos de control de una curva suave (cortada en segmentos rectos); Intro o clic derecho termina; clic en el primer punto para cerrar.",
    "Ellipse": "Elipse",
    "Click two opposite corners of its box.": "Haga clic en dos esquinas opuestas de su caja.",
    "Regular polygon": "Polígono regular",
    "Click the centre, then a corner.": "Haga clic en el centro y luego en un vértice.",
    "Drag a point to move it, drag a selected curve to move it whole; click a curve to select it; Delete removes the selected curve.": "Arrastre un punto para moverlo, arrastre una curva elegida para moverla entera; haga clic en una curva para elegirla; Supr borra la curva elegida.",
    "Polygon sides": "Lados del polígono",
    "Points": "Puntos",
    "points": "puntos",
    "Number of points of the selected curve: they are spread evenly along it.": "Número de puntos de la curva elegida: se reparten uniformemente a lo largo de ella.",
    "Parallel copy of the selected curve at this distance (outward for a closed shape; negative: inward).": "Copia paralela de la curva elegida a esta distancia (hacia fuera en una forma cerrada; negativo: hacia dentro).",
    "Mirror": "Espejo",
    "Copy of the selected curve reflected through this plane.": "Copia de la curva elegida reflejada por este plano.",
    "Fillet": "Empalme",
    "Round the selected point (Move points tool), or every sharp corner of the selected curve, with this radius.": "Redondea el punto elegido (herramienta Mover puntos), o cada esquina viva de la curva elegida, con este radio.",
    "Chamfer": "Chaflán",
    "Cut the selected point, or every sharp corner, at this distance.": "Corta el punto elegido, o cada esquina viva, a esta distancia.",
    "Cut at point": "Cortar en el punto",
    "Cut the selected curve in two at the selected point.": "Corta la curva elegida en dos en el punto elegido.",
    "Cut at plane": "Cortar en el plano",
    "Cut the selected curve where it crosses this plane.": "Corta la curva elegida donde cruza este plano.",
    "Cut at crossings": "Cortar en las intersecciones",
    "Cut the selected curve and the curves it crosses, on the same plane, at the crossing points.": "Corta la curva elegida y las curvas que cruza, en el mismo plano, en los puntos de cruce.",
    "Weld": "Soldar",
    "Join the selected curve to the curves whose ends are within this distance of its own.": "Une la curva elegida con las curvas cuyos extremos están a esta distancia de los suyos.",
    "Project onto the plane": "Proyectar sobre el plano",
    "Copy of the selected curve flattened onto the working plane chosen above.": "Copia de la curva elegida aplanada sobre el plano de trabajo elegido arriba.",
    "Make a SubD from the selected curve": "Hacer un SubD desde la curva elegida",
    "Close the ends": "Cerrar los extremos",
    "Fill": "Rellenar",
    "A flat SubD face inside the closed selected curve.": "Una cara SubD plana dentro de la curva cerrada elegida.",
    "Extrude": "Extruir",
    "Extrude the selected curve along the plane's normal by this distance: a closed block, or an open band without the ends.": "Extruye la curva elegida según la normal del plano esta distancia: un bloque cerrado, o una banda abierta sin los extremos.",
    "Select a curve first.": "Elija primero una curva.",
    "No corner to round: pick a point first.": "Ninguna esquina que redondear: elija primero un punto.",
    "Pick a point first (Move points tool).": "Elija primero un punto (herramienta Mover puntos).",
    "The curve does not cross that plane.": "La curva no cruza ese plano.",
    "No crossing found on this plane.": "No se encontró ninguna intersección en este plano.",
    "Nothing to weld within that distance.": "Nada que soldar a esta distancia.",
    "A flat face needs a closed curve.": "Una cara plana necesita una curva cerrada.",
    "Give a distance for the extrusion.": "Indique una distancia para la extrusión.",
    "SubD made from the curve — click a point, edge or face of the cage": "SubD creado desde la curva — haga clic en un punto, arista o cara de la jaula",
    "Projection": "Proyección",
    "Ctrl-click or Shift-click several curves to loft or sweep them.": "Ctrl-clic o Mayús-clic en varias curvas para unirlas (loft) o barrerlas.",
    "Make a SubD from the selected curve(s)": "Hacer un SubD desde la(s) curva(s) elegida(s)",
    "Direction": "Dirección",
    "Plane normal": "Normal al plano",
    "X axis": "Eje X",
    "Y axis": "Eje Y",
    "Z axis": "Eje Z",
    "Both sides": "Por ambos lados",
    "Size at the end (%)": "Tamaño al final (%)",
    "100 keeps the shape; less narrows it towards the far end.": "100 mantiene la forma; menos la estrecha hacia el extremo.",
    "Extrude the selected curve by this distance: a closed block, or an open band without the ends.": "Extruye la curva elegida esta distancia: un bloque cerrado, o una banda abierta sin los extremos.",
    "A smooth surface through the selected curves, in order along the direction they are spread in (use Segments between them).": "Una superficie suave a través de las curvas elegidas, en orden a lo largo de su disposición (Segmentos entre ellas).",
    "Carry the selected closed curve (profile) along the other selected curve (path).": "Lleva la curva cerrada elegida (perfil) a lo largo de la otra curva elegida (trayectoria).",
    "Around X": "Alrededor de X",
    "Around Y": "Alrededor de Y",
    "Around Z": "Alrededor de Z",
    "Segments around the axis.": "Segmentos alrededor del eje.",
    "Turn the selected curve around a world axis through the origin (a wheel, a rim, a body of revolution).": "Hace girar la curva elegida alrededor de un eje del mundo por el origen (rueda, llanta, cuerpo de revolución).",
    "Select at least two curves (Ctrl-click in the list).": "Elija al menos dos curvas (Ctrl-clic en la lista).",
    "Loft needs curves that are all closed or all open.": "El loft necesita curvas todas cerradas o todas abiertas.",
    "Select two curves: a closed profile and a path.": "Elija dos curvas: un perfil cerrado y una trayectoria.",
    "One of the two curves must be closed (the profile).": "Una de las dos curvas debe ser cerrada (el perfil).",
    "Values": "Valores",
    "Edit the selected curve": "Editar la curva elegida",
    "Radius": "Radio",
    "Position": "Posición",
    "Cut here": "Cortar aquí",
    "Number of points…": "Número de puntos…",
    "Right-click the curve where it must be cut.": "Clic derecho en la curva donde debe cortarse.",
    "Copy of the selected curve reflected through a plane (X = 0, Y = 0 or Z = 0: see Values).": "Copia de la curva elegida reflejada por un plano (X = 0, Y = 0 o Z = 0: véase Valores).",
    "Cut the selected curve where it crosses a plane (axis and position: see Values).": "Corta la curva elegida donde cruza un plano (eje y posición: véase Valores).",
    "Round the selected point (Move points tool), or every sharp corner of the selected curve.": "Redondea el punto elegido (herramienta Mover puntos), o cada esquina viva de la curva elegida.",
    "Cut the selected point, or every sharp corner.": "Corta el punto elegido, o cada esquina viva.",
    "Delete the selected curve.": "Borra la curva elegida.",
    "Use the plane of the picture selected in Reference images.": "Usar el plano de la imagen elegida en Imágenes de referencia.",
    "Select a reference picture first.": "Elija primero una imagen de referencia.",
    "Bridge / Drill": "Puente / Taladro",
    "Click a face (or an edge of an opening), then click the other one, facing it: the faces are removed and joined by a tube (a hole through the piece). Rings = rows of quads along the tube, Tube % = its size against the faces, Curved follows the faces' directions; faces with a different number of sides are matched. Twist turns the tube by that many points; set it before the second click.": "Haga clic en una cara (o una arista de una abertura) y luego en la otra, enfrente: las caras se quitan y se unen con un tubo (un agujero pasante). Anillos = filas de cuadriláteros a lo largo del tubo, Tubo % = su tamaño respecto a las caras, Curvo sigue la dirección de las caras; caras con distinto número de lados se igualan. Torsión gira el tubo ese número de puntos; ajústela antes del segundo clic.",
    "Rings": "Anillos",
    "Tube": "Tubo",
    "Curved": "Curvo",
    "Bridge / Drill: rows of quads along the tube.": "Puente / Taladro: filas de cuadriláteros a lo largo del tubo.",
    "Bridge / Drill: size of the tube against the faces (less than 100 leaves a flat collar around it).": "Puente / Taladro: tamaño del tubo respecto a las caras (menos de 100 deja un collar plano alrededor).",
    "Bridge / Drill: the tube leaves each face along its direction and curves to meet the other.": "Puente / Taladro: el tubo sale de cada cara según su dirección y se curva para unirse a la otra.",
    "An opening needs at least 3 points": "Una abertura necesita al menos 3 puntos",
    "Loops": "Bucles",
    "Click an edge: this many evenly spaced edge loops are cut across the ring of faces it belongs to. Slide moves a loop afterwards.": "Haga clic en una arista: este número de bucles de aristas, espaciados por igual, se corta a través del anillo de caras al que pertenece. Deslizar mueve un bucle después.",
    "Delete loop": "Borrar bucle",
    "Click an edge: the whole edge loop through it is removed (the faces on its two sides join), keeping the surface closed.": "Haga clic en una arista: se quita todo el bucle de aristas que la atraviesa (las caras de sus dos lados se unen), la superficie sigue cerrada.",
    "{n} loops cut": "{n} bucles cortados",
    "Loop deleted ({n} edges)": "Bucle borrado ({n} aristas)",
    "That loop cannot be deleted here (it needs faces on both sides)": "Este bucle no se puede borrar aquí (necesita caras a ambos lados)",
    "Analysis": "Análisis",
    "Zebra stripes": "Cebras",
    "Black and white stripes mirrored on the piece: stripes that run on smoothly across a join show continuity; a kink or a jump shows a crease or a gap. Redrawn when the camera stops.": "Franjas blancas y negras reflejadas en la pieza: franjas que continúan sin quiebre a través de una unión muestran continuidad; un codo o un salto muestra un pliegue o un hueco. Se redibuja cuando la cámara se detiene.",
    "Stripes across (Y)": "Franjas transversales (Y)",
    "Stripes along (X)": "Franjas longitudinales (X)",
    "Stripes up (Z)": "Franjas verticales (Z)",
    "Stripes": "Franjas",
    "Block from silhouettes": "Bloque desde las siluetas",
    "A closed, regular SubD block from the selected closed curves drawn on the Top, Side and Front planes (at least two views): the extruded silhouettes are intersected and a quad grid is shrunk on to the result. Set the divisions in Values.": "Un bloque SubD cerrado y regular desde las curvas cerradas elegidas, dibujadas en los planos Planta, Lateral y Frente (al menos dos vistas): se intersectan las siluetas extruidas y una malla de cuadriláteros se ajusta al resultado. Ajuste las divisiones en Valores.",
    "Block": "Bloque",
    "Block from silhouettes: number of quads along this axis.": "Bloque desde las siluetas: número de cuadriláteros a lo largo de este eje.",
    "Select closed curves on at least two of the Top, Side and Front planes (Ctrl-click in the list).": "Elija curvas cerradas en al menos dos de los planos Planta, Lateral y Frente (Ctrl-clic en la lista).",
    "The silhouettes do not overlap": "Las siluetas no se solapan",
    "Pictures behind the SubD bodies": "Imágenes detrás de los cuerpos SubD",
    "The SubD bodies are drawn in full over the pictures, whatever the picture's opacity.": "Los cuerpos SubD se dibujan completos sobre las imágenes, sea cual sea su opacidad.",
    'Import sketches': 'Importar bocetos',
    'Add the sketch curves saved in another IngeTrazo document (.igz). The curves stay editable; nothing else is imported.': 'Añade las curvas de boceto guardadas en otro documento IngeTrazo (.igz). Las curvas siguen siendo editables; no se importa nada más.',
    'No sketch curves in {name}.': 'No hay curvas de boceto en {name}.',
    '{n} sketch curves imported.': '{n} curvas de boceto importadas.',
    'Loose faces of the model ({n})': 'Caras sueltas del modelo ({n})',
    'The loose faces are still there: hide or erase them.': 'Las caras sueltas siguen ahí: ocúltalas o bórralas.',
    'Hidden': 'Ocultas',
    'Centre on origin': 'Centrar en el origen',
    'Move the whole piece so that the middle of its bounding box sits on the origin.': 'Mueve toda la pieza para que el centro de su caja envolvente quede en el origen.',
    'Set on the ground': 'Apoyar en el suelo',
    'Move the whole piece so that it is centred on the origin sideways and lengthways, and rests on the ground plane (lowest point at Z = 0).': 'Mueve toda la pieza: centrada en el origen a lo ancho y a lo largo, apoyada en el plano del suelo (punto más bajo en Z = 0).',
    'No SubD group to move': 'Ningún grupo SubD que mover',
    'Already there': 'Ya está en su sitio',
    'Piece moved to the origin': 'Pieza centrada en el origen',
    'Piece set on the ground': 'Pieza apoyada en el suelo',
    'Selected faces only': 'Solo las caras seleccionadas',
    'Stripes only on the faces selected in the cage (Shift+click adds faces); with no face selected, the whole piece.': 'Cebras solo en las caras seleccionadas de la jaula (Mayús+clic añade caras); sin cara seleccionada, toda la pieza.',
    'Import mesh…': 'Importar malla…',
    'Read an OBJ, PLY or OFF file straight into a SubD cage (polygons are kept, quads stay quads), with unit, up axis, turn, mirror and placement options.': 'Lee un archivo OBJ, PLY u OFF directamente como jaula SubD (se conservan los polígonos, los cuadrados siguen siendo cuadrados), con opciones de unidad, eje vertical, giro, espejo y colocación.',
    'Export…': 'Exportar…',
    'Write the active SubD piece as OBJ or PLY: its cage, or the smooth surface.': 'Escribe la pieza SubD activa como OBJ o PLY: su jaula o la superficie suave.',
    'Import a mesh as a SubD cage': 'Importar una malla como jaula SubD',
    'Auto (from the size)': 'Auto (según el tamaño)',
    'Metres': 'Metros',
    'Centimetres': 'Centímetros',
    'Millimetres': 'Milímetros',
    'Inches': 'Pulgadas',
    'Feet': 'Pies',
    'Z is up (IngeTrazo)': 'Z hacia arriba (IngeTrazo)',
    'Y is up (many modellers)': 'Y hacia arriba (muchos modeladores)',
    'X is up': 'X hacia arriba',
    'On the ground, centred': 'Sobre el suelo, centrado',
    'Middle on the origin': 'Centro en el origen',
    'As in the file': 'Como en el archivo',
    'Mirror left-right (X)': 'Espejo izquierda-derecha (X)',
    'Flip the faces': 'Invertir las caras',
    'One SubD group per object of the file': 'Un grupo SubD por objeto del archivo',
    'Points closer than this are joined into one.': 'Los puntos más cercanos que esto se unen en uno.',
    'Unit of the file': 'Unidad del archivo',
    'Up axis': 'Eje vertical',
    'Turn about Z': 'Giro alrededor de Z',
    'Scale': 'Escala',
    'Placement': 'Colocación',
    'Join points within': 'Unir puntos a menos de',
    'Import': 'Importar',
    '{name}: {faces} faces, {points} points': '{name}: {faces} caras, {points} puntos',
    'unit guessed: {u}': 'unidad supuesta: {u}',
    'Size after import: {x} × {y} × {z}': 'Tamaño tras importar: {x} × {y} × {z}',
    'Could not read the file: {err}': 'No se pudo leer el archivo: {err}',
    'That mesh has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.': 'Esta malla tiene {v0} caras: una jaula debe ser gruesa (menos de {max_faces}). Simplifícala antes.',
    'Imported {n} SubD group(s) from the file': '{n} grupo(s) SubD importado(s) desde el archivo',
    'Export the SubD piece': 'Exportar la pieza SubD',
    'The cage (quads)': 'La jaula (cuadrados)',
    'The smooth surface': 'La superficie suave',
    'Write': 'Escribir',
    'Smoothing levels': 'Niveles de suavizado',
    'Format': 'Formato',
    'Unit': 'Unidad',
    'Export': 'Exportar',
    'No SubD group to export': 'Ningún grupo SubD que exportar',
    'Exported {n} faces to {name}': '{n} caras exportadas a {name}',
    'Length along X': 'Longitud en X',
    'Type the length you want along X: the scale follows.': 'Escribe la longitud deseada en X: la escala se ajusta.',
    'Number of sides': 'Número de lados',
    'Move by values': 'Mover por valores',
    'Whole piece': 'Pieza entera',
    'Handles and values act on the whole piece, even when points, edges or faces are selected. The handles also appear on the piece when you select it whole (triple-click).': 'Los tiradores y los valores actúan sobre toda la pieza, aunque haya puntos, aristas o caras seleccionados. Los tiradores también aparecen en la pieza cuando la selecciona entera (triple clic).',
    'Relative (move by)': 'Relativo (mover)',
    'Absolute (go to)': 'Absoluto (ir a)',
    'Relative: move by the typed amounts. Absolute: put the middle of the selection (or of the piece) at the typed coordinates.': 'Relativo: mueve las cantidades escritas. Absoluto: pone el centro de la selección (o de la pieza) en las coordenadas escritas.',
    'Press Enter to move.': 'Enter para mover.',
    'Move': 'Mover',
    'Move until…': 'Mover hasta…',
    'Click a point, an edge or a face of another piece, of the model or of a sketch: the selection (or, for the whole piece, the point you first click on it) goes there. Esc cancels.': 'Haz clic en un punto, arista o cara de otra pieza, del modelo o de un boceto: la selección (o, en la pieza entera, el punto que primero pulsas en ella) va allí. Esc cancela.',
    'Any direction': 'Cualquier dirección',
    'Along X only': 'Solo en X',
    'Along Y only': 'Solo en Y',
    'Along Z only': 'Solo en Z',
    'Along one axis only, the piece slides until it reaches the coordinate of the target on that axis.': 'En un solo eje, la pieza se desliza hasta la coordenada del objetivo en ese eje.',
    'No SubD piece selected': 'Ninguna pieza SubD seleccionada',
    'whole piece (nothing selected)': 'pieza entera (nada seleccionado)',
    'whole piece': 'pieza entera',
    '<b>Acts on:</b> {what}': '<b>Actúa sobre:</b> {what}',
    '<b>Acts on:</b> {n} point(s) of the selection': '<b>Actúa sobre:</b> {n} punto(s) de la selección',
    'Moved by {x}, {y}, {z}': 'Movido {x}, {y}, {z}',
    'Click the point of the piece to bring (Esc cancels)': 'Haz clic en el punto de la pieza que quieres llevar (Esc cancela)',
    'Click the target: a point, an edge or a face (Esc cancels)': 'Haz clic en el objetivo: un punto, una arista o una cara (Esc cancela)',
    'Cancelled': 'Cancelado',
    'Nothing to snap to here': 'Nada a lo que acoplarse aquí',
    'Now click the target: a point, an edge or a face': 'Ahora haz clic en el objetivo: un punto, una arista o una cara',
    'Point': 'Punto',
    'Midpoint': 'Punto medio',
    'Edge': 'Arista',
    'Face': 'Cara',
    ' ({k} group(s) left without a partner)': ' ({k} grupo(s) sin pareja)',
    'A group of faces closing on itself has no opening to bridge': 'Un grupo de caras cerrado sobre sí mismo no tiene abertura que unir',
    'A group of faces must have one simple contour (no hole, no pinch)': 'Un grupo de caras debe tener un solo contorno simple (sin agujero ni estrangulamiento)',
    'Bridge: select at least two separate faces or groups of faces': 'Puente: selecciona al menos dos caras o grupos de caras separados',
    'Bridge: select faces': 'Puente: selecciona caras',
    'Grow F: select faces': 'Empujar F: selecciona caras',
    '{n} faces extruded with a separating edge': '{n} caras extruidas con una arista de separación',
    '{n} faces pulled along their normals': '{n} caras tiradas a lo largo de sus normales',
    '{n} bridges made': '{n} puentes hechos',
    'Separating edge (Ctrl)': 'Arista de separación (Ctrl)',
    'Several faces selected: without it they are pulled along their normals (no new edge, the faces around follow); with it, or with Ctrl held, they are extruded as one block and a separating loop of edges is made along their contour.': 'Varias caras seleccionadas: sin esta opción se tiran a lo largo de sus normales (sin arista nueva, las caras vecinas las siguen); con ella, o con Ctrl pulsado, se extruyen en bloque y se crea un bucle de aristas de separación a lo largo de su contorno.',
    'The groups touch each other: pick faces that do not share a point': 'Los grupos se tocan: elige caras que no compartan ningún punto',
    'Palettes': 'Paletas',
    'SubD tools': 'Herramientas SubD',
    'SubD sketch': 'Boceto SubD',
    'Put the palettes back at their first place': 'Devolver las paletas a su sitio original',
    'The tool icons live in small floating palettes: drag them by their grip, flip them horizontal / vertical, close them here or with their cross.': 'Los iconos de herramientas están en pequeñas paletas flotantes: arrástrelas por su asa, páselas a horizontal / vertical, ciérrelas aquí o con su cruz.',
    'Drag to move the palette': 'Arrastrar para mover la paleta',
    'Horizontal / vertical': 'Horizontal / vertical',
    'Close the palette (call it back from the SubD column)': 'Cerrar la paleta (volver a llamarla desde la columna SubD)',
    'Original size': 'Tamaño original',
    'Drag to change the number of lines, double-click: original size': 'Arrastrar para cambiar el número de líneas, doble clic: tamaño original',
    'Float the palette': 'Hacer flotante la paleta',
    'Dock in the toolbars': 'Acoplar en las barras de herramientas',
    'cage kept ({n} faces)': 'jaula conservada ({n} caras)',
    'Cage restored: {n} faces': 'Jaula restaurada: {n} caras',
    "Reference images": "Imágenes de referencia",
    "Photos or plans placed on a view plane, to model over. Give each one its view and its real width.": "Fotos o planos colocados en un plano de vista, para modelar encima. Da a cada una su vista y su ancho real.",
    "Add image…": "Añadir imagen…",
    "Remove": "Quitar",
    "Side (profile)": "Perfil",
    "Top (plan)": "Planta",
    "Front": "Frente",
    "Rear": "Trasera",
    "View": "Vista",
    "Left edge": "Borde izquierdo",
    "Bottom edge": "Borde inferior",
    "Plane offset": "Desplazamiento del plano",
    "Moves the picture's plane along its normal.": "Mueve el plano de la imagen a lo largo de su normal.",
    "Opacity": "Opacidad",
    "Flip": "Invertir",
    "Visible": "Visible",
    "Lock": "Bloquear",
    "Center on the symmetry axis": "Centrar en el eje de simetría",
    "Puts the picture's middle on the origin, sideways (and lengthways for a plan).": "Pone el centro de la imagen en el origen, a lo ancho (y a lo largo en una planta).",
    "Could not read the image.": "No se pudo leer la imagen.",
    "Tools": "Herramientas",
    "Show or hide the tool icons.": "Muestra u oculta los iconos de las herramientas.",
    "Length": "Largo",
    "Keep proportions": "Mantener proporciones",
    "Snap to the other pictures": "Imantar a las otras imágenes",
    "While you drag a picture, its edges and middle line up with those of the other pictures and with the origin.": "Al arrastrar una imagen, sus bordes y su centro se alinean con los de las otras imágenes y con el origen.",
    "-Y side": "Lado -Y",
    "+Y side": "Lado +Y",
    "Middle": "Centro",
    "Bottom": "Abajo",
    "Top": "Arriba",
    "-X end": "Extremo -X",
    "+X end": "Extremo +X",
    "Puts this picture's plane at the {where} of the other pictures' box.": "Pone el plano de esta imagen en el {where} de la caja de las otras imágenes.",
    "low end": "extremo bajo",
    "middle": "centro",
    "high end": "extremo alto",
    "No other picture gives a box to place it in.": "Ninguna otra imagen da una caja donde colocarla.",
    'Up to': 'Hasta',
    'Place the handle': 'Colocar el tirador',
    'Orient the handle': 'Orientar el tirador',
    'World axes': 'Ejes del mundo',
    'Click an arrow of the handle (optional), then a point, an edge or a face: the selection travels until its handle reaches it. The distance stays in the value box.': 'Haga clic en una flecha del tirador (opcional) y luego en un punto, una arista o una cara: la selección avanza hasta que su tirador lo alcanza. La distancia queda en el cuadro de valor.',
    'Click a point, an edge or a face: the handles sit there, and turning goes round it.': 'Haga clic en un punto, una arista o una cara: los tiradores se colocan allí y el giro se hace alrededor.',
    'Click an edge: the red arrow follows it. Click a face: the blue arrow goes along its normal.': 'Haga clic en una arista: la flecha roja la sigue. Haga clic en una cara: la flecha azul sigue su normal.',
    'The handle back in the middle of the selection, along X, Y and Z.': 'El tirador vuelve al centro de la selección, según X, Y y Z.',
    'Handle back on the world axes': 'Tirador de nuevo en los ejes del mundo',
    'Click an arrow of the handle to go along it, or the target directly (Esc cancels)': 'Haga clic en una flecha del tirador para ir según ella, o directamente en el destino (Esc cancela)',
    'Click where the handle goes: a point, an edge or a face (Esc cancels)': 'Haga clic donde va el tirador: un punto, una arista o una cara (Esc cancela)',
    'Click an edge or a face to turn the handle onto it (Esc cancels)': 'Haga clic en una arista o una cara para orientar el tirador sobre ella (Esc cancela)',
    'Along {axis}: now click the target': 'Según {axis}: ahora haga clic en el destino',
    'Click an edge or a face to orient the handle': 'Haga clic en una arista o una cara para orientar el tirador',
    'Handle placed: {what}': 'Tirador colocado: {what}',
    'Handle turned onto: {what}': 'Tirador orientado: {what}',
    'Select something on the piece first': 'Seleccione primero algo en la pieza',
    '{what} - type a value to change it': '{what} - escriba un valor para cambiarlo',
    'Ctrl: extruding a new block': 'Ctrl: extrusión de un bloque nuevo',
    'Pulling': 'Tirar',
    'Pulled': 'Tirado',
    'More': 'Más',
    'Join, convert, import, export, reference images, zebra stripes, smoothing, finish...': 'Unir, convertir, importar, exportar, imágenes de referencia, cebra, suavizado, terminar…',
    'Full column': 'Columna completa',
    'Show every setting of the panel, as before. Unticked, the column keeps only what the selection needs; the rest is under More and in the right-click menu.': 'Muestra todos los ajustes del panel, como antes. Desmarcada, la columna solo guarda lo que necesita la selección; el resto está en Más y en el menú del clic derecho.',
    'Convert the selected group to SubD': 'Convertir el grupo seleccionado en SubD',
    'Reference images…': 'Imágenes de referencia…',
    'Select a group in the model first': 'Seleccione primero un grupo en el modelo',
    'Show or hide the cage': 'Mostrar u ocultar la jaula',
    'Sketch tools (their own palette)': 'Herramientas de boceto (su propia paleta)',
    'More: join, convert, import, export, smoothing, zebra stripes, reference images...': 'Más: unir, convertir, importar, exportar, suavizado, cebra, imágenes de referencia…',
    'Finish: keep the smooth surface as an ordinary group (the cage stays stored in it)': 'Terminar: conserva la superficie suave como un grupo normal (la jaula queda guardada en él)',
    'Off (the default): every edge rounds, as in the modeller the cage comes from. On: edges where two faces meet at more than this angle stay sharp (useful for a boxy CAD mesh).': 'Desmarcado (por defecto): todas las aristas se redondean, como en el modelador de donde viene la jaula. Marcado: las aristas donde dos caras forman más de este ángulo quedan vivas (útil para una malla CAD en caja).',
    'Check the unit': 'Compruebe la unidad',
    '{n} sides': '{n} lados',
    '{n} segments': '{n} segmentos',
    'A length, two sizes (600;400) or a number of sides (8s); Enter applies, Esc cancels': 'Una longitud, dos tamaños (600;400) o un número de lados (8s); Intro aplica, Esc cancela',
    'This tool takes clicks only': 'Esta herramienta solo funciona con clics',
    'Click the first point, then type the value': 'Haga clic en el primer punto y luego escriba el valor',
    '{n} pieces copied': '{n} piezas copiadas',
    '{n} pieces turned {a}°': '{n} piezas giradas {a}°',
    '{n} pieces moved {v} - type a value to change it': '{n} piezas movidas {v} - escriba un valor para cambiarlo',
    'Piece copied - type a value to change the distance': 'Pieza copiada - escriba un valor para cambiar la distancia',
    'Surface made between the two edges: {n} faces added': 'Superficie creada entre los dos bordes: {n} caras añadidas',
    'Each edge must have at least one segment': 'Cada borde debe tener al menos un segmento',
    'The two edges must not touch': 'Los dos bordes no deben tocarse',
    'Loft: select two or more faces, or two open edges (click one, Shift+click the others)': 'Loft: seleccione dos o más caras, o dos bordes abiertos (haga clic en uno, Mayús+clic en los otros)',
    'Select: whole pieces': 'Selección: piezas enteras',
    "A selection box picks whole pieces (IngeTrazo's own selection).": 'Un marco de selección toma piezas enteras (la selección de IngeTrazo).',
    'Select: points': 'Selección: puntos',
    'A selection box, a lasso or the brush picks points of the cage.': 'Un marco, un lazo o el pincel toma puntos de la jaula.',
    'Select: edges': 'Selección: aristas',
    'A selection box, a lasso or the brush picks edges of the cage.': 'Un marco, un lazo o el pincel toma aristas de la jaula.',
    'Select: faces': 'Selección: caras',
    'A selection box, a lasso or the brush picks faces of the cage.': 'Un marco, un lazo o el pincel toma caras de la jaula.',
    'Select: sketch curves': 'Selección: curvas de boceto',
    'A selection box, a lasso or the brush picks sketch curves (to extrude, fill or loft them together).': 'Un marco, un lazo o el pincel toma curvas de boceto (para extruirlas, rellenarlas o unirlas juntas).',
    'Selection box': 'Marco de selección',
    'Drag left to right: what lies wholly inside. Right to left: what it touches too.': 'De izquierda a derecha: lo que queda totalmente dentro. De derecha a izquierda: también lo que toca.',
    'Lasso': 'Lazo',
    'Draw a loop round what to pick.': 'Trace un lazo alrededor de lo que hay que tomar.',
    'Brush': 'Pincel',
    'Paint over what to pick.': 'Pinte sobre lo que hay que tomar.',
    'Shift adds to the selection, Ctrl takes away.': 'Mayús añade a la selección, Ctrl quita.',
    '{n} {what} selected': '{n} {what} seleccionados',
    'points': 'puntos',
    'edges': 'aristas',
    'faces': 'caras',
    '{n} curves chosen (Shift adds, Ctrl removes)': '{n} curvas elegidas (Mayús añade, Ctrl quita)',
    'Column': 'Columna',
    'Choose what the column shows: tick the blocks you want (for example only Sketch and Reference images).': 'Elegir lo que muestra la columna: marque los bloques que quiera (por ejemplo solo Boceto e Imágenes de referencia).',
    'Tool settings and Apply': 'Ajustes de la herramienta y Aplicar',
    'Palette choice': 'Elección de paletas',
    'Selection on the skin, cage, symmetry, soft': 'Selección sobre la piel, jaula, simetría, suave',
    'Show everything': 'Mostrar todo',
    'Simple column': 'Columna simple',
    'control points': 'puntos de control',
    'Isolate the selection': 'Aislar la selección',
    'Sew the isolated zone back': 'Volver a coser la zona aislada',
    'Select the faces to isolate first (click, box, lasso or brush)': 'Seleccione primero las caras que aislar (clic, marco, lazo o pincel)',
    'That is the whole piece: select only a part of it': 'Es la pieza entera: seleccione solo una parte',
    'isolated': 'aislado',
    'Zone isolated: {n} faces (the rest, {m} faces, waits beside it). Work on it, then More ▸ Sew the isolated zone back': 'Zona aislada: {n} caras (el resto, {m} caras, espera al lado). Trabaje en ella y luego Más ▸ Volver a coser la zona aislada',
    'No isolated zone here': 'No hay zona aislada aquí',
    'Sewn back, but {k} of the {n} seam points had moved and stay apart (Ctrl+Z to go back to the isolated zone)': 'Cosida, pero {k} de los {n} puntos de la costura se habían movido y quedan separados (Ctrl+Z para volver a la zona aislada)',
    'Sewn back: one piece again ({n} faces)': 'Cosida: de nuevo una sola pieza ({n} caras)',
    'Subdivision steps the surface is built with. Auto keeps it light; each step multiplies the triangles by 4.': 'Número de subdivisiones de la superficie. Auto la mantiene ligera; cada nivel multiplica los triángulos por 4.',
    'Smoothing level': 'Nivel de suavizado',
    'Show the cage after import': 'Mostrar la jaula tras importar',
    'light, adapted to the size': 'ligero, adaptado al tamaño',
    '≈ {n} triangles': '≈ {n} triángulos',
    'slow': 'lento',
    'No SubD piece here: choose Pieces to select ordinary groups': 'No hay pieza SubD aquí: elija Piezas para seleccionar grupos normales',
    '{n} pieces selected': '{n} pieza(s) seleccionada(s)',
    'Nothing selected: the lasso must hold a whole piece': 'Nada seleccionado: el lazo debe rodear una pieza entera',
    'Hide the others': 'Ocultar los demás',
    'Hide this one': 'Ocultar este',
    'Show all': 'Mostrar todo',
    'Other groups hidden (Show all brings them back)': 'Otros grupos ocultos (Mostrar todo los recupera)',
    'Piece hidden (Show all brings it back)': 'Pieza oculta (Mostrar todo la recupera)',
    'Everything shown': 'Todo visible',
    '0 (the cage itself, fastest)': '0 (la propia jaula, lo más rápido)',
    'Brush size: {n} px ([ and ] to change it)': 'Tamaño del pincel: {n} px ([ y ] para cambiarlo)',
    'Select through': 'Seleccionar a través',
    'On: the box, the lasso and the brush also take what is hidden behind (the far side of an arm). Off: only what you see.': 'Activado: el marco, el lazo y el pincel también toman lo que está oculto detrás (el otro lado de un brazo). Desactivado: solo lo que ve.',
    'Select through: on': 'Selección a través: activada',
    'Select through: off': 'Selección a través: desactivada',
    'rest': 'resto',
    'Select the faces to work on first (click, box, lasso or brush)': 'Seleccione primero las caras que trabajar (clic, marco, lazo o pincel)',
    'Work zone: {n} faces to edit (the rest of the piece stays as it is). More ▸ End the work zone when done': 'Zona de trabajo: {n} caras que editar (el resto de la pieza queda igual). Más ▸ Terminar la zona de trabajo al acabar',
    'No work zone here': 'No hay zona de trabajo aquí',
    'Work zone ended: the whole piece again ({n} faces)': 'Zona de trabajo terminada: de nuevo la pieza entera ({n} caras)',
    'End the work zone': 'Terminar la zona de trabajo',
    'Work on the selection': 'Trabajar en la selección',
    'Select points, edges or faces to pull': 'Seleccione puntos, aristas o caras que tirar',
    "{n} points pulled along the surface's normal": '{n} puntos tirados según la normal de la superficie',
    'Moving the curves': 'Moviendo las curvas',
    'Turning the curves': 'Girando las curvas',
    'Pulling the curves into a surface': 'Tirando de las curvas en superficie',
    '{n} curves moved': '{n} curva(s) movida(s)',
    '{n} curves turned': '{n} curva(s) girada(s)',
    '{n} curves copied': '{n} curva(s) copiada(s)',
    'Piece deleted — Ctrl+Z brings it back': 'Pieza borrada — Ctrl+Z la recupera',
    'The other piece joined this one, so both can be worked on together (Ctrl+Z to undo)': 'La otra pieza se unió a esta para trabajarlas juntas (Ctrl+Z para deshacer)',
    'Close the volume': 'Cerrar el volumen',
    'No flat opening to close: select the edges of an opening and use Close or Bridge': 'Ninguna abertura plana que cerrar: seleccione las aristas de una abertura y use Cerrar o Puente',
    '{n} lids put on the openings': '{n} tapa(s) puesta(s) en las aberturas',
    '{n} not flat left open (Close or Bridge on their edges)': '{n} no plana(s) quedan abiertas (Cerrar o Puente en sus aristas)',
    'the piece is a closed volume': 'la pieza es un volumen cerrado',
    'part': 'parte',
    'No opening could be closed cleanly here: try Bridge on its edges': 'Ninguna abertura se puede cerrar limpiamente aquí: pruebe Puente en sus aristas',
    '{n} left open (Bridge on their edges)': '{n} dejada(s) abierta(s) (Puente en sus aristas)',
    'Scaled {f} - type a factor or a size to change it': 'Escalado {f} - escriba un factor o un tamaño para cambiarlo',
    '{n} pieces scaled {f}': '{n} piezas escaladas {f}',
    'Move: drag a coloured tip to slide the selection along that axis.\nScale: drag a small square on an arrow to stretch along that axis, or the white square in the middle to scale every way, about the middle of the selection (Alt: about the anchor point; Ctrl: steps of 5 %); type a factor (1.5, 150%) or a size with its unit.\nRotate: drag a coloured ring to turn the selection around that axis (hold Ctrl to snap to 15 degrees).\nBoth are shown by default; pick one to keep the view clear.': 'Mover: arrastra una punta de color para deslizar la selección a lo largo de ese eje.\nEscalar: arrastra un cuadrito sobre una flecha para estirar a lo largo de ese eje, o el cuadrado blanco del centro para escalar en todas las direcciones, alrededor del centro de la selección (Alt: alrededor del punto de anclaje; Ctrl: pasos de 5 %); escribe un factor (1,5, 150%) o un tamaño con su unidad.\nGirar: arrastra un anillo de color para girar la selección alrededor de ese eje (Ctrl: pasos de 15 grados).\nAmbos se muestran por defecto; elige uno para despejar la vista.',
    'Ctrl+Alt: extruding each face along its own normal': 'Ctrl+Alt: extrusión de cada cara según su propia normal',
    '{n} faces extruded each along its own normal': '{n} caras extruidas cada una según su normal',
    'Pick a sketch line as the axis…': 'Elegir una línea de boceto como eje…',
    'Mirror: click a sketch line (the mirror runs along it), or press X, Y or Z for the plane X = 0, Y = 0 or Z = 0 — Esc cancels': 'Simetría: haga clic en una línea de boceto (el espejo pasa por ella), o pulse X, Y o Z para el plano X = 0, Y = 0 o Z = 0 — Esc cancela',
    'Revolve: click a sketch line (the axis), or press X, Y or Z for a world axis through the origin — Esc cancels': 'Revolución: haga clic en una línea de boceto (el eje), o pulse X, Y o Z para un eje por el origen — Esc cancela',
    'No sketch line there: click a line, or press X, Y or Z': 'No hay línea de boceto aquí: haga clic en una línea, o pulse X, Y o Z',
    'That line crosses the sketch plane: pick a line lying in it': 'Esa línea atraviesa el plano del boceto: elija una línea contenida en él',
    '{n} pts': '{n} pts',
    '{n} points — + / - to change': '{n} puntos — + / - para cambiar',
    'Copy of the selected curve reflected across a line: click a sketch line in the view, or press X, Y or Z for the plane X = 0, Y = 0 or Z = 0.': 'Copia de la curva elegida, en espejo respecto a una línea: haga clic en una línea de boceto en la vista, o pulse X, Y o Z para el plano X = 0, Y = 0 o Z = 0.',
    'Turn the selected curve around an axis: click a sketch line in the view, or press X, Y or Z for a world axis through the origin (a wheel, a rim, a body of revolution). Angle and segments: see Values.': 'Gira la curva elegida alrededor de un eje: haga clic en una línea de boceto en la vista, o pulse X, Y o Z para un eje por el origen (una rueda, una llanta, un cuerpo de revolución). Ángulo y segmentos: ver Valores.',
    'Click to drop a point: on a face, an edge or a point of a piece or of the model, on a sketch line, or on the working plane. Move until snaps to it.': 'Haga clic para colocar un punto: en una cara, una arista o un punto de una pieza o del modelo, en una línea de boceto, o en el plano de trabajo. Mover hasta se engancha a él.',
    'Point dropped on: {what}': 'Punto colocado en: {what}',
    'the working plane': 'el plano de trabajo',
    'SubD surface': 'superficie SubD',
    '{name} no longer follows its curve: its faces were changed': '{name} ya no sigue su curva: sus caras cambiaron',
    'The axis line is gone': 'La línea del eje ya no existe',
    'Select closed curves on at least two of the Top, Side and Front planes (Ctrl-click in the list).': 'Seleccione curvas cerradas en al menos dos de los planos Superior, Lateral y Frontal (Ctrl+clic en la lista).',
    '{n} curve(s) deleted': '{n} curva(s) eliminada(s)',
    'Type the value; Tab goes to the next one (size, points, sides), Enter applies, Esc cancels': 'Escriba el valor; Tab pasa al siguiente (tamaño, puntos, lados), Intro aplica, Esc cancela',
    'Paint over what to pick. Its size: Ctrl + mouse wheel, or + / - (also [ and ]).': 'Pinte sobre lo que hay que tomar. Su tamaño: Ctrl + rueda del ratón, o + / - (también [ y ]).',
    'Brush size: {n} px (Ctrl + wheel, + / - or [ ] to change it)': 'Tamaño del pincel: {n} px (Ctrl + rueda, + / - o [ ] para cambiarlo)',
    'Scaling the curves (Alt: about the middle of the handles)': 'Escalando las curvas (Alt: alrededor del centro de los tiradores)',
    '{n} curves scaled': '{n} curvas escaladas',
    'Point deleted ({n} left)': 'Punto eliminado (quedan {n})',
    'Nothing selected': 'Nada seleccionado',
    'Drag a point to move it, drag a selected curve to move it whole; click a curve to select it. Delete: the clicked point (in red), else the selected curve.': 'Arrastre un punto para moverlo, arrastre una curva elegida para moverla entera; haga clic en una curva para elegirla. Supr: el punto pulsado (en rojo), si no la curva elegida.',
    'Drawing on the SubD surface': 'Dibujando sobre la superficie SubD',
    'Most of it is off the SubD surface: drawn on its plane': 'La mayor parte queda fuera de la superficie SubD: dibujado en su plano',
    'Sheet of {n} faces pulled into a closed volume': 'Lámina de {n} caras estirada en un volumen cerrado',
    'Cut: click the curve where to cut it (it snaps to its middle near it) — Enter: the middle of the chosen curve — Esc cancels': 'Cortar: haga clic en la curva donde cortarla (cerca de su mitad, se ajusta a la mitad) — Intro: la mitad de la curva elegida — Esc cancela',
    'Nothing to cut there (an end of the curve)': 'Nada que cortar aquí (un extremo de la curva)',
    'Cut: drag the new point, or its arrows to move it along X, Y or Z': 'Cortada: arrastre el nuevo punto, o sus flechas para moverlo según X, Y o Z',
    'No sketch curve there: click on a curve': 'No hay curva de boceto aquí: haga clic en una curva',
    'Middle': 'Mitad',
    'Moving the point along {v0}': 'Moviendo el punto según {v0}',
    'Cut a curve in two where you click it (near its middle: the middle; Enter: the middle). The new point gets X, Y, Z arrows.': 'Corta una curva en dos donde la pulsa (cerca de la mitad: en la mitad; Intro: la mitad). El nuevo punto recibe flechas X, Y, Z.',
    '{n} lids put along the guide curve': '{n} tapas puestas a lo largo de la curva guía',
    'Loop of {n} edges': 'Bucle de {n} aristas',
    'Loop of {n} faces': 'Bucle de {n} caras',
    'Shift+double-click adds a loop': 'Mayús+doble clic añade un bucle',
    '{n} joined curves chosen (Shift+double-click adds)': '{n} curvas unidas elegidas (Mayús+doble clic añade)',
    'Extract the curves (sketch)': 'Extraer las curvas (boceto)',
    'Select edges (double-click: a loop) or faces first': 'Seleccione primero aristas (doble clic: un bucle) o caras',
    'SubD curve': 'Curva SubD',
    '{n} sketch curves taken from the piece (chosen)': '{n} curvas de boceto sacadas de la pieza (elegidas)',
    'A closed curve has no end to weld.': 'Una curva cerrada no tiene extremo que soldar.',
    '{n} curves welded into one': '{n} curvas soldadas en una sola',
    'closed': 'cerrada',
    'Join the selected curve to the curves whose ends are within this distance of its own. With several curves chosen: those are joined end to end (small gaps closed).': 'Une la curva elegida con las curvas cuyos extremos están a menos de esta distancia de los suyos. Con varias curvas elegidas: se unen extremo con extremo (se cierran pequeños huecos).',
    'Other curves hidden (Show all curves brings them back)': 'Otras curvas ocultas (Mostrar todas las curvas las recupera)',
    'All sketch curves shown': 'Todas las curvas de boceto mostradas',
    'Hide the other curves': 'Ocultar las demás curvas',
    'Hide these curves': 'Ocultar estas curvas',
    'Show all curves': 'Mostrar todas las curvas',
    'Fewer control points': 'Menos puntos de control',
    'The chosen curves become smooth curves through that many control points, evenly spread (a curve taken from a piece is light to edit then). Live preview while you type.': 'Las curvas elegidas pasan a ser curvas suaves que pasan por ese número de puntos de control, repartidos con regularidad (una curva sacada de una pieza es entonces ligera de editar). Vista previa en directo al escribir.',
    'Control points': 'Puntos de control',
    '{n} curves now have {k} control points': '{n} curvas tienen ahora {k} puntos de control',
    'Copied {n} curves of the piece: Ctrl+V pastes them as sketch curves': '{n} curvas de la pieza copiadas: Ctrl+V las pega como curvas de boceto',
    'Copied {n} sketch curves: Ctrl+V pastes a copy': '{n} curvas de boceto copiadas: Ctrl+V pega una copia',
    'Pasted {n} sketch curves (chosen)': '{n} curvas de boceto pegadas (elegidas)',
    'Keep the symmetry': 'Mantener la simetría',
    'Mirror: the copy stays the mirror of its curve, both ways, until you lift it (right-click on the curve).': 'Simetría: la copia sigue siendo el espejo de su curva, en ambos sentidos, hasta que levante el vínculo (clic derecho en la curva).',
    'Lift the symmetry': 'Levantar la simetría',
    'Symmetry lifted ({n})': 'Simetría levantada ({n})',
    'No kept symmetry on these curves': 'Ninguna simetría mantenida en estas curvas',
    'Number of points of the selected curve, spread evenly along it (a control-point curve keeps its smooth shape).': 'Número de puntos de la curva seleccionada, repartidos de forma regular (una curva de puntos de control sigue suave).',
    'Control points in a circle': 'Puntos de control de un círculo',
    'Circles, ellipses and arcs are smooth curves with this many control points for a full turn (light to make SubD from).': 'Círculos, elipses y arcos son curvas suaves con este número de puntos de control por vuelta completa (ligeras para hacer SubD).',
    'Symmetry on — {n} points have no mirror point and move alone: right-click ▸ Make symmetric': 'Simetría activada — {n} puntos no tienen punto espejo y se mueven solos: clic derecho ▸ Hacer simétrico',
    'Make symmetric (keep this side)': 'Hacer simétrico (conservar este lado)',
    'Nothing to make symmetric': 'Nada que hacer simétrico',
    '{n} points made symmetric': '{n} puntos hechos simétricos',
    '{n} points too far from any mirror point were left': '{n} puntos demasiado lejos de cualquier punto espejo se dejaron',
    'Booleans: make the first piece active, then right-click the second one': 'Booleanas: activa la primera pieza y luego haz clic derecho en la segunda',
    'Booleans: refine the cages {n}×': 'Booleanas: refinar las jaulas {n}×',
    'Close the cut': 'Cerrar el corte',
    'Cut and booleans': 'Corte y booleanas',
    'Cut with the plane of the selected face': 'Cortar con el plano de la cara seleccionada',
    'Cut with the sketch plane': 'Cortar con el plano de boceto',
    'Cut «{a}» with «{b}»': 'Cortar «{a}» con «{b}»',
    'Cut: one side kept': 'Corte: un lado conservado',
    'Cut: {n} pieces': 'Corte: {n} piezas',
    'Intersection done': 'Intersección hecha',
    'Intersection of «{a}» and «{b}»': 'Intersección de «{a}» y «{b}»',
    'Keep both sides': 'Conservar ambos lados',
    'Keep the back side': 'Conservar el lado trasero',
    'Keep the front side': 'Conservar el lado delantero',
    'Keep the second piece': 'Conservar la segunda pieza',
    'Options': 'Opciones',
    'Select a face first': 'Selecciona primero una cara',
    'Sharp seam': 'Unión viva',
    'Smooth seam': 'Unión lisa',
    'Softened seam': 'Unión suavizada',
    'Subtraction done': 'Resta hecha',
    'The boolean failed': 'La booleana falló',
    'The cut failed': 'El corte falló',
    'The plane does not cross the piece': 'El plano no atraviesa la pieza',
    'The two pieces do not cross': 'Las dos piezas no se cruzan',
    'Union done': 'Unión hecha',
    'Union of «{a}» and «{b}»': 'Unión de «{a}» y «{b}»',
    'the result is not closed': 'el resultado no está cerrado',
    '{n} small crossings could not be cut': '{n} pequeños cruces no se pudieron cortar',
    '«{a}» minus «{b}»': '«{a}» menos «{b}»',
    '«{b}» does not go right through «{a}»': '«{b}» no atraviesa del todo «{a}»',
    'Booleans: refine the cages when light (auto)': 'Booleanas: refinar las jaulas ligeras (auto)',
    'First click the piece to keep, then the second piece.': 'Haz clic primero en la pieza que se conserva y luego en la segunda.',
    'Cut the active piece with the sketch plane (the plane of the selected face if a face is selected). Options on the arrow.': 'Cortar la pieza activa con el plano de boceto (el plano de la cara seleccionada si hay una cara seleccionada). Opciones en la flecha.',
    'Union of the two pieces': 'Unión de las dos piezas',
    'Subtraction: the first piece minus the second': 'Resta: la primera pieza menos la segunda',
    'Intersection: only what the two pieces share': 'Intersección: solo lo que comparten las dos piezas',
    'Cut the first piece with the second one (a piece or an open surface): two pieces': 'Cortar la primera pieza con la segunda (una pieza o una superficie abierta): dos piezas',
    'Booleans: click the first piece, then the second one': 'Booleanas: haz clic en la primera pieza y luego en la segunda',
    'Click the icon, then the pieces: the active piece (or the first one clicked) is kept, the next one clicked is the second. Esc cancels.': 'Haz clic en el icono y luego en las piezas: se conserva la pieza activa (o la primera en la que hagas clic); la siguiente es la segunda. Esc cancela.',
    '{op}: click the first piece (the one kept) — Esc cancels': '{op}: haz clic en la primera pieza (la que se conserva) — Esc cancela',
    '{op}: «{a}» is the first piece — click the second piece (Esc cancels)': '{op}: «{a}» es la primera pieza — haz clic en la segunda (Esc cancela)',
    'Union': 'Unión',
    'Subtraction': 'Resta',
    'Intersection': 'Intersección',
    'Cut with a piece': 'Cortar con una pieza',
    'Choose a sketch curve first': 'Elige primero una curva de boceto',
    'No SubD piece to cut': 'No hay pieza SubD que cortar',
    'The curve does not cut the piece right through': 'La curva no corta la pieza de lado a lado',
    'The curve does not cross the piece': 'La curva no atraviesa la pieza',
    'Cut along the curve: {n} pieces': 'Corte a lo largo de la curva: {n} piezas',
    'New edges along {n} curves': 'Nuevas aristas a lo largo de {n} curvas',
    'Cut along the chosen curve (pieces)': 'Cortar a lo largo de la curva elegida (piezas)',
    'Knife along the chosen curve (new edges)': 'Cuchillo a lo largo de la curva elegida (nuevas aristas)',
    'Knife: new edges on the active piece along the chosen sketch curve (drawn on the piece or seen through it); the piece stays one piece': 'Cuchillo: nuevas aristas en la pieza activa a lo largo de la curva de boceto elegida (dibujada sobre la pieza o vista a través); la pieza sigue siendo una',
    'Knife: crease the new edges': 'Cuchillo: aristas vivas en las nuevas aristas',
    'Cut the active piece: along the chosen sketch curve, else with the plane of the selected face, else with the sketch plane. Options on the arrow.': 'Cortar la pieza activa: a lo largo de la curva de boceto elegida, si no con el plano de la cara seleccionada, si no con el plano de boceto. Opciones en la flecha.',
    'Knife': 'Cuchillo',
    'Cut along a curve': 'Cortar a lo largo de una curva',
    '{op}: click the sketch curve — Esc cancels': '{op}: haz clic en la curva de boceto — Esc cancela',
    '{op}: click the piece to cut — Esc cancels': '{op}: haz clic en la pieza que se corta — Esc cancela',
    'Knife: new edges on the piece where the sketch curve crosses it (one point on each cage edge crossed); the piece stays one piece. Click the icon, then the curve and the piece if they are not chosen yet.': 'Cuchillo: nuevas aristas en la pieza donde la curva de boceto la atraviesa (un punto en cada arista de jaula atravesada); la pieza sigue siendo una. Haz clic en el icono y luego en la curva y la pieza si aún no están elegidas.',
    '{op}: «{a}» is the piece to cut — click the piece or the sketch curve that cuts it (Esc cancels)': '{op}: «{a}» es la pieza que se corta — haz clic en la pieza o la curva de boceto que la corta (Esc cancela)',
    'Cut a piece in two: click it, then the piece, open surface or sketch curve that cuts it': 'Cortar una pieza en dos: haz clic en ella y luego en la pieza, superficie abierta o curva de boceto que la corta',
    'New edges along {n} curves (the piece stays whole — to cut it in two, use Cut a piece in two)': 'Nuevas aristas a lo largo de {n} curvas (la pieza sigue entera — para cortarla en dos, usa Cortar una pieza en dos)',
    'Knife: new edges on the piece where the sketch curve crosses it (one point on each cage edge crossed); the piece stays whole (it is not cut in two). Click the icon, then the curve, then the piece.': 'Cuchillo: nuevas aristas en la pieza donde la curva de boceto la atraviesa (un punto en cada arista de jaula atravesada); la pieza sigue entera (no se corta en dos). Haz clic en el icono, luego en la curva y luego en la pieza.',
    'Cut a piece in two': 'Cortar una pieza en dos',
    '{n} curves moved with it': '{n} curvas movidas con ella',
    '{n} pieces and {c} curves selected': '{n} piezas y {c} curvas seleccionadas',
    'cage made {n}x denser so the edges follow the curve': 'jaula densificada {n} veces para que las aristas sigan la curva',
    '{op}: click the profile (a closed curve) — Esc cancels': '{op}: haz clic en el perfil (una curva cerrada) — Esc cancela',
    '{op}: click the path — Esc cancels': '{op}: haz clic en la trayectoria — Esc cancela',
    '{op}: click the curve — Esc cancels': '{op}: haz clic en la curva — Esc cancela',
    '{op}: click the curves, in order ({n} of at least {lo}) — Esc cancels': '{op}: haz clic en las curvas, en orden ({n} de al menos {lo}) — Esc cancela',
    '{op}: {n} curves — click more, or Enter / right-click to build (a click on a chosen curve takes it back; Esc cancels)': '{op}: {n} curvas — haz clic en más, o Intro / clic derecho para construir (un clic en una curva elegida la quita; Esc cancela)',
    'The profile must be a closed curve': 'El perfil debe ser una curva cerrada',
    'Not enough curves': 'No hay suficientes curvas',
    'Option: dragging a copy': 'Opción: arrastrando una copia',
    'All {n} faces selected: Option + drag a move handle copies the piece': 'Las {n} caras están seleccionadas: Opción + arrastrar un manejador de movimiento copia la pieza',
}
