"""
Explainer video (~5 min 30) following the six parts of the report: problem statement, definitions,
methods, calculations, results, conclusion and limitations. Midnight-blue background, burnt-in
subtitles, colours taken from the report figures. English by default; a French version can be
rendered from the same animation.

Prerequisite (from this folder): python prepare.py ../tables/run_2_0.npz
Render:
    manim -r 1920,1080 --fps 30 -o market_making_en scene_market_making.py Video
    VIDEO_LANG=fr manim -r 1920,1080 --fps 30 -o market_making_fr scene_market_making.py Video
then the soundtrack: python music.py <duration> and an ffmpeg merge (see README).
"""
import os, re, textwrap
import numpy as np
import pandas as pd
from manim import *

L = os.environ.get("VIDEO_LANG", "en")
C_NIGHT, C_GOLD, C_WHITE, C_CORAL = "#0B1A33", "#FFD23F", "#FFFFFF", "#FF6B6B"
# Same hues as the report (blue, orange, green, plum, grey), lightened for the dark background
C_BLUE, C_ORANGE, C_GREEN, C_PLUM, C_GREY = "#4FA3E0", "#F0A04B", "#3CC497", "#E0559B", "#A8AEB8"
FONT = "DejaVu Sans"
D = "../report/data/"
EX = np.load("excerpt.npz"); CU = np.load("cumulative.npz")
MO = pd.read_csv(D + "markout.dat", sep=" ")
TE = pd.read_csv(D + "trend_0.dat", sep=" ")
SH = pd.read_csv(D + "inventory_hist.dat", sep=" ")


def tr(fr, en):
    return fr if L == "fr" else en


def n(x, d=0):
    """Formatted number: thin space and decimal comma in French, comma and point in English."""
    s = f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−") if L == "fr" else s.replace("-", "−")


def m(x, d=0, signed=False):
    """Amount: "−8 390 $" in French, "−$8,390" in English."""
    v = n(abs(x), d)
    sg = "−" if x < 0 else ("+" if signed else "")
    return f"{sg}{v} $" if L == "fr" else f"{sg}${v}"


def T_(txt, size=26, color=C_WHITE, **kw):
    return Text(txt, font=FONT, font_size=size, color=color, **kw)


def M_(tex, size=40, color=C_WHITE):
    return MathTex(tex, font_size=size, color=color)


def text_card(lines, size=24, color=C_WHITE, stroke=C_GREY, box_width=None):
    g = VGroup(*[T_(l, size, c) for l, c in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
    box = RoundedRectangle(corner_radius=0.12, width=(box_width or g.width) + 0.6, height=g.height + 0.45,
                           fill_color="#000000", fill_opacity=0.4, stroke_color=stroke, stroke_width=1.5)
    return VGroup(box, g)


class Video(Scene):
    # ------------------------------------------------------------ helpers
    def say(self, fr, en, *anims, rt=None, extra=0.0):
        """Shows a subtitle, plays the animations while it is read, then waits until the end."""
        txt = tr(fr, en)
        duration = max(3.2, len(txt) / 15.5) + extra
        if getattr(self, "_sub", None) is not None:
            self.remove(self._sub)
        txt = re.sub(r"(\d) (\d{3})", "\\1\u00a0\\2", txt)
        lines = textwrap.wrap(txt, 66)
        text = VGroup(*[T_(l, 25) for l in lines]).arrange(DOWN, buff=0.1)
        box = RoundedRectangle(corner_radius=0.12, width=text.width + 0.6, height=text.height + 0.32,
                               fill_color="#000000", fill_opacity=0.62, stroke_width=0)
        self._sub = VGroup(box, text).to_edge(DOWN, buff=0.25)
        self.add(self._sub)
        if anims:
            r = rt or min(duration * 0.7, 3.0)
            self.play(*anims, run_time=r)
            duration -= r
        if duration > 0:
            self.wait(duration)

    def chapter(self, k, fr, en):
        self.clear_scene()
        c = T_(f"{k} · {tr(fr, en)}", 24, C_GOLD).to_corner(UL, buff=0.35)
        anims = [FadeIn(c)]
        if getattr(self, "_chap", None) is not None:
            anims.append(FadeOut(self._chap))
        self.play(*anims, run_time=0.6)
        self._chap = c

    def clear_scene(self):
        keep = {getattr(self, "_chap", None), getattr(self, "_sub", None)}
        objs = [m for m in self.mobjects if m not in keep]
        if objs:
            self.play(*[FadeOut(m) for m in objs], run_time=0.6)

    def construct(self):
        self.camera.background_color = C_NIGHT
        self.p1(); self.p2(); self.p3(); self.p4(); self.p5(); self.p6()

    # 1) Problem statement -----------------------------------------------
    def p1(self):
        title = T_(tr("Combien rapporte la tenue\nd'un carnet d'ordres ?",
                      "How much does it pay\nto make a market?"), 50).shift(UP * 0.4)
        subtitle = T_(tr("Un teneur de marché simulé sur les vraies transactions BTC/USDT de Binance",
                     "A simulated market maker on real Binance BTC/USDT trades"), 24, C_GREY).next_to(title, DOWN, 0.5)
        self.play(Write(title), run_time=2.2)
        self.say("Sur une plateforme d'échange, chaque transaction réunit quelqu'un de pressé et quelqu'un qui attendait.",
                 "On an exchange, every trade brings together someone in a hurry and someone who was waiting.",
                 FadeIn(subtitle))
        self.say("Celui qui attend des deux côtés à la fois, en permanence, s'appelle le teneur de marché.",
                 "The one who waits on both sides at once, all the time, is called the market maker.")
        self.play(FadeOut(title), FadeOut(subtitle))
        self.chapter(1, "Problématique", "The question")

        mid, stock = EX["mid"], EX["stock"]
        lo, hi = mid.min() * (1 - 3.5e-4), mid.max() * (1 + 3.5e-4)
        ax = Axes(x_range=[0, 600, 60], y_range=[lo, hi, (hi - lo) / 4], x_length=8.8, y_length=4.6,
                  axis_config={"color": C_GREY, "include_ticks": False}, tips=False).shift(LEFT * 0.9 + UP * 0.35)
        lx = T_(tr("10 minutes réelles, 10 novembre 2026", "10 real minutes, 10 November 2026"), 20, C_GREY).next_to(ax, DOWN, 0.15)
        ly = VGroup(*[T_(f"{m(v)}", 17, C_GREY).next_to(ax.c2p(0, v), LEFT, 0.12)
                      for v in np.linspace(mid.min(), mid.max(), 3)])
        t = ValueTracker(1)

        def plot_line(series, colour, w):
            def f():
                i = int(t.get_value())
                pts = [ax.c2p(k, series[k]) for k in range(0, i + 1)]
                m = VMobject(stroke_color=colour, stroke_width=w)
                m.set_points_as_corners(pts if len(pts) > 1 else pts * 2)
                return m
            return always_redraw(f)

        price = plot_line(mid, C_WHITE, 3)
        buy = plot_line(mid * (1 - 2e-4), C_PLUM, 2)
        sell = plot_line(mid * (1 + 2e-4), C_PLUM, 2)
        leg = VGroup(VGroup(Line(ORIGIN, RIGHT * 0.4, color=C_WHITE), T_(tr("prix milieu", "mid price"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Line(ORIGIN, RIGHT * 0.4, color=C_PLUM), T_(tr("nos deux ordres", "our two quotes"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Dot(color=C_BLUE), T_(tr("achat servi", "buy filled"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Dot(color=C_ORANGE), T_(tr("vente servie", "sell filled"), 18)).arrange(RIGHT, buff=0.12)
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.1).next_to(ax, UP, 0.1).align_to(ax, LEFT).shift(RIGHT * 0.3)
        leg.arrange_in_grid(1, 4, buff=0.35).next_to(ax, UP, 0.12)
        # inventory gauge
        jx = ax.get_right()[0] + 1.6
        frame = Rectangle(width=0.6, height=4.0, stroke_color=C_GREY).move_to([jx, ax.get_center()[1], 0])
        zero = DashedLine(frame.get_left(), frame.get_right(), color=C_GREY)
        jtitle = T_(tr("stock", "inventory"), 20, C_GREY).next_to(frame, UP, 0.15)
        jlab = VGroup(T_("+0,1 BTC" if L == "fr" else "+0.1 BTC", 16, C_GREY).next_to(frame, RIGHT, 0.1).align_to(frame, UP),
                      T_("−0,1 BTC" if L == "fr" else "−0.1 BTC", 16, C_GREY).next_to(frame, RIGHT, 0.1).align_to(frame, DOWN))

        def gauge():
            s = stock[int(t.get_value())] / 0.1
            h = max(abs(s) * 2.0, 0.01)
            r = Rectangle(width=0.5, height=h, fill_color=C_BLUE if s > 0 else C_ORANGE, fill_opacity=0.9, stroke_width=0)
            return r.move_to(frame.get_center() + UP * (h / 2 if s > 0 else -h / 2))
        bar = always_redraw(gauge)

        def fill_dots():
            i = t.get_value()
            g = VGroup()
            for tt, sg, px in zip(EX["t"], EX["sign"], EX["price"]):
                if tt <= i:
                    g.add(Dot(ax.c2p(tt, px), radius=0.06, color=C_BLUE if sg > 0 else C_ORANGE))
            return g
        execs = always_redraw(fill_dots)
        self.play(Create(ax), FadeIn(ly), FadeIn(lx), FadeIn(leg), FadeIn(frame), FadeIn(zero),
                  FadeIn(jtitle), FadeIn(jlab), run_time=1.2)
        self.add(price, buy, sell, execs, bar)
        self.say("Voici dix vraies minutes du bitcoin. Le teneur place un achat juste sous le prix et une vente juste au-dessus.",
                 "Here are ten real minutes of bitcoin. The market maker places a buy just below the price and a sell just above.",
                 t.animate.set_value(150), rt=6, extra=0.5)
        self.say("S'il achète puis revend, il empoche la différence. Sur le papier, c'est un revenu presque mécanique.",
                 "If he buys and then sells, he pockets the difference. On paper, it is an almost mechanical income.",
                 t.animate.set_value(320), rt=6)
        self.say("Mais quand le prix baisse, ce sont les vendeurs qui viennent à lui. Il achète, encore et encore.",
                 "But when the price falls, sellers come to him. He buys, again and again.",
                 t.animate.set_value(470), rt=5.5)
        self.say("Il se retrouve chargé de bitcoins qui valent de moins en moins. C'est tout le dilemme du métier.",
                 "He ends up loaded with bitcoins that are worth less and less. That is the whole dilemma of the job.",
                 t.animate.set_value(600), rt=5)
        self.clear_scene()
        q = text_card([(tr("La question", "The question"), C_GOLD),
                         (tr("Combien rapporte l'écart encaissé,", "How much does the captured spread earn,"), C_WHITE),
                         (tr("et combien coûtent le stock et la sélection adverse ?", "and how much do inventory and adverse selection cost?"), C_WHITE),
                         (tr("Un backtest honnête : vraies données, frais comptés.", "An honest backtest: real data, fees included."), C_GREY)], 28, stroke=C_GOLD)
        self.play(FadeIn(q, shift=UP * 0.2))
        self.say("On va décomposer son gain en morceaux exacts, puis retirer les frais. Un résultat négatif est permis, s'il est bien compris.",
                 "We will split his profit into exact pieces, then subtract fees. A negative result is fine, as long as we understand it.", extra=0.5)

    # 2) Definitions -----------------------------------------------------
    def book(self, base_y=-0.6):
        rng = np.random.default_rng(3)
        bars = VGroup()
        for k in range(1, 11):
            for side, colour in ((-1, C_BLUE), (1, C_ORANGE)):
                h = 0.6 + 1.6 * rng.random() + 0.08 * k
                r = Rectangle(width=0.42, height=h, fill_color=colour, fill_opacity=0.85, stroke_width=0)
                r.move_to([side * (0.6 * k - 0.3), base_y + h / 2, 0])
                r.side, r.k = side, k
                bars.add(r)
        return bars

    def p2(self):
        self.chapter(2, "Définitions", "Definitions")
        base = -0.6
        axis = Arrow([-6.6, base, 0], [6.2, base, 0], buff=0, color=C_GREY, stroke_width=2, tip_length=0.2)
        lp = T_(tr("prix", "price"), 20, C_GREY).next_to(axis, RIGHT, 0.1)
        bars = self.book(base)
        la = T_(tr("acheteurs en attente", "buyers waiting"), 22, C_BLUE).move_to([-4.2, 2.6, 0])
        lv = T_(tr("vendeurs en attente", "sellers waiting"), 22, C_ORANGE).move_to([4.2, 2.6, 0])
        self.play(GrowArrow(axis), FadeIn(lp), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.03), run_time=2)
        self.play(FadeIn(la), FadeIn(lv))
        self.say("Le carnet d'ordres est la liste de tous les ordres en attente : les acheteurs à gauche, les vendeurs à droite.",
                 "The order book is the list of all waiting orders: buyers on the left, sellers on the right.")
        middle = DashedLine([0, base - 0.3, 0], [0, 2.4, 0], color=C_WHITE)
        lm = T_(tr("prix milieu", "mid price"), 20).next_to(middle, UP, 0.08)
        acc = BraceBetweenPoints([-0.3, base - 0.1, 0], [0.3, base - 0.1, 0], DOWN, color=C_GOLD)
        lacc = T_(tr("écart", "spread"), 20, C_GOLD).next_to(acc, DOWN, 0.05)
        self.say("Entre le meilleur acheteur et le meilleur vendeur, il y a l'écart. Le prix milieu est au centre.",
                 "Between the best buyer and the best seller lies the spread. The mid price sits in the middle.",
                 Create(middle), FadeIn(lm), GrowFromCenter(acc), FadeIn(lacc))
        bp_card = text_card([(tr("Point de base", "Basis point"), C_GOLD),
                          ("1 pb = 0,01 %" if L == "fr" else "1 bp = 0.01%", C_WHITE),
                          (tr("≈ 6 $ pour un bitcoin à 60 000 $", "≈ $6 for a bitcoin at $60,000"), C_GREY)], 20, stroke=C_GOLD).to_corner(UR, buff=0.4).shift(DOWN * 0.5)
        self.say("Sur BTC/USDT, l'écart vaut presque toujours un centime. On mesure les distances en points de base : un pb, c'est 0,01 %.",
                 "On BTC/USDT the spread is almost always one cent. We measure distances in basis points: one bp is 0.01%.",
                 FadeOut(la), FadeOut(lv), FadeIn(bp_card))
        self.play(FadeOut(bp_card))
        d = 3.3
        ours = VGroup(*[Rectangle(width=0.24, height=3.0, fill_color=C_PLUM, fill_opacity=1, stroke_width=0)
                       .move_to([s * d, base + 1.5, 0]) for s in (-1, 1)])
        lours = VGroup(T_(tr("notre achat", "our buy"), 20, C_PLUM).next_to(ours[0], UP, 0.1),
                      T_(tr("notre vente", "our sell"), 20, C_PLUM).next_to(ours[1], UP, 0.1))
        fl = VGroup(DoubleArrow([-d, base - 0.75, 0], [0, base - 0.75, 0], buff=0, color=C_GREY, stroke_width=2, tip_length=0.15),
                    DoubleArrow([0, base - 0.75, 0], [d, base - 0.75, 0], buff=0, color=C_GREY, stroke_width=2, tip_length=0.15))
        ld = VGroup(M_(r"\delta", 30).next_to(fl[0], DOWN, 0.05), M_(r"\delta", 30).next_to(fl[1], DOWN, 0.05))
        self.play(FadeOut(acc), FadeOut(lacc))
        self.say("Le teneur de marché ajoute un ordre de chaque côté, à la distance delta du prix milieu : c'est son demi-écart.",
                 "The market maker adds one order on each side, at distance delta from the mid: his half-spread.",
                 FadeIn(ours), FadeIn(lours), GrowFromCenter(fl[0]), GrowFromCenter(fl[1]), FadeIn(ld))
        self.say("Chaque fois qu'il est servi, il gagne delta, à condition que le prix n'ait pas bougé entre-temps.",
                 "Each time he is filled he earns delta, provided the price has not moved in the meantime.")
        # adverse selection: a hurried seller sweeps through the book
        arrow = Arrow([0.4, base - 1.25, 0], [-4.4, base - 1.25, 0], buff=0, color=C_WHITE, stroke_width=6)
        lf = T_(tr("vendeur pressé", "aggressive seller"), 20).next_to(arrow, RIGHT, 0.15)
        eaten = [b for b in bars if b.side < 0 and b.k <= 7]
        self.say("Mais il n'est servi que si quelqu'un vient jusqu'à lui. Ici, un gros vendeur pressé traverse tout le carnet.",
                 "But he is only filled if someone comes all the way to him. Here a large hurried seller sweeps through the book.",
                 GrowArrow(arrow), FadeIn(lf), *[b.animate.set_opacity(0.12) for b in eaten], ours[0].animate.set_color(C_BLUE), rt=2.5)
        self.play(*[m.animate.shift(LEFT * 1.9) for m in (middle, lm, ours[1], lours[1])], run_time=1.5)
        sa = text_card([(tr("Sélection adverse", "Adverse selection"), C_PLUM),
                          (tr("être servi surtout au mauvais moment :", "being filled mostly at the wrong time:"), C_WHITE),
                          (tr("juste avant que le prix continue contre nous", "just before the price keeps moving against us"), C_WHITE)], 20, stroke=C_PLUM).to_corner(UR, buff=0.4).shift(DOWN * 0.4)
        self.say("Notre achat est servi... et le prix continue de baisser. C'est la sélection adverse : on traite surtout au mauvais moment.",
                 "Our buy gets filled... and the price keeps falling. That is adverse selection: we trade mostly at the wrong moment.",
                 FadeOut(lm), FadeOut(lours), FadeIn(sa))
        inv = text_card([(tr("Inventaire (stock)", "Inventory"), C_GREY),
                           (tr("les bitcoins détenus après les achats", "the bitcoins held after buying"), C_WHITE),
                           (tr("limité ici à 0,1 BTC de chaque côté", "capped here at 0.1 BTC either way") if True else "", C_WHITE)], 20).to_corner(UL, buff=0.4).shift(DOWN * 0.6)
        self.say("Et il garde ce bitcoin en stock. Tant que son inventaire n'est pas nul, chaque mouvement du prix change sa richesse : c'est le risque de stock.",
                 "And he keeps that bitcoin in inventory. As long as his inventory is not zero, every price move changes his wealth: that is inventory risk.",
                 FadeIn(inv))

    # 3) Methods ---------------------------------------------------------
    def p3(self):
        self.chapter(3, "Méthodes", "Method")
        src = text_card([("Binance · BTC/USDT", C_GOLD),
                           (tr("1er au 30 novembre 2026", "1 to 30 November 2026"), C_WHITE),
                           (tr(f"{n(33784026)} transactions", f"{n(33784026)} trades"), C_WHITE),
                           (tr("archive publique officielle", "official public archive"), C_GREY),
                           (tr("aucun compte, aucun ordre réel", "no account, no real order"), C_GREY)], 24, stroke=C_GOLD).to_edge(LEFT, buff=0.5).shift(UP * 0.6)
        self.play(FadeIn(src, shift=RIGHT * 0.2))
        self.say("Les données : toutes les transactions BTC/USDT de Binance en novembre 2026, publiées gratuitement. Près de 34 millions de lignes.",
                 "The data: every BTC/USDT trade on Binance in November 2026, published for free. Almost 34 million rows.")
        j, p = CU["day"], CU["price"]
        ax = Axes(x_range=[0, 30, 5], y_range=[54000, 82000, 7000], x_length=6.2, y_length=3.6,
                  axis_config={"color": C_GREY, "include_ticks": False}, tips=False).to_edge(RIGHT, buff=0.6).shift(UP * 0.6)
        curve = VMobject(stroke_color=C_WHITE, stroke_width=3).set_points_as_corners([ax.c2p(a, b) for a, b in zip(j, p)])
        l1 = T_(f"{m(77582)}", 20).next_to(ax.c2p(0, 77582), UP, 0.1).shift(RIGHT * 0.5)
        l2 = T_(f"{m(59613)}", 20).next_to(ax.c2p(30, 59613), DOWN, 0.1).shift(LEFT * 0.4)
        l3 = T_("−23 %", 34, C_CORAL).move_to(ax.c2p(19, 76000))
        lx = T_(tr("jours de novembre", "days of November"), 18, C_GREY).next_to(ax, DOWN, 0.1)
        self.say("Ce mois-là, le bitcoin passe de 77 582 à 59 613 dollars. Une forte baisse, idéale pour mettre le teneur à l'épreuve.",
                 "That month bitcoin fell from $77,582 to $59,613. A steep drop, ideal for stress-testing the market maker.",
                 Create(ax), Create(curve), FadeIn(l1), FadeIn(lx), rt=3)
        self.play(FadeIn(l2), FadeIn(l3))
        self.wait(0.8)
        self.clear_scene()
        rules = [(tr("0,01 BTC par ordre, stock limité à 0,1 BTC", "0.01 BTC per order, inventory capped at 0.1 BTC"), C_WHITE),
                  (tr("prix recalculés une fois par seconde", "quotes updated once per second"), C_WHITE),
                  (tr("servi seulement si le prix passe à travers l'ordre", "filled only if the price trades through the order"), C_WHITE),
                  (tr("demi-écart testé de 0,5 à 10 pb", "half-spread tested from 0.5 to 10 bp"), C_WHITE),
                  (tr("frais de Binance retirés à la fin", "Binance fees subtracted at the end"), C_WHITE)]
        rg = VGroup(*[VGroup(T_(f"{k + 1}", 26, C_GOLD), T_(t_, 26, c)).arrange(RIGHT, buff=0.35) for k, (t_, c) in enumerate(rules)]
                    ).arrange(DOWN, aligned_edge=LEFT, buff=0.32).shift(UP * 0.5)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rg[:2]], lag_ratio=0.4), run_time=1.4)
        self.say("Le teneur simulé affiche un achat et une vente de 0,01 bitcoin, sans jamais détenir plus de 0,1 bitcoin. Il met ses prix à jour chaque seconde.",
                 "The simulated maker quotes a buy and a sell of 0.01 bitcoin, never holding more than 0.1 bitcoin. He updates his prices every second.")
        self.play(FadeIn(rg[2], shift=RIGHT * 0.2))
        self.say("Règle prudente : son ordre n'est servi que si une transaction passe strictement à travers son prix. Sa place dans la file d'attente n'importe alors plus.",
                 "A cautious rule: his order is filled only if a trade goes strictly through his price. His place in the queue then no longer matters.")
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rg[3:]], lag_ratio=0.4), run_time=1.2)
        self.say("On fait varier l'écart affiché, et on compare un teneur naïf à un teneur qui décale ses prix selon son stock.",
                 "We vary the quoted spread, and compare a naive maker with one who shifts his prices according to his inventory.")

    # 4) Calculations ----------------------------------------------------
    def p4(self):
        self.chapter(4, "Calculs", "The maths")
        f1 = M_(r"\Pi \;=\; \sum_i s_i\,x_i\,(m_T - p_i)", 48).shift(UP * 2.0)
        leg = T_(tr("s = +1 achat, −1 vente · x quantité · p prix · m prix milieu",
                    "s = +1 buy, −1 sell · x size · p price · m mid price"), 20, C_GREY).next_to(f1, DOWN, 0.3)
        self.play(Write(f1), FadeIn(leg), run_time=2)
        self.say("Le gain total est la somme, sur toutes les exécutions, de l'écart entre le prix final et le prix payé.",
                 "The total profit is the sum, over all fills, of the gap between the final price and the price paid.")
        f2 = MathTex(r"m_T - p_i \;=\;", r"(m^c_i - p_i)", r"\;+\;", r"(m_{t_i+\tau} - m^c_i)", r"\;+\;",
                     r"(m_T - m_{t_i+\tau})", font_size=40).shift(UP * 0.3)
        f2[1].set_color(C_GREEN); f2[3].set_color(C_PLUM); f2[5].set_color(C_GREY)
        b1 = Brace(f2[1], DOWN, color=C_GREEN); t1 = T_(tr("écart encaissé", "captured spread"), 20, C_GREEN).next_to(b1, DOWN, 0.08)
        b2 = Brace(f2[3], DOWN, color=C_PLUM); t2 = T_(tr("sélection adverse", "adverse selection"), 20, C_PLUM).next_to(b2, DOWN, 0.08)
        b3 = Brace(f2[5], DOWN, color=C_GREY); t3 = T_(tr("risque de stock", "inventory risk"), 20, C_GREY).next_to(b3, DOWN, 0.08)
        self.say("On coupe cet écart en trois morceaux qui s'emboîtent exactement, sans aucun reste.",
                 "We split that gap into three pieces that fit together exactly, with nothing left over.", Write(f2), rt=2.5)
        self.say("D'abord l'écart encaissé : la distance entre le prix milieu au moment de coter et notre prix.",
                 "First the captured spread: the distance between the mid when we quoted and our price.", GrowFromCenter(b1), FadeIn(t1))
        self.say("Ensuite la sélection adverse : de combien le prix a bougé contre nous dans les dix secondes qui suivent.",
                 "Then adverse selection: how far the price moved against us in the following ten seconds.", GrowFromCenter(b2), FadeIn(t2))
        self.say("Enfin le risque de stock : ce que gagne ou perd le bitcoin gardé ensuite, jusqu'à la fin.",
                 "Finally inventory risk: what the bitcoin we kept gains or loses afterwards, until the end.", GrowFromCenter(b3), FadeIn(t3))
        self.clear_scene()
        # order of magnitude: spread versus fees on one fill
        title = T_(tr("Une exécution de 0,01 BTC à 60 000 $, demi-écart 2 pb", "One 0.01 BTC fill at $60,000, half-spread 2 bp"), 28).shift(UP * 2.3)
        base = DOWN * 1.9
        e = Rectangle(width=1.6, height=0.12 / 0.45 * 2.9, fill_color=C_GREEN, fill_opacity=0.95, stroke_width=0)
        f = Rectangle(width=1.6, height=2.9, fill_color=C_CORAL, fill_opacity=0.95, stroke_width=0)
        e.move_to(base + LEFT * 2 + UP * e.height / 2); f.move_to(base + RIGHT * 2 + UP * f.height / 2)
        le = VGroup(T_(tr("écart encaissé", "spread earned"), 22, C_GREEN), T_("0,12 $" if L == "fr" else "$0.12", 30)).arrange(DOWN, buff=0.1).next_to(e, UP, 0.15)
        lf = VGroup(T_(tr("frais (7,5 pb)", "fees (7.5 bp)"), 22, C_CORAL), T_("0,45 $" if L == "fr" else "$0.45", 30)).arrange(DOWN, buff=0.1).next_to(f, UP, 0.15)
        floor_line = Line(base + LEFT * 3.5, base + RIGHT * 3.5, color=C_GREY)
        self.play(FadeIn(title), Create(floor_line))
        self.say("Un ordre de grandeur. Placé à 12 dollars du prix milieu, le teneur gagne 12 centimes par exécution de 0,01 bitcoin.",
                 "An order of magnitude. Placed $12 from the mid, the maker earns 12 cents per 0.01 bitcoin fill.", GrowFromEdge(e, DOWN), FadeIn(le))
        self.say("Les frais d'un compte qui paie en BNB, 7,5 pb, coûtent 45 centimes sur la même exécution : près de quatre fois plus.",
                 "The fees of an account paying in BNB, 7.5 bp, cost 45 cents on the same fill: almost four times more.", GrowFromEdge(f, DOWN), FadeIn(lf))

    # 5) Results ---------------------------------------------------------
    def p5(self):
        self.chapter(5, "Résultats", "Results")
        j = CU["day"]
        ax = Axes(x_range=[0, 30, 5], y_range=[-24000, 16000, 8000], x_length=9.0, y_length=4.9,
                  axis_config={"color": C_GREY, "include_ticks": False}, tips=False).shift(UP * 0.35 + LEFT * 1.3)
        ly = VGroup(*[T_(f"{m(v)}", 16, C_GREY).next_to(ax.c2p(0, v), LEFT, 0.1) for v in (-16000, -8000, 0, 8000, 16000)])
        zero = DashedLine(ax.c2p(0, 0), ax.c2p(30, 0), color=C_GREY, stroke_width=1.5)
        lx = T_(tr("jours de novembre · demi-écart 2 pb", "days of November · half-spread 2 bp"), 18, C_GREY).next_to(ax, DOWN, 0.12)
        tE, tA, tB = ValueTracker(0.01), ValueTracker(0.01), ValueTracker(0.01)

        def curve(y, colour, t, w=4):
            def f():
                k = max(2, int(np.searchsorted(j, t.get_value())) + 1)
                m = VMobject(stroke_color=colour, stroke_width=w)
                m.set_points_as_corners([ax.c2p(a, b) for a, b in zip(j[:k], y[:k])])
                return m
            return always_redraw(f)

        def label(y, colour, caption, t):
            return always_redraw(lambda: T_(caption, 20, colour).next_to(
                ax.c2p(t.get_value(), y[min(len(y) - 1, int(np.searchsorted(j, t.get_value())))]), RIGHT, 0.12))

        cE, cA, cB = curve(CU["E"], C_GREEN, tE), curve(CU["A"], C_PLUM, tA), curve(CU["gross"], C_BLUE, tB, 5)
        self.play(Create(ax), FadeIn(ly), Create(zero), FadeIn(lx))
        self.add(cE, label(CU["E"], C_GREEN, tr("écart encaissé", "spread earned"), tE))
        self.say("Voici le résultat sur tout le mois. L'écart encaissé monte régulièrement, jour après jour.",
                 "Here is the result over the whole month. The captured spread climbs steadily, day after day.",
                 tE.animate.set_value(30), rt=5.5)
        self.add(cA, label(CU["A"], C_PLUM, tr("sélection adverse", "adverse selection"), tA))
        self.say("Mais la sélection adverse descend encore plus vite. Chaque exécution arrive au mauvais moment.",
                 "But adverse selection falls even faster. Every fill arrives at the wrong moment.",
                 tA.animate.set_value(30), rt=5.5)
        self.add(cB, label(CU["gross"], C_BLUE, tr("gain total", "total profit"), tB))
        self.say("La somme, avant tout frais, glisse sous zéro et n'en remonte jamais.",
                 "The sum, before any fees, slips below zero and never comes back.",
                 tB.animate.set_value(30), rt=5)
        summary = text_card([(tr("Novembre 2026, avant frais", "November 2026, before fees"), C_GOLD),
                             (f"{tr('écart', 'spread')}            {m(13791, signed=True)}", C_GREEN),
                             (f"{tr('sél. adverse', 'adverse sel.')}   {m(-22400)}", C_PLUM),
                             (f"{tr('stock', 'inventory')}             {m(220, signed=True)}", C_GREY),
                             (f"{tr('total', 'total')}             {m(-8390)}", C_BLUE),
                             (f"{tr('après frais BNB', 'after BNB fees')}  {m(-60084)}", C_CORAL)], 21, stroke=C_GOLD).to_edge(RIGHT, buff=0.3).shift(UP * 0.4)
        self.say("Bilan : 13 791 dollars d'écart, 22 400 de sélection adverse, un stock presque neutre. Moins 8 390 dollars avant frais, moins 60 084 après.",
                 "Bottom line: $13,791 of spread, $22,400 of adverse selection, a near-neutral inventory. Minus $8,390 before fees, minus $60,084 after.",
                 FadeIn(summary, shift=LEFT * 0.2), extra=1)
        self.clear_scene()

        # Widening the spread: fewer fills, same loss per dollar
        deltas = ["0,5", "1", "2", "3", "5"] if L == "fr" else ["0.5", "1", "2", "3", "5"]
        execs = [2720314, 1971938, 775625, 317484, 72011]
        gross = [-1.37, -1.31, -1.22, -1.17, -1.29]
        t_left = T_(tr("exécutions sur le mois", "fills over the month"), 22, C_BLUE).move_to([-3.4, 2.5, 0])
        t_right = T_(tr("gain par dollar échangé (pb)", "profit per dollar traded (bp)"), 22, C_PLUM).move_to([3.4, 2.5, 0])
        bars_left, bars_right, labs = VGroup(), VGroup(), VGroup()
        for k, (dl, ex, b) in enumerate(zip(deltas, execs, gross)):
            x1, x2 = -5.4 + k * 1.0, 1.4 + k * 1.0
            h1 = 3.4 * ex / execs[0]; h2 = 3.4 * abs(b) / 1.5
            r1 = Rectangle(width=0.62, height=max(h1, 0.03), fill_color=C_BLUE, fill_opacity=0.9, stroke_width=0).move_to([x1, -1.2 + h1 / 2, 0])
            r2 = Rectangle(width=0.62, height=h2, fill_color=C_PLUM, fill_opacity=0.9, stroke_width=0).move_to([x2, 1.6 - h2 / 2, 0])
            bars_left.add(r1); bars_right.add(r2)
            labs.add(T_(dl, 18, C_GREY).move_to([x1, -1.5, 0]), T_(dl, 18, C_GREY).move_to([x2, 1.85, 0]),
                     T_(n(b, 2), 17).next_to(r2, DOWN, 0.08))
        lx1 = T_(tr("demi-écart (pb)", "half-spread (bp)"), 18, C_GREY).move_to([-3.4, -1.9, 0])
        floor1 = Line([-5.9, -1.2, 0], [-0.9, -1.2, 0], color=C_GREY); floor2 = Line([0.9, 1.6, 0], [5.9, 1.6, 0], color=C_GREY)
        self.play(FadeIn(t_left), FadeIn(t_right), Create(floor1), Create(floor2), FadeIn(lx1), FadeIn(VGroup(*labs[0::3], *labs[1::3])))
        self.say("Et si le teneur affichait un écart plus large ? Il traite beaucoup moins : de 2,7 millions d'exécutions à 72 000.",
                 "What if the maker quoted a wider spread? He trades far less: from 2.7 million fills down to 72,000.",
                 LaggedStart(*[GrowFromEdge(r, DOWN) for r in bars_left], lag_ratio=0.2), rt=3)
        self.say("Mais par dollar échangé, la perte ne bouge presque pas : autour de 1,2 à 1,4 point de base, quel que soit l'écart.",
                 "But per dollar traded the loss barely moves: around 1.2 to 1.4 basis points, whatever the spread.",
                 LaggedStart(*[GrowFromEdge(r, UP) for r in bars_right], lag_ratio=0.2), FadeIn(VGroup(*labs[2::3])), rt=3)
        self.say("Avec un écart large, les seules exécutions qui restent sont celles où le prix a fait un grand saut : les pires.",
                 "With a wide spread, the only fills left are those where the price made a big jump: the worst ones.")
        self.clear_scene()

        # After a fill: the price keeps moving against us
        ax2 = Axes(x_range=[0, 9, 1], y_range=[-1.6, 0.2, 0.4], x_length=8.5, y_length=4.2,
                   axis_config={"color": C_GREY, "include_ticks": False}, tips=False).shift(UP * 0.4)
        hs = ["0", "1", "2", "5", "10", "20", "30", "60", "120", "300"]
        lxs = VGroup(*[T_(h, 16, C_GREY).next_to(ax2.c2p(k, -1.6), DOWN, 0.1) for k, h in enumerate(hs)])
        lys = VGroup(*[T_(n(v, 1), 16, C_GREY).next_to(ax2.c2p(0, v), LEFT, 0.1) for v in (-1.5, -1.0, -0.5, 0.0)])
        tx = T_(tr("secondes après l'exécution", "seconds after the fill"), 18, C_GREY).next_to(lxs, DOWN, 0.1)
        ty = T_(tr("gain moyen par exécution (pb)", "average profit per fill (bp)"), 18, C_GREY).next_to(ax2, UP, 0.1)
        z0 = DashedLine(ax2.c2p(0, 0), ax2.c2p(9, 0), color=C_GREY)
        mo = VMobject(stroke_color=C_PLUM, stroke_width=5).set_points_as_corners([ax2.c2p(k, v) for k, v in enumerate(MO["d2"])])
        pts = VGroup(*[Dot(ax2.c2p(k, v), radius=0.06, color=C_PLUM) for k, v in enumerate(MO["d2"])])
        self.play(Create(ax2), FadeIn(lxs), FadeIn(lys), FadeIn(tx), FadeIn(ty), Create(z0))
        self.say("Regardons ce qui se passe juste après une exécution. Dès la seconde suivante, le prix est déjà passé de l'autre côté de notre ordre.",
                 "Let us look at what happens right after a fill. By the next second, the price has already moved past our order.",
                 Create(mo), FadeIn(pts), rt=4)
        self.say("Dix secondes plus tard, chaque exécution perd en moyenne 1,3 point de base. L'écart encaissé est perdu, et au-delà.",
                 "Ten seconds later, each fill loses 1.3 basis points on average. The captured spread is gone, and more.")
        self.clear_scene()

        # When the price trends strongly
        tt = T_(tr("Heures classées selon l'amplitude du mouvement du prix", "Hours ranked by how much the price moved"), 24).shift(UP * 2.6)
        base = UP * 1.3
        grp = VGroup()
        for k, row in TE.iterrows():
            x = -4.6 + k * 2.3
            h = 2.7 * abs(row.gross) / 36
            r = Rectangle(width=1.0, height=h, fill_color=C_BLUE, fill_opacity=0.9, stroke_width=0).move_to([x, base[1] - h / 2, 0])
            lab = T_(f"{n(row.abs_ret_bp, 0 if row.abs_ret_bp > 10 else 1)} pb" if L == "fr" else f"{n(row.abs_ret_bp, 0 if row.abs_ret_bp > 10 else 1)} bp", 18, C_GREY).move_to([x, base[1] + 0.3, 0])
            val = T_(f"{m(row.gross, 1)}", 18).next_to(r, DOWN, 0.08)
            grp.add(VGroup(r, lab, val))
        floor_line = Line([-5.6, base[1], 0], [5.6, base[1], 0], color=C_GREY)
        cap = T_(tr("gain moyen par heure", "average profit per hour"), 18, C_GREY).next_to(floor_line, LEFT, 0.1).shift(UP * 0.3 + RIGHT * 1.3)
        self.play(FadeIn(tt), Create(floor_line))
        self.say("Et quand le prix tend fortement ? Dans les heures calmes, le teneur perd à peine un dollar par heure.",
                 "And when the price trends hard? In calm hours, the maker loses barely one dollar per hour.",
                 FadeIn(grp[0][1]), GrowFromEdge(grp[0][0], UP), FadeIn(grp[0][2]))
        self.say("Plus le prix bouge, plus il traite, et plus la sélection adverse l'emporte. Dans les heures les plus agitées, il perd 36 dollars par heure.",
                 "The more the price moves, the more he trades, and the more adverse selection wins. In the wildest hours he loses $36 per hour.",
                 LaggedStart(*[AnimationGroup(FadeIn(g[1]), GrowFromEdge(g[0], UP), FadeIn(g[2])) for g in grp[1:]], lag_ratio=0.35), rt=4)
        self.clear_scene()

        # Inventory management
        tt = T_(tr("Décaler ses prix selon son stock", "Shifting quotes with inventory"), 26).shift(UP * 2.6)
        base_y, bw = -1.3, 0.22
        hist = VGroup()
        for _, row in SH.iterrows():
            x = row.centre * 55
            for col, colour, dx in (("share0", C_BLUE, -bw / 2), ("share1", C_ORANGE, bw / 2)):
                h = max(row[col] * 0.11, 0.005)
                hist.add(Rectangle(width=bw, height=h, fill_color=colour, fill_opacity=0.9, stroke_width=0).move_to([x + dx, base_y + h / 2, 0]))
        floor_line = Line([-6.2, base_y, 0], [6.2, base_y, 0], color=C_GREY)
        lab = VGroup(*[T_(s, 18, C_GREY).move_to([v * 55, base_y - 0.3, 0]) for v, s in
                       ((-0.1, "−0,1" if L == "fr" else "−0.1"), (0, "0"), (0.1, "+0,1" if L == "fr" else "+0.1"))])
        ls = T_(tr("stock (BTC) · part du temps", "inventory (BTC) · share of time"), 18, C_GREY).next_to(lab, DOWN, 0.1)
        leg = VGroup(VGroup(Square(0.2, fill_color=C_BLUE, fill_opacity=1, stroke_width=0), T_(tr("naïf", "naive"), 20)).arrange(RIGHT, buff=0.12),
                     VGroup(Square(0.2, fill_color=C_ORANGE, fill_opacity=1, stroke_width=0), T_(tr("avec gestion d'inventaire", "with inventory control"), 20)).arrange(RIGHT, buff=0.12)
                     ).arrange(RIGHT, buff=0.6).next_to(tt, DOWN, 0.15)
        self.play(FadeIn(tt), Create(floor_line), FadeIn(lab), FadeIn(ls), FadeIn(leg))
        self.say("Dernier essai : le teneur décale ses deux prix quand il est chargé, pour attirer les ordres qui le ramènent vers zéro.",
                 "One last try: the maker shifts both prices when he is loaded, to attract orders that bring him back to zero.",
                 LaggedStart(*[GrowFromEdge(r, DOWN) for r in hist], lag_ratio=0.01), rt=3)
        res = text_card([(tr("risque horaire : −30 %", "hourly risk: −30%"), C_GREEN),
                           (tr(f"perte : {m(-10225)} au lieu de {m(-8390)}", f"loss: {m(-10225)} instead of {m(-8390)}"), C_CORAL)], 19, stroke=C_GREY).to_edge(RIGHT, buff=0.2).shift(UP * 0.7)
        self.say("Son stock reste bien plus petit, et son résultat varie 30 % de moins. Mais la perte ne diminue pas : il traite plus, et paie plus de sélection adverse.",
                 "His inventory stays much smaller, and his result swings 30% less. But the loss does not shrink: he trades more, and pays more adverse selection.",
                 FadeIn(res))

    # 6) Conclusion and limitations --------------------------------------
    def p6(self):
        self.chapter(6, "Conclusion et limites", "Conclusion and limits")
        c = text_card([(tr("À retenir", "Key takeaway"), C_GOLD),
                         (tr("L'écart encaissé est réel, mais la sélection adverse le reprend.", "The captured spread is real, but adverse selection takes it back."), C_WHITE),
                         (tr("Le risque de stock reste petit grâce à la limite d'inventaire.", "Inventory risk stays small thanks to the position cap."), C_WHITE),
                         (tr("Avec les frais, le teneur simple perd de l'argent.", "After fees, the simple market maker loses money."), C_WHITE)], 26, stroke=C_GOLD).shift(UP * 1.2)
        self.play(FadeIn(c, shift=UP * 0.2))
        self.say("Tenir un carnet d'ordres ne rapporte rien à un acteur lent : l'écart est réel, mais la sélection adverse le reprend avec intérêts.",
                 "Making a market pays nothing to a slow player: the spread is real, but adverse selection takes it back with interest.", extra=0.5)
        self.say("Les vrais teneurs de marché gagnent ailleurs : une latence de quelques microsecondes, une place en tête de file, des remises sur frais.",
                 "Real market makers earn elsewhere: microsecond latency, a place at the front of the queue, fee rebates.")
        self.clear_scene()
        lim = text_card([(tr("Limites", "Limits"), C_GOLD),
                           (tr("· pas de carnet complet : le prix milieu est reconstruit", "· no full order book: the mid price is rebuilt"), C_WHITE),
                           (tr("· règle d'exécution prudente, latence d'une seconde", "· cautious fill rule, one-second latency"), C_WHITE),
                           (tr("· un seul mois, en forte baisse, une seule paire", "· a single month, falling hard, one pair"), C_WHITE),
                           (tr("· frais VIP traités comme des ordres de grandeur", "· VIP fees treated as orders of magnitude"), C_WHITE)], 26, stroke=C_GREY).shift(UP * 0.9)
        self.play(FadeIn(lim, shift=UP * 0.2))
        self.say("Les limites sont dites franchement : on ne voit que les transactions, pas le carnet complet, et la latence d'une seconde est celle d'un particulier.",
                 "The limits, stated plainly: we only see trades, not the full book, and a one-second latency is that of an individual.")
        self.say("Une variante plus rapide et une règle plus optimiste ne changent pas la conclusion. Un mois calme pourrait nuancer les chiffres.",
                 "A faster variant and a more optimistic rule do not change the conclusion. A calm month might shade the numbers.")
        self.clear_scene()
        end = VGroup(T_(tr("Combien rapporte la tenue d'un carnet d'ordres ?", "How much does it pay to make a market?"), 34),
                     T_(tr("Données publiques Binance · simulation, aucun ordre réel", "Public Binance data · simulation, no real order"), 22, C_GREY)).arrange(DOWN, buff=0.4)
        self.remove(self._sub); self._sub = None
        self.play(FadeIn(end), run_time=1.2)
        self.wait(3.5)
        self.play(FadeOut(end), FadeOut(self._chap), run_time=1.5)
