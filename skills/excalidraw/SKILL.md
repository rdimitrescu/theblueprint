---
name: excalidraw
description: Draw hand-drawn style diagrams of a codebase (architecture, data flow, request lifecycle, module maps) as .excalidraw files and render them to PNG locally with the Excalidraw CLI. Use when asked to visualise, diagram, or explain how a repo or system works.
---

# Excalidraw diagrams

Write a `.excalidraw` JSON file, render it to PNG, look at the PNG, fix, repeat.
Free and local: only `excalidraw render` is used. Never run `login` or `scenes` (Excalidraw+ only).

## Setup

```bash
npm install -g @excalidraw/cli   # Node 22+, needs Chrome/Chromium/Edge/Firefox installed
excalidraw render diagram.excalidraw --out diagram.png --scale 2
```

Flags: `--theme dark`, `--transparent`, `--padding <px>`, `--scale <1-16>`. Output is PNG only.

## Workflow

1. Read the code first. Diagram what is really there, using real names (files, modules, endpoints).
2. One idea per diagram, 5–12 boxes. Split big systems into several diagrams.
3. Write `docs/diagrams/<name>.excalidraw`, render it next to it as `<name>.png`.
4. Open the PNG and check it: overlaps, cut-off text, arrows pointing at nothing. Fix and re-render.
5. Commit both files. The `.excalidraw` opens and edits at excalidraw.com. If a generator script made it (see below), commit that too.

When a generator script sits next to a diagram, change the script and rerun it; never edit its `.excalidraw` by hand, because the next run overwrites it.

## File format

```json
{
  "type": "excalidraw", "version": 2,
  "elements": [
    {"id":"api","type":"rectangle","x":0,"y":0,"width":180,"height":70,
     "backgroundColor":"#a5d8ff","fillStyle":"solid","roundness":{"type":3},
     "boundElements":[{"id":"api-t","type":"text"},{"id":"api-db","type":"arrow"}]},
    {"id":"api-t","type":"text","x":0,"y":22.5,"width":180,"height":25,
     "text":"API","fontSize":20,"fontFamily":5,
     "containerId":"api","textAlign":"center","verticalAlign":"middle"},
    {"id":"db","type":"ellipse","x":320,"y":0,"width":180,"height":70,
     "backgroundColor":"#b2f2bb","fillStyle":"solid",
     "boundElements":[{"id":"db-t","type":"text"},{"id":"api-db","type":"arrow"}]},
    {"id":"db-t","type":"text","x":320,"y":22.5,"width":180,"height":25,
     "text":"Postgres","fontSize":20,"fontFamily":5,
     "containerId":"db","textAlign":"center","verticalAlign":"middle"},
    {"id":"api-db","type":"arrow","x":184,"y":35,"width":132,"height":0,
     "points":[[0,0],[132,0]],"endArrowhead":"arrow",
     "startBinding":{"elementId":"api","focus":0,"gap":4},
     "endBinding":{"elementId":"db","focus":0,"gap":4}}
  ],
  "appState": {"viewBackgroundColor":"#ffffff"},
  "files": {}
}
```

Omitted fields get defaults. The renderer does **not** lay anything out for you:

- **Label in a shape:** a `text` with `containerId`, listed in the shape's `boundElements`. Set its `x`/`width` to the shape's, and `y = shapeY + (shapeHeight - textHeight) / 2`.
- **Text height:** `lines × fontSize × 1.25`. Use `\n` for line breaks. Width ≈ `chars × fontSize × 0.6`.
- **Arrows:** `x`/`y` is the start point, `points` are offsets from it. Compute them from the shape edges (start at the edge + 4px gap). Bend with extra points: `[[0,0],[0,80],[200,80]]`.
- **`width`/`height` are required on every element.** For arrows and lines, use the bounding box of `points`, or the render fails.
- **Complex, or meant to last?** When the diagram is too complex to place by hand, or will be updated rather than drawn once to explain something, write a script that generates the JSON (`<name>.py` next to the `.excalidraw`). Compute positions from each other, so a box that grows pushes the rest down and arrows follow its edges. Keep the script in the repo; it is the diagram's source.
- **Always set `fontFamily`**, or text falls back to a serif: `5` hand-drawn, `2` clean sans, `3` monospace (code, paths).
- **Unique `id`s.** Readable ones (`api`, `api-t`, `api-db`) make edits easier.

## Elements

| type | use for | notes |
|---|---|---|
| `rectangle` | services, modules, files | `roundness: {"type":3}` for rounded corners |
| `ellipse` | databases, external systems, start/end | |
| `diamond` | decisions | needs ~1.5× the width of its text |
| `arrow` | calls, data flow | `endArrowhead`: `arrow`, `triangle`, `dot`, `bar`, `null` |
| `line` | separators | same `points` as arrows |
| `text` | titles, notes, arrow labels | free text has no `containerId` |

Style keys on any element: `strokeColor`, `backgroundColor`, `fillStyle` (`solid`, `hachure`, `cross-hatch`), `strokeWidth` (1, 2, 4), `strokeStyle` (`solid`, `dashed`, `dotted`), `roughness` (0 clean, 1 sketchy), `opacity` (0–100).

## Style for explaining

The picture carries the explanation; the reader should need no sentence beside it.

- **Every fact is a shape.** Leave out subtitles, captions, note boxes and legend paragraphs. When a sentence seems needed, draw it instead: columns for who does what, numbered steps and bands for order, stacked cards (two offset copies behind a box) for "many run in parallel", a tag on a box for "only in this mode", and separate labelled arrows for alternative paths.
- **Only the flow.** One-time setup, safety rules and other background go in the README, not the diagram.
- **Variants look the same everywhere.** One tag, with one wording and colour, marks every step that exists in only one mode. A step that behaves differently per mode holds one line per mode inside its box, unless its incoming arrows already show the difference. An arrow that only one mode takes is drawn in exactly the tag's colour, at `strokeWidth` 4 so a pale colour still shows; its label stays dark so it reads.
- **Parallel things share one format.** Column headers all follow one pattern (for example `Role · model, effort`) with no asides like `(you)`, and each concept keeps one term. Use plain words over placeholders: `the feature branch`, not `feature/<slug>`.
- **Colour means something:** one fill per role or kind, named by a header on the diagram itself. Palette (fills): blue `#a5d8ff`, green `#b2f2bb`, yellow `#ffec99`, red `#ffc9c9`, violet `#d0bfff`, grey `#e9ecef`, orange `#ffd8a8` for tags. Stroke `#1e1e1e`, muted `#868e96`, accent `#e03131`.
- **Straight, level arrows.** Draw arrows with `roughness: 0`; boxes can stay hand-drawn. An arrow between two side-by-side boxes uses one y inside both boxes' vertical overlap, so it stays level when the boxes differ in height. Solid arrows for the main flow, dashed for optional or async, red for loops back.
- **Labels clear of lines.** An arrow label sits above a horizontal line or beside a vertical one, never on it. Where there is no room, move the arrow.
- **Made to be seen as an image** (a README, a post): fill the canvas. Big text (title 44, box titles 24, box text 18, arrow labels 17), tight gaps with just room for arrow labels, and a roughly square or 4:5 canvas. After enlarging, check every title fits its box, and shorten the words rather than let one overflow.
- Flow goes top→bottom or left→right, on a grid. Group related boxes inside a dotted, `roughness: 0`, grey rectangle with a small label in its top-left, listed first so it draws behind.
