"""Writes factory-workflow.excalidraw. Render: excalidraw render factory-workflow.excalidraw --out factory-workflow.png --scale 2"""

import json
import textwrap
from pathlib import Path

INK, MUTED, RED = "#1e1e1e", "#868e96", "#e03131"
FILL = {
    "human": "#e9ecef",
    "planner": "#a5d8ff",
    "worker": "#b2f2bb",
    "reviewer": "#d0bfff",
    "github": "#ffec99",
    "gate": "#ffc9c9",
    "note": "#f8f9fa",
    "production": "#ffd8a8",
}
W, GAP, LEFT = 280, 100, 170
COL = {name: LEFT + i * (W + GAP) for i, name in enumerate(["human", "planner", "worker", "reviewer", "github"])}
RIGHT = COL["github"] + W
TITLE_SIZE, BODY_SIZE, LABEL_SIZE = 20, 15, 14

elements = []


def cx(col):
    return COL[col] + W / 2


def text(id_, x, y, w, content, size, color=INK, family=2, align="left"):
    lines = content.split("\n")
    elements.append({
        "id": id_, "type": "text", "x": x, "y": y, "width": w, "height": len(lines) * size * 1.25,
        "text": content, "fontSize": size, "fontFamily": family, "textAlign": align,
        "verticalAlign": "top", "strokeColor": color,
    })


def wrap(content, size, width):
    chars = int((width - 24) / (size * 0.55))
    return "\n".join(line for part in content.split("\n") for line in textwrap.wrap(part, chars))


def box(id_, col, y, title, body, kind=None, w=W, x=None):
    x = COL[col] if x is None else x
    body = wrap(body, BODY_SIZE, w)
    h = 16 + TITLE_SIZE * 1.25 + 6 + len(body.split("\n")) * BODY_SIZE * 1.25 + 16
    elements.append({
        "id": id_, "type": "rectangle", "x": x, "y": y, "width": w, "height": h,
        "backgroundColor": FILL[kind or col], "fillStyle": "solid", "roundness": {"type": 3},
        "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + 16, w, title, TITLE_SIZE, family=5, align="center")
    text(f"{id_}-b", x + 12, y + 16 + TITLE_SIZE * 1.25 + 6, w - 24, body, BODY_SIZE, color="#343a40", align="center")
    return {"x": x, "y": y, "w": w, "h": h, "cx": x + w / 2, "cy": y + h / 2, "bottom": y + h, "right": x + w}


def diamond(id_, col, y, title, body, h=150):
    x = COL[col]
    elements.append({
        "id": id_, "type": "diamond", "x": x, "y": y, "width": W, "height": h,
        "backgroundColor": FILL["gate"], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + h / 2 - 26, W, title, 19, family=5, align="center")
    text(f"{id_}-b", x, y + h / 2 + 2, W, body, 13, color="#343a40", align="center")
    return {"x": x, "y": y, "w": W, "h": h, "cx": x + W / 2, "cy": y + h / 2, "bottom": y + h, "right": x + W}


def arrow(id_, points, color=INK, dashed=False, label=None, label_at=None, label_align="left", label_w=200):
    x0, y0 = points[0]
    rel = [[px - x0, py - y0] for px, py in points]
    xs, ys = [p[0] for p in rel], [p[1] for p in rel]
    elements.append({
        "id": id_, "type": "arrow", "x": x0, "y": y0, "width": max(xs) - min(xs), "height": max(ys) - min(ys),
        "points": rel, "endArrowhead": "arrow", "strokeColor": color, "strokeWidth": 2,
        "strokeStyle": "dashed" if dashed else "solid", "roughness": 1,
    })
    if label:
        lx, ly = label_at
        text(f"{id_}-l", lx, ly, label_w, label, LABEL_SIZE, color=color, align=label_align)


def production_tag(id_, b):
    x, y = b["right"] - 140, b["y"] - 13
    elements.append({
        "id": id_, "type": "rectangle", "x": x, "y": y, "width": 128, "height": 26,
        "backgroundColor": FILL["production"], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 1,
        "roundness": {"type": 3}, "roughness": 0,
    })
    text(f"{id_}-t", x, y + 4, 128, "production only", 14, family=5, align="center")


def band(id_, y, h, label):
    elements.insert(0, {
        "id": id_, "type": "rectangle", "x": 30, "y": y, "width": RIGHT + 20 - 30, "height": h,
        "backgroundColor": "transparent", "strokeColor": MUTED, "strokeStyle": "dotted",
        "strokeWidth": 2, "roughness": 0, "roundness": {"type": 3},
    })
    text(f"{id_}-l", 44, y + 16, 110, label, 22, color=MUTED, family=5)
    return y + h


text("title", 30, 24, 1800, "AI software factory: how one feature goes from idea to main", 34, family=5)
text("subtitle", 30, 76, 1800,
     "Read top to bottom. Each column is one agent; you only ever talk to the planner. Every ticket runs steps 3 to 7 in parallel with the others.",
     17, color="#495057")

legend_x = 1240
production_tag("legend-tag", {"right": legend_x + 140, "y": 37})
text("legend-tag-l", legend_x + 140, 30, 600, "skipped on prototype repos", 15, color="#495057")
text("legend-lines", legend_x, 60, 740, "Lines starting Production: and Prototype: show how a step changes with the repo type", 15, color="#495057")

setup = box("setup", "human", 120, "0 · Set up once",
            "./setup-machine.sh per computer: tools, skills, Gemini auto mode and its merge guard. ./init-project.sh per repo: rules, ./check, labels, and the question: prototype or production?",
            kind="note", w=RIGHT - LEFT)

lanes = {
    "human": "Human (you)",
    "planner": "Planner · Claude Opus, high",
    "worker": "Worker ×N · Claude Opus, medium",
    "reviewer": "Gemini · tests and review, medium",
    "github": "GitHub (the shared state)",
}
for col, label in lanes.items():
    elements.append({
        "id": f"lane-{col}", "type": "rectangle", "x": COL[col], "y": 252, "width": W, "height": 36,
        "backgroundColor": FILL[col], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 1,
        "roundness": {"type": 3}, "roughness": 0,
    })
    text(f"lane-{col}-t", COL[col], 260, W, label, 17, family=5, align="center")

PAD, BAND_GAP = 34, 22

# 1 PLAN
plan_top = 310
idea = box("idea", "human", plan_top + PAD, "Describe the feature",
           "Answer the planner's questions, then approve the ticket list.")
grill = box("grill", "planner", plan_top + PAD, "1 · Grill and write the spec",
            "/grilling: asks until nothing is assumed. The spec becomes the parent issue.")
tickets = box("tickets", "planner", grill["bottom"] + 44, "2 · Cut tickets",
              "/to-tickets: thin slices that each work end to end, with blocked-by links.")
issues = box("issues", "github", tickets["y"], "Issues",
             "Parent issue = spec. One issue per ticket, labelled ready.")
arrow("a-idea", [(idea["right"] + 4, idea["cy"] - 14), (grill["x"] - 4, grill["cy"] - 14)],
      label="idea,\nanswers", label_at=(idea["right"] + 14, idea["cy"] - 56), label_w=GAP - 20)
arrow("a-ask", [(grill["x"] - 4, grill["cy"] + 16), (idea["right"] + 4, idea["cy"] + 16)],
      label="questions,\ntickets", label_at=(idea["right"] + 14, idea["cy"] + 22), label_w=GAP - 20)
arrow("a-cut", [(grill["cx"], grill["bottom"] + 4), (tickets["cx"], tickets["y"] - 4)])
arrow("a-open", [(tickets["right"] + 4, tickets["cy"]), (issues["x"] - 4, issues["cy"])],
      label="opens the issues", label_at=(tickets["right"] + 20, tickets["cy"] - 24))
plan_end = band("band-plan", plan_top, tickets["bottom"] + PAD - plan_top, "1\nPLAN")

# 2 BUILD
build_top = plan_end + BAND_GAP
dispatch = box("dispatch", "planner", build_top + PAD, "3 · Dispatch",
               "Each ready ticket gets its own Orca workspace and branch. Up to 6 test writers and workers at once.")
tests = box("tests", "reviewer", build_top + PAD, "4 · Write the tests",
            "/factory-test: every criterion, edge cases and error paths included, each test failing for the right reason.")
production_tag("tests-tag", tests)
build = box("build", "worker", max(dispatch["bottom"], tests["bottom"]) + 60, "5 · Build",
            "Production: makes the test writer's tests pass, touching no test file.\nPrototype: writes one happy-path test per criterion itself.")
check = diamond("check", "worker", build["bottom"] + 40, "./check passes?", "lint, types, format,\nall tests, build, secrets", h=170)
pr = box("pr", "worker", check["bottom"] + 40, "6 · See it work, open PR",
         "Browser walk only if the diff changes what renders. PR into feature/<slug>.")
pull = box("pull", "github", pr["y"], "Pull request",
           "Into feature/<slug>, labelled in-review.")
arrow("a-dispatch", [(tickets["cx"], tickets["bottom"] + 4), (dispatch["cx"], dispatch["y"] - 4)])
arrow("a-tests", [(dispatch["right"] + 4, dispatch["cy"] - 18), (tests["x"] - 4, dispatch["cy"] - 18)],
      label="production: tests first", label_at=(dispatch["right"] + 20, dispatch["cy"] - 42), label_w=220)
arrow("a-proto", [(dispatch["right"] + 4, dispatch["cy"] + 22), (build["cx"], dispatch["cy"] + 22), (build["cx"], build["y"] - 4)],
      label="prototype: straight\nto the worker", label_at=(dispatch["right"] + 14, dispatch["cy"] + 30), label_w=build["cx"] - dispatch["right"] - 24)
arrow("a-handover", [(tests["cx"], tests["bottom"] + 4), (tests["cx"], build["y"] + 30), (build["right"] + 4, build["y"] + 30)],
      label="tests pushed: the worker\nstarts in the same workspace", label_at=(tests["cx"] + 8, tests["bottom"] + 8), label_w=240)
arrow("a-check", [(build["cx"], build["bottom"] + 4), (check["cx"], check["y"] - 4)])
arrow("a-red", [(check["right"] + 4, check["cy"]), (check["right"] + 40, check["cy"]),
                (check["right"] + 40, build["bottom"] - 24), (build["right"] + 4, build["bottom"] - 24)],
      color=RED, label="fails: fix\nthe cause,\nrun again", label_at=(check["right"] + 48, (check["cy"] + build["bottom"]) / 2 - 24))
arrow("a-green", [(check["cx"], check["bottom"] + 4), (pr["cx"], pr["y"] - 4)],
      label="passes", label_at=(check["cx"] + 8, check["bottom"] + 8))
arrow("a-pr", [(pr["right"] + 4, pr["cy"]), (pull["x"] - 4, pull["cy"])],
      label="pushes, opens PR", label_at=(pr["right"] + 20, pr["cy"] - 24))
build_end = band("band-build", build_top, pr["bottom"] + PAD - build_top, "2\nBUILD")

# 3 REVIEW
review_top = build_end + BAND_GAP
fresh = diamond("fresh", "reviewer", review_top + PAD, "Up to date, passing?", "branch includes the latest base\n./check passes", h=140)
review = box("review", "reviewer", fresh["bottom"] + 44, "7 · Review",
             "Production: comments, standards, spec, UI walk, slop lint, own tests.\nPrototype: only bugs, security and unmet criteria.")
merged = box("merged", "github", review["y"], "Merged",
             "Reviewer merges into feature/<slug> and closes the issue.")
relay = box("relay", "planner", review["y"], "Relay",
            "Sends the findings to the same worker. Closes finished workspaces.")
escalate = box("escalate", "human", review["y"], "Escalation",
               "Only if a ticket fails review 3 times: you decide.")
arrow("a-reviewer", [(pull["cx"], pull["bottom"] + 4), (pull["cx"], fresh["cy"]), (fresh["right"] + 4, fresh["cy"])],
      label="planner starts\na reviewer", label_at=(pull["cx"] + 8, review_top + 14), label_w=140)
arrow("a-stale", [(fresh["x"] - 4, fresh["cy"]), (pr["cx"] + 40, fresh["cy"]), (pr["cx"] + 40, pr["bottom"] + 4)],
      color=RED, dashed=True, label="stale: worker rebases,\nthen a light re-review", label_at=(pr["cx"] + 48, fresh["cy"] + 8), label_w=220)
arrow("a-review", [(fresh["cx"], fresh["bottom"] + 4), (review["cx"], review["y"] - 4)],
      label="yes", label_at=(fresh["cx"] + 8, fresh["bottom"] + 10), label_w=40)
arrow("a-merge", [(review["right"] + 4, merged["cy"]), (merged["x"] - 4, merged["cy"])],
      label="approved", label_at=(review["right"] + 14, merged["cy"] - 24), label_w=GAP - 20)
arrow("a-changes", [(review["x"] - 4, relay["cy"]), (relay["right"] + 4, relay["cy"])],
      color=RED, label="changes requested", label_at=(build["x"] + 60, relay["cy"] - 24))
arrow("a-again", [(relay["cx"], relay["y"] - 4), (dispatch["cx"], dispatch["bottom"] + 4)],
      color=RED, label="back to the\nsame worker", label_at=(relay["cx"] + 8, dispatch["bottom"] + 40))
arrow("a-escalate", [(relay["x"] - 4, relay["cy"]), (escalate["right"] + 4, relay["cy"])],
      color=RED, dashed=True, label="3rd round", label_at=(escalate["right"] + 14, relay["cy"] - 24), label_w=GAP - 20)
all_y = max(merged["bottom"], review["bottom"]) + 36
review_end = band("band-review", review_top, all_y + 20 - review_top, "3\nREVIEW")

# 4 SHIP
ship_top = review_end + BAND_GAP
feature_pr = box("feature-pr", "planner", ship_top + PAD, "8 · Feature PR",
                 "When every ticket is merged: one PR from feature/<slug> into main.")
human_merge = box("human-merge", "human", feature_pr["y"], "Check and merge",
                  "You test the feature and merge it. The only merge into main.")
main = box("main", "github", feature_pr["y"], "main", "Updated only by you.")
learn = box("learn", "planner", feature_pr["bottom"] + 44, "9 · Learn",
            "Mistakes reviewers flagged on 2+ tickets become lint-rule issues.")
arrow("a-all", [(merged["cx"], merged["bottom"] + 4), (merged["cx"], all_y),
                (feature_pr["right"] + 50, all_y), (feature_pr["right"] + 50, feature_pr["cy"]),
                (feature_pr["right"] + 4, feature_pr["cy"])],
      label="all tickets merged", label_at=(review["x"] + 20, all_y - 22))
arrow("a-ready", [(feature_pr["x"] - 4, feature_pr["cy"]), (human_merge["right"] + 4, feature_pr["cy"])],
      label="ready\nfor you", label_at=(human_merge["right"] + 14, feature_pr["cy"] + 8), label_w=GAP - 20)
production_tag("learn-tag", learn)
arrow("a-learn", [(feature_pr["cx"] - 50, feature_pr["bottom"] + 4), (learn["cx"] - 50, learn["y"] - 4)],
      color=MUTED, dashed=True)
merge_y = learn["bottom"] + 24
arrow("a-main", [(human_merge["cx"], human_merge["bottom"] + 4), (human_merge["cx"], merge_y),
                 (main["cx"], merge_y), (main["cx"], main["bottom"] + 4)],
      label="you merge feature/<slug> into main", label_at=(build["x"] + 10, merge_y - 22), label_w=300)
ship_end = band("band-ship", ship_top, merge_y + 20 - ship_top, "4\nSHIP")

doc = {"type": "excalidraw", "version": 2, "source": "theblueprint", "elements": elements,
       "appState": {"viewBackgroundColor": "#ffffff"}, "files": {}}
Path(__file__).with_suffix(".excalidraw").write_text(json.dumps(doc, indent=1))
