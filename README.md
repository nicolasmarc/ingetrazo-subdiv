# SubD — subdivision modelling for IngeTrazo

![SubD: cage, smooth piece, solid](screenshots/subdiv.png)

▶ **Video tutorial:** [SubD tool for IngeTrazo](https://youtube.com/shorts/uhIoH_zuSDM?si=kr7fDxFeQO5eZX5q)

Model smooth, organic shapes (lamps, chairs, tables, furniture) from a coarse
control **cage**: push, pinch, crease and divide a few faces and the
Catmull-Clark surface follows. When you are happy, **Finish** turns it into an
ordinary group (a Solid Group if the cage is closed), so Push/Pull, Solid
Tools and the exports keep working.

An IngeTrazo extension: a `SubD` tab in the side tray and two floating
palettes (SubD tools, sketch). Cage tools (pull, move, turn and scale handles,
crease, divide, bevel, slice, bridge, close the volume, shell…), symmetry,
sketch curves that make pieces and keep driving them, cut and booleans,
reference images, OBJ/PLY/OFF import, zebra stripes, and a detail level for
the finished piece that keeps it light. Every step is one undo step; the cage
is saved inside the `.igz` (`group.ext["subdiv"]`) with no format change.

The panel speaks English, French and Spanish: it follows IngeTrazo's language
(other languages stay in English).

Full guide: [`docs/subdivision.md`](docs/subdivision.md).

## What's new in 1.5 / Nouveautés de la 1.5 / Novedades de la 1.5

- **Sketch to SubD.** Curves on the Top / Side / Front planes or on the pieces (polyline, rectangle, circle, arc, ellipse, polygon, control-point curve) make pieces by extrude, fill, loft, sweep, revolve or block from silhouettes, and the pieces keep following their curves. Kept mirror, 3D turn and scale handles, typed values.
  / **De l'esquisse à la SubD.** Des courbes sur les plans Dessus / Côté / Face ou sur les pièces créent des pièces par extrusion, remplissage, loft, balayage, révolution ou bloc, et les pièces suivent ensuite leurs courbes. Miroir gardé, rotation et échelle 3D, valeurs tapées.
  / **Del boceto a SubD.** Curvas en los planos Superior / Lateral / Frontal o sobre las piezas crean piezas por extrusión, relleno, loft, barrido, revolución o bloque, y las piezas siguen después sus curvas. Espejo mantenido, giro y escala 3D, valores tecleados.
- **Cut and booleans.** Cut by a plane or along a curve, union, subtraction, intersection, cut in two, knife; the pieces and curves are clicked in the view with highlights, and the result stays a smooth, editable cage.
  / **Coupe et booléennes.** Coupe par un plan ou le long d'une courbe, union, soustraction, intersection, coupe en deux, couteau ; pièces et courbes se cliquent dans la vue avec surbrillance, le résultat reste une cage lisse et modifiable.
  / **Corte y booleanas.** Corte por un plano o a lo largo de una curva, unión, resta, intersección, cortar en dos, cuchillo; piezas y curvas se eligen con clic en la vista, resaltadas, y el resultado sigue siendo una jaula lisa y editable.
- **Big models.** Tiles, work zone and hide the others keep bodies of 10 000+ quads fluid; box, lasso and brush selection; reference images; OBJ / PLY / OFF import; zebra stripes.
  / **Gros modèles.** Tuiles, zone de travail et masquer le reste gardent fluides les corps de plus de 10 000 quads ; sélection rectangle, lasso, pinceau ; images de référence ; import OBJ / PLY / OFF ; zébrures.
  / **Modelos grandes.** Mosaicos, zona de trabajo y ocultar el resto mantienen fluidos cuerpos de más de 10 000 cuadriláteros; selección por rectángulo, lazo y pincel; imágenes de referencia; importación OBJ / PLY / OFF; cebra.

1.4: light surface while editing, preview for Loft / Sweep / Revolve, right-click menu. / surface légère, aperçu, menu clic droit. / superficie ligera, vista previa, menú contextual.

See [`CHANGELOG.md`](CHANGELOG.md).

## Install

Needs IngeTrazo 0.6.3 or newer (0.6.6 recommended). / IngeTrazo 0.6.3 minimum (0.6.6 conseillé). / Requiere IngeTrazo 0.6.3 o posterior (se recomienda 0.6.6).

- **From the catalog** (once listed): ingetrazo.com/extensiones.
- **By hand:** copy the `subdiv` folder into your plugins folder
  (*Extensions ▸ Open plugins folder*) and restart IngeTrazo. With the zip
  (`dist/subdiv-<version>.zip`), extract it so that the file
  `plugins\subdiv\__init__.py` exists — not `plugins\subdiv-1.0\subdiv\…`,
  which IngeTrazo does not load.

## Develop

The geometry and the tool logic (`subdivide`, `edit`, `follow`, `group`,
`ops`) are pure Python and are tested without Qt or IngeTrazo:

    pip install pytest
    pytest

(`tests/test_icons_subd.py` needs PySide6.) The interface is `subdiv/panel.py`;
the icons are drawn in `subdiv/icons.py`, so the extension needs nothing from
`views/icons.py`.

`python tools/build_zip.py` builds `dist/subdiv-<version>.zip` and prints its
SHA-256, which the catalog entry (`catalog/subdiv.toml`) needs. The archive is
deterministic: the same sources always give the same hash.

## Licence

GPL-3.0-or-later, like IngeTrazo. Written from scratch as a personal project
(no code from other software).
