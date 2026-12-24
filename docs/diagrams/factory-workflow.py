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
W, GAP, LEFT = 340, 110, 150
COL = {name: LEFT + i * (W + GAP) for i, name in enumerate(["human", "planner", "worker", "reviewer", "github"])}
RIGHT = COL["github"] + W
TITLE_SIZE, BODY_SIZE, LABEL_SIZE = 25, 18, 17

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


STACK = 9


def box(id_, col, y, title, body, kind=None, w=W, x=None, stacked=False):
    x = COL[col] if x is None else x
    body = wrap(body, BODY_SIZE, w)
    h = 16 + TITLE_SIZE * 1.25 + 6 + len(body.split("\n")) * BODY_SIZE * 1.25 + 16
    for depth in (2, 1) if stacked else ():
        elements.append({
            "id": f"{id_}-stack{depth}", "type": "rectangle", "x": x + depth * STACK, "y": y + depth * STACK,
            "width": w, "height": h, "backgroundColor": FILL[kind or col], "fillStyle": "solid",
            "roundness": {"type": 3}, "strokeColor": INK, "strokeWidth": 1.5,
        })
    elements.append({
        "id": id_, "type": "rectangle", "x": x, "y": y, "width": w, "height": h,
        "backgroundColor": FILL[kind or col], "fillStyle": "solid", "roundness": {"type": 3},
        "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + 16, w, title, TITLE_SIZE, family=5, align="center")
    text(f"{id_}-b", x + 12, y + 16 + TITLE_SIZE * 1.25 + 6, w - 24, body, BODY_SIZE, color="#343a40", align="center")
    extra = 2 * STACK if stacked else 0
    return {"x": x, "y": y, "w": w, "h": h, "cx": x + w / 2, "cy": y + h / 2,
            "bottom": y + h + extra, "right": x + w + extra}


def diamond(id_, col, y, title, body, h=150):
    x = COL[col]
    elements.append({
        "id": id_, "type": "diamond", "x": x, "y": y, "width": W, "height": h,
        "backgroundColor": FILL["gate"], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 2,
    })
    text(f"{id_}-t", x, y + h / 2 - 32, W, title, 24, family=5, align="center")
    text(f"{id_}-b", x, y + h / 2 + 2, W, body, 15, color="#343a40", align="center")
    return {"x": x, "y": y, "w": W, "h": h, "cx": x + W / 2, "cy": y + h / 2, "bottom": y + h, "right": x + W}


def arrow(id_, points, color=INK, dashed=False, label=None, label_at=None, label_align="left", label_w=200):
    x0, y0 = points[0]
    rel = [[px - x0, py - y0] for px, py in points]
    xs, ys = [p[0] for p in rel], [p[1] for p in rel]
    elements.append({
        "id": id_, "type": "arrow", "x": x0, "y": y0, "width": max(xs) - min(xs), "height": max(ys) - min(ys),
        "points": rel, "endArrowhead": "arrow", "strokeColor": color, "strokeWidth": 2,
        "strokeStyle": "dashed" if dashed else "solid", "roughness": 0,
    })
    if label:
        lx, ly = label_at
        text(f"{id_}-l", lx, ly, label_w, label, LABEL_SIZE, color=color, align=label_align)


def level(a, b, offset=0):
    return (max(a["y"], b["y"]) + min(a["bottom"], b["bottom"])) / 2 + offset


def production_tag(id_, b):
    x, y = b["right"] - 214, b["y"] - 15
    elements.append({
        "id": id_, "type": "rectangle", "x": x, "y": y, "width": 202, "height": 30,
        "backgroundColor": FILL["production"], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 1,
        "roundness": {"type": 3}, "roughness": 0,
    })
    text(f"{id_}-t", x, y + 5, 202, "production mode only", 17, family=5, align="center")


def band(id_, y, h, label):
    elements.insert(0, {
        "id": id_, "type": "rectangle", "x": 30, "y": y, "width": RIGHT + 20 - 30, "height": h,
        "backgroundColor": "transparent", "strokeColor": MUTED, "strokeStyle": "dotted",
        "strokeWidth": 2, "roughness": 0, "roundness": {"type": 3},
    })
    text(f"{id_}-l", 40, y + 16, 100, label, 24, color=MUTED, family=5)
    return y + h


text("title", 30, 24, 2100, "AI software factory: how one feature goes from idea to main", 46, family=5)
LANE_Y = 104

lanes = {
    "human": "Human (you)",
    "planner": "Planner · Opus, high",
    "worker": "Worker · Opus, medium",
    "reviewer": "Tester + reviewer · Gemini, medium",
    "github": "GitHub",
}
for col, label in lanes.items():
    elements.append({
        "id": f"lane-{col}", "type": "rectangle", "x": COL[col], "y": LANE_Y, "width": W, "height": 42,
        "backgroundColor": FILL[col], "fillStyle": "solid", "strokeColor": INK, "strokeWidth": 1,
        "roundness": {"type": 3}, "roughness": 0,
    })
    text(f"lane-{col}-t", COL[col], LANE_Y + 10, W, label, 19, family=5, align="center")

PAD, BAND_GAP = 34, 22

# 1 PLAN
plan_top = LANE_Y + 66
idea = box("idea", "human", plan_top + PAD, "Describe the feature",
           "Answer the planner's questions, then approve the ticket list.")
grill = box("grill", "planner", plan_top + PAD, "1 · Write the spec",
            "/grilling: asks until nothing is assumed. The spec becomes the parent issue.")
tickets = box("tickets", "planner", grill["bottom"] + 44, "2 · Cut tickets",
              "/to-tickets: thin slices that each work end to end, with blocked-by links.")
issues = box("issues", "github", tickets["y"], "Issues",
             "Parent issue = spec. One issue per ticket, labelled ready.")
arrow("a-idea", [(idea["right"] + 4, level(idea, grill, -16)), (grill["x"] - 4, level(idea, grill, -16))],
      label="idea,\nanswers", label_at=(idea["right"] + 8, level(idea, grill, -62)), label_w=GAP - 10)
arrow("a-ask", [(grill["x"] - 4, level(idea, grill, 16)), (idea["right"] + 4, level(idea, grill, 16))],
      label="questions,\ntickets", label_at=(idea["right"] + 8, level(idea, grill, 22)), label_w=GAP - 10)
arrow("a-cut", [(grill["cx"], grill["bottom"] + 4), (tickets["cx"], tickets["y"] - 4)])
arrow("a-open", [(tickets["right"] + 4, level(tickets, issues)), (issues["x"] - 4, level(tickets, issues))],
      label="opens the issues", label_at=(tickets["right"] + 20, level(tickets, issues) - 28))
plan_end = band("band-plan", plan_top, tickets["bottom"] + PAD - plan_top, "1\nPLAN")

# 2 BUILD
build_top = plan_end + BAND_GAP
dispatch = box("dispatch", "planner", build_top + PAD, "3 · Dispatch",
               "Each ready ticket gets its own Orca workspace and branch. Up to 6 test writers and workers at once.")
tests = box("tests", "reviewer", build_top + PAD, "4 · Write the tests",
            "/factory-test: every criterion, edge cases and error paths included, each test failing for the right reason.", stacked=True)
production_tag("tests-tag", tests)
build = box("build", "worker", max(dispatch["bottom"], tests["bottom"]) + 60, "5 · Build",
            "Production: makes the test writer's tests pass, touching no test file.\nPrototype: writes one happy-path test per criterion itself.", stacked=True)
check = diamond("check", "worker", build["bottom"] + 40, "./check passes?", "lint, types, format,\nall tests, build, secrets", h=170)
pr = box("pr", "worker", check["bottom"] + 40, "6 · See it work, open PR",
         "Browser walk only if the diff changes what renders. PR into the feature branch.", stacked=True)
pull = box("pull", "github", pr["y"], "Pull request",
           "Into the feature branch, labelled in-review.")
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
arrow("a-pr", [(pr["right"] + 4, level(pr, pull)), (pull["x"] - 4, level(pr, pull))],
      label="pushes, opens PR", label_at=(pr["right"] + 20, level(pr, pull) - 28))
build_end = band("band-build", build_top, pr["bottom"] + PAD - build_top, "2\nBUILD")

# 3 REVIEW
review_top = build_end + BAND_GAP
fresh = diamond("fresh", "reviewer", review_top + PAD, "Still passing?", "branch includes the latest base\n./check passes", h=140)
review = box("review", "reviewer", fresh["bottom"] + 44, "7 · Review",
             "Production: comments, standards, spec, UI walk, slop lint, own tests.\nPrototype: only bugs, security and unmet criteria.", stacked=True)
merged = box("merged", "github", review["y"], "Merged",
             "Reviewer merges into the feature branch and closes the issue.")
relay = box("relay", "planner", review["y"], "Relay",
            "Sends the findings to the same worker. Closes finished workspaces.")
escalate = box("escalate", "human", review["y"], "Escalation",
               "Only if a ticket fails review 3 times: you decide.")
arrow("a-reviewer", [(pull["cx"], pull["bottom"] + 4), (pull["cx"], fresh["cy"]), (fresh["right"] + 4, fresh["cy"])],
      label="planner starts\na reviewer", label_at=(pull["cx"] + 8, review_top + 14), label_w=140)
arrow("a-stale", [(fresh["x"] - 4, fresh["cy"]), (pr["cx"] + 40, fresh["cy"]), (pr["cx"] + 40, pr["bottom"] + 4)],
      color=RED, dashed=True, label="no: the worker updates\nits branch, then a quick\nre-review", label_at=(pr["cx"] + 50, fresh["cy"] - 72), label_w=200)
arrow("a-review", [(fresh["cx"], fresh["bottom"] + 4), (review["cx"], review["y"] - 4)],
      label="yes", label_at=(fresh["cx"] + 8, fresh["bottom"] + 10), label_w=40)
arrow("a-merge", [(review["right"] + 4, merged["cy"]), (merged["x"] - 4, merged["cy"])],
      label="approved", label_at=(review["right"] + 14, merged["cy"] - 30), label_w=GAP - 20)
arrow("a-changes", [(review["x"] - 4, relay["cy"]), (relay["right"] + 4, relay["cy"])],
      color=RED, label="changes requested", label_at=(build["x"] + 60, relay["cy"] - 30))
arrow("a-again", [(relay["cx"], relay["y"] - 4), (dispatch["cx"], dispatch["bottom"] + 4)],
      color=RED, label="back to the\nsame worker", label_at=(relay["cx"] + 8, dispatch["bottom"] + 40))
arrow("a-escalate", [(relay["x"] - 4, relay["cy"]), (escalate["right"] + 4, relay["cy"])],
      color=RED, dashed=True, label="3rd round", label_at=(escalate["right"] + 14, relay["cy"] - 30), label_w=GAP - 20)
all_y = max(merged["bottom"], review["bottom"]) + 36
review_end = band("band-review", review_top, all_y + 20 - review_top, "3\nREVIEW")

# 4 SHIP
ship_top = review_end + BAND_GAP
feature_pr = box("feature-pr", "planner", ship_top + PAD, "8 · Feature PR",
                 "When every ticket is merged: one PR from the feature branch into main.")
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
arrow("a-learn", [(feature_pr["cx"] - 80, feature_pr["bottom"] + 4), (learn["cx"] - 80, learn["y"] - 4)],
      color=MUTED, dashed=True)
merge_y = learn["bottom"] + 24
arrow("a-main", [(human_merge["cx"], human_merge["bottom"] + 4), (human_merge["cx"], merge_y),
                 (main["cx"], merge_y), (main["cx"], main["bottom"] + 4)],
      label="you merge the feature branch into main", label_at=(build["x"] + 10, merge_y - 22), label_w=300)
ship_end = band("band-ship", ship_top, merge_y + 20 - ship_top, "4\nSHIP")

doc = {"type": "excalidraw", "version": 2, "source": "theblueprint", "elements": elements,
       "appState": {"viewBackgroundColor": "#ffffff"}, "files": {}}
Path(__file__).with_suffix(".excalidraw").write_text(json.dumps(doc, indent=1))
