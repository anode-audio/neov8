# Panel artwork

Renders the front panel as pictures. `layout.json` holds every position in millimetres and is the only source for
them. So far it covers one section, as a proof of the look.

    sh tools/panel/proof.sh <output folder> [pixels per mm] [samples]

* `artwork.py`: the print on the panel, the digits on the keys and everything that lights up, as SVG.
* `render.py`: builds the scene in Blender (5.3) from the same layout and renders it, seen straight on.
* `glow.py`: adds the light of displays and LEDs on top.

Needs Blender, `uv` and `rsvg-convert`. The fonts in `fonts/` are Jost, Arimo and Michroma, each under the SIL Open
Font License next to it. All positions and colours were measured on photos of real units; no photo is part of the
result.
