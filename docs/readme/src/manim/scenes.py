"""The README's three explainers, 1280x560, each a seamless loop on the dark kit.

    FACTS=path/to/facts.json FPS=30 manim render scenes.py SplitByLesion AccuracyTrap SoftVoting

Every number comes from facts.json (facts.py). Type is large because a phone shows these about 350 px wide. Each loop
ends on the frame it starts on. Motion is Emil Kowalski's two curves: one to arrive, one to travel. No bounce.
"""

from __future__ import annotations

import json
import os
from bisect import bisect_left

import numpy as np
from manim import (LEFT, ORIGIN, RIGHT, UP, AnimationGroup, Circle, FadeIn, FadeOut, LaggedStart, Line, Rectangle,
                   RoundedRectangle, Scene, Text, ValueTracker, VGroup, VMobject, config)

F = json.loads(open(os.environ["FACTS"]).read())
BG, SURFACE, LINE, GRAY, MUTED, TEXT = "#0A0A0B", "#111113", "#26262B", "#5A5A63", "#8B8B93", "#EDEDED"
TEAL, ROSE, LEAK = "#2DD4BF", "#F43F5E", "#F4622A"      # the leak is an orange red, because rose means melanoma
W, H = 1280, 560
config.pixel_width, config.pixel_height, config.frame_rate = W, H, int(os.environ.get("FPS", 30))
config.frame_height, config.frame_width = H / 100, W / 100                     # so one unit is 100 px
config.background_color = BG
FONT = os.environ.get("FONT", ".AppleSystemUIFont")


def bezier(x1, y1, x2, y2):
    """A CSS cubic-bezier as a Manim rate function."""
    t = np.linspace(0, 1, 2001)
    xs, ys = (3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t) + t ** 3 for a, b in ((x1, x2), (y1, y2)))
    return lambda p: float(np.interp(min(max(p, 0), 1), xs, ys))


OUT, MOVE = bezier(0.23, 1, 0.32, 1), bezier(0.77, 0, 0.175, 1)
AFTER = lambda p: OUT((p - 0.3) / 0.7)                # arrive once the line being replaced has gone


def at(x: float, y: float) -> np.ndarray:
    """Pixels from the top left, like the HTML films."""
    return np.array([(x - W / 2) / 100, (H / 2 - y) / 100, 0])


CAP = {}


def text(s: str, px: float, color=TEXT, bold=False) -> Text:
    """The system font at an exact pixel size, set large and scaled down so the letter spacing stays even."""
    kw = dict(font=FONT, weight="SEMIBOLD" if bold else "NORMAL", font_size=144, disable_ligatures=True)
    if bold not in CAP:
        CAP[bold] = Text("H", **kw).height
    return Text(s, color=color, **kw).scale(px * 0.705 / 100 / CAP[bold])      # SF's capitals are 0.705 em


def put(t: Text, x: float, y: float, side=LEFT) -> Text:
    """Place text by its left edge (or center, or right edge) and its baseline."""
    base = next(g for g, c in zip(t, t.text.replace(" ", "")) if c not in "gjpqy").get_bottom()[1]
    left = {-1: t.get_left()[0], 0: t.get_center()[0], 1: t.get_right()[0]}[int(side[0])]
    p = at(x, y)
    return t.shift([p[0] - left, p[1] - base, 0])


def box(x, y, w, h, r=14, fill=SURFACE, stroke=LINE, width=2) -> RoundedRectangle:
    return RoundedRectangle(corner_radius=r / 100, width=w / 100, height=h / 100, fill_color=fill, fill_opacity=1,
                            stroke_color=stroke, stroke_width=width).move_to(at(x + w / 2, y + h / 2))


class Loop(Scene):
    def setup(self) -> None:
        self.add(Rectangle(width=14, height=7, fill_color=BG, fill_opacity=1, stroke_width=0).set_z_index(-9))

    def swap(self, old, new, run_time=0.45, *also) -> None:
        """One caption for another, never both at once."""
        self.play(FadeOut(old, run_time=0.14, rate_func=OUT), FadeIn(new, shift=UP * 0.1, run_time=run_time + 0.15, rate_func=AFTER), *also)


class SplitByLesion(Loop):
    """One lesion, three photos. Split by image and copies leak; split by lesion and they stay together."""

    def construct(self):
        stats = VGroup()
        for x, n, s in ((56, F["images"], "images"), (330, F["lesions"], "lesions"), (604, F["repeated"], "photographed more than once")):
            stats.add(put(text(f"{n:,}", 54, bold=True), x, 86), put(text(s, 30, MUTED), x, 128))
        bins = VGroup()
        edges, names = {}, {}
        for k, x, w in (("Train", 470, 400), ("Test", 894, 330)):
            edges[k] = box(x, 176, w, 250)
            names[k] = put(text(k, 34, MUTED), x + w / 2, 408, ORIGIN)
            bins.add(edges[k], names[k])
        home = [(56 + 128 * i, 244) for i in range(3)]
        cards = VGroup(*[self.card(x, y, k) for k, (x, y) in enumerate(home)]).set_z_index(3)
        line = self.say("One lesion, three photos.", TEXT)
        self.add(stats, bins, cards, line)
        self.wait(1.1)

        def send(spots, color, wait=0.07, order=(2, 1, 0)):              # the card in front goes first
            moves = [c.animate(rate_func=MOVE).become(self.card(x, y, k, color)) for k, (c, (x, y)) in enumerate(zip(cards, spots))]
            return LaggedStart(*[moves[k] for k in order], lag_ratio=wait, run_time=0.95)

        # by image: two copies in train, one in test
        bad = self.say("Split by image: the same lesion is in both sets.", LEAK)
        self.swap(line, bad, 0.45, send([(537, 232), (691, 232), (1003, 232)], LEAK))
        leak = Line(at(809, 288), at(997, 288), color=LEAK, stroke_width=5).set_z_index(2)
        self.play(edges["Train"].animate.set_stroke(LEAK, 4), edges["Test"].animate.set_stroke(LEAK, 4),
                  leak.animate.set_stroke(LEAK), run_time=0.35, rate_func=OUT)
        self.wait(1.5)

        # by lesion: the group travels as one
        good = self.say("Split by lesion: all copies stay together.", TEAL)
        self.play(FadeOut(leak), run_time=0.2, rate_func=OUT)
        self.swap(bad, good, 0.45, send([(488, 232), (614, 232), (740, 232)], TEAL, 0),
                  edges["Train"].animate(rate_func=OUT).set_stroke(TEAL, 4), edges["Test"].animate(rate_func=OUT).set_stroke(LINE, 2))
        self.wait(2.0)

        rest = self.say("One lesion, three photos.", TEXT)
        self.swap(good, rest, 0.45, send(home, GRAY, 0), edges["Train"].animate(rate_func=OUT).set_stroke(LINE, 2))
        self.wait(0.2)

    @staticmethod
    def say(s, color):
        return put(text(s, 40, color, bold=True), 56, 512)

    @staticmethod
    def card(x, y, k, color=GRAY) -> VGroup:
        """A drawn lesion, not a photo: one outline, seen three ways."""
        frame = box(x, y, 112, 112, 12, "#1B1B1F", color, 3)
        th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        r = 1 + 0.16 * np.cos(2 * th + 0.5) + 0.09 * np.cos(3 * th + 1.9) + 0.05 * np.cos(5 * th)
        blob = VGroup()
        for size, color in ((0.31, "#8A6A52"), (0.19, "#5C4232")):
            b = VMobject(fill_color=color, fill_opacity=1, stroke_width=0)
            b.set_points_smoothly([*[(size * a * np.cos(t), size * a * np.sin(t), 0) for a, t in zip(r, th)], (size * r[0], 0, 0)])
            blob.add(b)
        blob.rotate((0, 0.7, -0.5)[k]).scale((1, 0.82, 1.12)[k]).move_to(frame).shift([(0, 0.05, -0.04)[k], (0, -0.04, 0.05)[k], 0])
        return VGroup(frame, blob)


class AccuracyTrap(Loop):
    """Every test image is a dot. A model that always answers nv is right about most of them and finds no melanoma."""

    def construct(self):
        T = F["split"]["Test"]
        total, nv, mel = T["images"], T["nv"], T["mel"]
        cols, pitch = 53, 13
        kinds = ["nv"] * nv + ["other"] * (total - nv - mel) + ["mel"] * mel
        dots = VGroup()
        for i, k in enumerate(kinds):
            c, r = divmod(i, 27)
            dots.add(Circle(0.043, stroke_width=0, fill_opacity=1, fill_color={"nv": GRAY, "other": "#3A3A41", "mel": ROSE}[k])
                     .move_to(at(62 + c * pitch, 112 + r * pitch)))
        groups = [VGroup(*dots[27 * c:min(27 * (c + 1), nv)]) for c in range(-(-nv // 27))]
        assert len(dots) <= cols * 27
        head = VGroup(put(text(f"{nv:,} nevi", 34, MUTED), 56, 78), put(text(f"{mel:,} melanomas", 34, ROSE), 744, 78, RIGHT))
        x = 806
        rows = [("Accuracy", F["base"]["acc"], TEAL), ("Macro-F1", F["base"]["f1"], TEXT), ("Melanoma recall", F["base"]["mel"], ROSE)]
        labels = VGroup(*[put(text(n, 34, MUTED), x, 78 + i * 146) for i, (n, _, _) in enumerate(rows)])
        line = put(text("What if a model always says nevus?", 40, TEXT, bold=True), 56, 512)
        tracks = VGroup(*[Line(at(x, 170 + i * 146), at(x + 418, 170 + i * 146), color=LINE, stroke_width=7) for i in range(3)])
        self.add(dots, head, labels, tracks, line)
        self.wait(1.0)

        vals = VGroup(*[put(text(v, 60, c, bold=True), x - 3, 143 + i * 146) for i, (_, v, c) in enumerate(rows)])
        bars = [Line(at(x, 170 + i * 146), at(x + max(418 * float(v), 0.5), 170 + i * 146), color=c, stroke_width=7) for i, (_, v, c) in enumerate(rows)]

        def show(i, run_time):
            p = ValueTracker(0)
            bar = bars[i].copy()
            bar.add_updater(lambda m, i=i: m.put_start_and_end_on(bars[i].get_start(), bars[i].get_start() + RIGHT * max(1e-3, bars[i].get_length() * p.get_value())))
            self.add(bar)
            live.append(bar)
            return [p.animate(run_time=run_time, rate_func=OUT).set_value(1), FadeIn(vals[i], shift=UP * 0.1, run_time=0.45, rate_func=OUT)]

        live = []
        # the sweep: every nevus is "right"
        self.play(LaggedStart(*[g.animate(rate_func=OUT).set_fill(TEAL) for g in groups], lag_ratio=0.05, run_time=1.2), *show(0, 1.2))
        self.wait(0.7)
        # the same answers, scored per class
        low = put(text("It misses every melanoma.", 40, ROSE, bold=True), 56, 512)
        self.play(*show(1, 0.6))
        self.wait(0.45)
        self.swap(line, low, 0.45, *show(2, 0.5), VGroup(*dots[:total - mel]).animate(rate_func=OUT, run_time=0.5).set_opacity(0.3))
        self.wait(2.0)

        for b in live:
            b.clear_updaters()
        back = put(text("What if a model always says nevus?", 40, TEXT, bold=True), 56, 512)
        nvs = VGroup(*dots[:nv])
        self.play(FadeOut(low, run_time=0.14, rate_func=OUT), FadeIn(back, run_time=0.6, rate_func=AFTER), *[FadeOut(b, run_time=0.3, rate_func=OUT) for b in live], FadeOut(vals, run_time=0.3, rate_func=OUT),
                  nvs.animate(run_time=0.45, rate_func=OUT).set_opacity(1).set_fill(GRAY, 1), VGroup(*dots[nv:total - mel]).animate(run_time=0.45, rate_func=OUT).set_opacity(1))
        self.wait(0.15)


class SoftVoting(Loop):
    """Algorithm 1: scale each member's bars by its weight, stack them, take the tallest."""

    def construct(self):
        classes, members, EX = F["classes"], F["weights"], F["example"]
        base, full, bw, gap = 360, 330, 14, 4                                    # px: baseline, height of p = 1, bar, gap
        span = 7 * bw + 6 * gap
        shades = ["#0F766E", "#14A89A", "#2DD4BF", "#99F0E4"]
        roses = ["#9F1239", "#D42A4C", "#F43F5E", "#FB8DA0"]
        left = [56 + i * 162 for i in range(4)]
        fx, fbw, fgap = 742, 54, 17                                              # the fusion chart
        ffull = 560

        stat, bars, scale = VGroup(), [], []
        for i, m in enumerate(members):
            x = left[i]
            stat.add(put(text(m["name"], 40, bold=True), x, 84), Line(at(x, base + 3), at(x + span, base + 3), color=LINE, stroke_width=3))
            col = VGroup()
            for j, p in enumerate(EX["members"][m["name"]]):
                h = p * full
                col.add(Rectangle(width=bw / 100, height=h / 100, stroke_width=0, fill_opacity=1, fill_color=ROSE if classes[j] == "mel" else GRAY)
                        .move_to(at(x + j * (bw + gap) + bw / 2, base - h / 2)))
            bars.append(col)
            scale.append(put(text(f"× {m['w']:.4f}", 34, TEAL, bold=True), x, base + 50))
        stat.add(put(text("Fusion", 40, bold=True), fx, 84), Line(at(fx, base + 3), at(fx + 7 * fbw + 6 * fgap, base + 3), color=LINE, stroke_width=3))
        names = VGroup()
        for j, c in enumerate(classes):
            names.add(put(text(c, 28, ROSE if c == "mel" else MUTED, bold=c == "mel"), fx + j * (fbw + fgap) + fbw / 2, base + 40, ORIGIN))
        tag = put(text("example probabilities", 30, MUTED), W - 56, 512, RIGHT)
        first = "Four models, four opinions."
        line = put(text(first, 40, TEXT, bold=True), 56, 512)
        self.add(stat, names, tag, line, *bars)
        self.wait(1.2)

        # 1. each model's bars shrink by its validation weight
        two = put(text("Weight each by validation macro-F1.", 40, TEAL, bold=True), 56, 512)
        shrink = []
        for m, col in zip(members, bars):
            for b in col:
                shrink.append(b.animate(rate_func=MOVE, run_time=0.8).stretch(m["w"], 1, about_point=b.get_bottom()))
        ghosts = VGroup(*[col.copy().set_opacity(0.22) for col in bars]).set_z_index(-1)
        self.add(ghosts)
        self.swap(line, two, 0.45, *[FadeIn(s, shift=UP * 0.1, rate_func=OUT, run_time=0.45) for s in scale], *shrink)
        self.wait(0.9)

        # 2. and travel to the stack, one model at a time, so each lands on the last
        three = put(text("Add them up.", 40, TEXT, bold=True), 56, 512)
        height = [0.0] * 7
        flying = [col.copy().set_z_index(3) for col in bars]
        moves = []
        for i, (m, col) in enumerate(zip(members, flying)):
            go = []
            for j, b in enumerate(col):
                h = EX["members"][m["name"]][j] * m["w"] * ffull
                y = base - height[j] - h / 2
                height[j] += h
                target = (Rectangle(width=fbw / 100, height=max(h, 0.5) / 100, stroke_width=0, fill_opacity=1, fill_color=(roses if classes[j] == "mel" else shades)[i])
                          .move_to(at(fx + j * (fbw + fgap) + fbw / 2, y)))
                go.append(b.animate.become(target))
            moves.append(AnimationGroup(*go, rate_func=MOVE))
        self.add(*flying)
        self.swap(two, three, 0.45, LaggedStart(*moves, lag_ratio=0.32, run_time=2.0), *[c.animate(run_time=0.3).set_opacity(0) for c in bars])

        # 3. the tallest bar wins
        k = classes.index(EX["argmax"])
        assert max(height) == height[k]
        won = put(text("The tallest bar is the answer: " + EX["argmax"] + ".", 40, ROSE, bold=True), 56, 512)
        x = fx + k * (fbw + fgap)
        ring = box(x - 7, base - height[k] - 7, fbw + 14, height[k] + 14, 8, BG, ROSE, 4).set_fill(opacity=0).set_z_index(4)
        rest = [b for col in flying for j, b in enumerate(col) if j != k]
        self.swap(three, won, 0.45, FadeIn(ring, run_time=0.35, rate_func=OUT), *[b.animate(rate_func=OUT, run_time=0.4).set_opacity(0.4) for b in rest])
        self.wait(1.9)

        again = put(text(first, 40, TEXT, bold=True), 56, 512)
        self.play(FadeOut(won, run_time=0.14, rate_func=OUT), FadeIn(again, run_time=0.6, rate_func=AFTER), FadeOut(ring, run_time=0.2, rate_func=OUT), *[FadeOut(c, run_time=0.3, rate_func=OUT) for c in flying],
                  *[FadeOut(s, run_time=0.3, rate_func=OUT) for s in scale], ghosts.animate(run_time=0.45, rate_func=OUT).set_opacity(1))
        self.wait(0.15)
