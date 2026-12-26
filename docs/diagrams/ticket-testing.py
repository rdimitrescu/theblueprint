"""Writes ticket-testing.excalidraw. Render: excalidraw render ticket-testing.excalidraw --out ticket-testing.png --scale 2"""

import json
import textwrap
from pathlib import Path

INK, MUTED, RED = "#1e1e1e", "#868e96", "#e03131"
FILL = {"planner": "#a5d8ff", "tester": "#d0bfff", "worker": "#b2f2bb", "reviewer": "#d0bfff",
        "gate": "#ffc9c9", "note": "#e9ecef"}
W, GAP, LEFT = 360, 110, 40
COL = {name: LEFT + i * (W + GAP) for i, name in enumerate(["planner", "tester", "worker", "reviewer"])}
RIGHT = COL["reviewer"] + W
TITLE_SIZE, BODY_SIZE, LABEL_SIZE = 25, 18, 17

elements = []


def text(id_, x, y, w, content, size, color=INK, family=2, align="left"):
    elements.append({
        "id": id_, "type": "text", "x": x, "y": y, "width": w, "height": len(content.split("\n")) * size * 1.25,
        "text": content, "fontSize": size, "fontFamily": family, "textAlign": align,
        "verticalAlign": "top", "strokeColor": color,
    })


def wrap(content, size, width):
    chars = int((width - 24) / (size * 0.55))
    return "\n".join(line for part in content.split("\n") for line in textwrap.wrap(part, chars))


def box(id_, col, y, title, body, kind=None):
    x = COL[col]
    body = wrap(body, BODY_SIZE, W)
    h = 16 + TITLE_SIZE * 1.25 + 8 + len(body.split("\n")) * BODY_SIZE * 1.25 + 16
    elements.append({
        "id": id_, "type": "rectangle", "x": x, "y": y, "width": W, "height": h,
        "backgroundColor": FILL[kind or col], "fillStyle": "solid", "roundness": {"type": 3},
        "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + 16, W, title, TITLE_SIZE, family=5, align="center")
    text(f"{id_}-b", x + 12, y + 16 + TITLE_SIZE * 1.25 + 8, W - 24, body, BODY_SIZE, color="#343a40", align="center")
    return {"x": x, "y": y, "w": W, "h": h, "cx": x + W / 2, "cy": y + h / 2, "bottom": y + h, "right": x + W}


def diamond(id_, col, y, title, body, h=190):
    x = COL[col]
    elements.append({
        "id": id_, "type": "diamond", "x": x, "y": y, "width": W, "height": h,
        "backgroundColor": FILL["gate"], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + h / 2 - 44, W, title, 24, family=5, align="center")
    text(f"{id_}-b", x, y + h / 2 - 8, W, body, 15, color="#343a40", align="center")
    return {"x": x, "y": y, "w": W, "h": h, "cx": x + W / 2, "cy": y + h / 2, "bottom": y + h, "right": x + W}


def arrow(id_, points, color=INK, dashed=False, label=None, label_at=None, label_w=220, align="left"):
    x0, y0 = points[0]
    rel = [[px - x0, py - y0] for px, py in points]
    xs, ys = [p[0] for p in rel], [p[1] for p in rel]
    elements.append({
        "id": id_, "type": "arrow", "x": x0, "y": y0, "width": max(xs) - min(xs), "height": max(ys) - min(ys),
        "points": rel, "endArrowhead": "arrow", "strokeColor": color, "strokeWidth": 2,
        "strokeStyle": "dashed" if dashed else "solid", "roughness": 0,
    })
    if label:
        text(f"{id_}-l", label_at[0], label_at[1], label_w, label, LABEL_SIZE, color=color, align=align)


text("title", LEFT, 24, 1700, "Testing one ticket: the planner sets the doors, the worker designs behind them", 40, family=5)
LANE_Y = 96
lanes = {"planner": "Planner · Opus, high", "tester": "Test writer · Gemini", "worker": "Worker · Opus, medium",
         "reviewer": "Reviewer · Gemini"}
for col, label in lanes.items():
    elements.append({
        "id": f"lane-{col}", "type": "rectangle", "x": COL[col], "y": LANE_Y, "width": W, "height": 44,
        "backgroundColor": FILL[col], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 1,
        "roundness": {"type": 3}, "roughness": 0,
    })
    text(f"lane-{col}-t", COL[col], LANE_Y + 9, W, label, 22, family=5, align="center")

doors = box("doors", "planner", 190, "1 · Name the doors",
            "Lists in each ticket the interfaces its tests go through: existing ones by name, new ones with their exact name and signature.")
tests = box("tests", "tester", doors["bottom"] + 50, "2 · Test through the doors",
            "Reads the area's existing tests. Skips what they prove, extends a file that fits, adds a file only when none does. Stubs only the new doors.")
build = box("build", "worker", tests["bottom"] + 50, "3 · Build behind the doors",
            "Designs every type, helper and file. May add unit tests for its own code in new files, and leaves all other tests alone.")
gate = diamond("gate", "worker", build["bottom"] + 80, "Gate passes?",
               "protected tests untouched,\n./check green: a script")
review = box("review", "reviewer", gate["y"] + 5, "4 · Review the tests",
             "Writes the cases left for it, against the worker's code. Deletes or merges repeated tests. Adds a test only for a bug it can name.")
note = box("protected", "tester", gate["y"] + 10, "Protected tests",
           "The test writer's, the reviewer's, and every test that existed before the PR. Only the worker's own new test files are its to change.", kind="note")

arrow("a-doors", [(doors["cx"], doors["bottom"] + 4), (doors["cx"], tests["cy"]), (tests["x"] - 4, tests["cy"])],
      label="ticket with\nits doors", label_at=(doors["cx"] + 10, doors["bottom"] + 14), label_w=GAP + 60)
arrow("a-tests", [(tests["cx"], tests["bottom"] + 4), (tests["cx"], build["y"] + 40), (build["x"] - 4, build["y"] + 40)],
      label="failing tests", label_at=(tests["cx"] + 10, tests["bottom"] + 14))
arrow("a-left", [(tests["right"] + 4, tests["y"] + 40), (review["cx"], tests["y"] + 40), (review["cx"], review["y"] - 4)],
      dashed=True, label="For the reviewer: cases that\nneed the worker's code", label_at=(build["x"] + 20, tests["y"] + 48), label_w=320)
arrow("a-pr", [(build["cx"], build["bottom"] + 4), (gate["cx"], gate["y"] - 4)],
      label="PR", label_at=(build["cx"] + 10, build["bottom"] + 22))
arrow("a-pass", [(gate["right"] + 4, gate["cy"]), (review["x"] - 4, gate["cy"])],
      label="yes", label_at=(gate["right"] + 14, gate["cy"] - 28), label_w=80)
fix_x = build["right"] + 40
arrow("a-fail", [(gate["cx"] + W / 4, gate["y"] + 190 / 4), (fix_x - 16, gate["y"] + 190 / 4), (fix_x - 16, build["bottom"] - 30), (build["right"] + 4, build["bottom"] - 30)],
      color=RED, label="no: fix", label_at=(fix_x - 8, build["bottom"] + 10), label_w=90)
arrow("a-protect", [(note["right"] + 4, gate["cy"]), (gate["x"] - 4, gate["cy"])], color=MUTED, dashed=True)

doc = {"type": "excalidraw", "version": 2, "source": "theblueprint", "elements": elements,
       "appState": {"viewBackgroundColor": "#ffffff"}, "files": {}}
Path(__file__).with_suffix(".excalidraw").write_text(json.dumps(doc, indent=1))
