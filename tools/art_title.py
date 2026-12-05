"""Title bars: one gradient strip, gold rules, the window's name in vector lettering and whole little buttons."""
from art_parts import BLACK, MINI_TRANSPORT, boxed, face, glyph, label, ribbed_thumb, small_button
from lettering import spanned

CYAN = "#00c6ff"  # unused parts of a reference sheet
X0 = 27  # left edge of the strips in the titlebar sheet
W = 275
NAME_W = 42  # ink width of POPAMP
TITLE_COLOR = {True: "#ffffff", False: "#a8a8ad"}  # focused window, unfocused window
TITLE_SHADOW = ' transform="translate(0.6 0.8)" opacity="0.45"'
WINDOW_BUTTONS = ((245, "shade", 7, 0), (255, "min", 7, 0), (265, "close", 8, -10))  # x, glyph, width, where to measure the face
EDGE = 2  # how much further from the right end than the classic layout the title buttons sit
STRIP_SAMPLE = 17  # a column free of rules and lettering


def title(s, text, left, right, y, active=True):
    """`text` with its ink from `left` to `right`, on rows 4..10 of the strip at `y`, over a soft shadow."""
    d = spanned(text, left, right, y + 11)
    s.path(d, BLACK, TITLE_SHADOW)
    s.path(d, TITLE_COLOR[active])


def name(s, cx, y, active=True):
    """POPAMP centred on `cx`."""
    title(s, "POPAMP", cx - NAME_W / 2, cx + NAME_W / 2, y, active)


# The other windows' names, each on a picture of the main title's ground, as wide as their own titles wrote them,
# so on the shared title bar every name sits on the same metal: (text, ink width)
NAMES = {"eq": ("EQUALIZER", 62), "playlist": ("PLAYLIST EDITOR", 92), "library": ("MEDIA LIBRARY", 0)}
NAME_CX = X0 + 137  # where the main title centres POPAMP
NAME_MARGIN = 5  # ground beside the ink, as POPAMP has between its rules


def name_plate(text, ink):
    """A name's picture: the strips at the main title's place, focused at row 0 and not at 15, and the name in
    their middle. Returns the drawing and the plate's x and width."""
    left, right = NAME_CX - ink / 2, NAME_CX + ink / 2
    x = int(left) - NAME_MARGIN

    def draw(s):
        strip(s, X0, 0, 15)
        strip(s, X0, 15, 14)
        for y, active in ((0, True), (15, False)):
            title(s, text, left, right, y, active)

    return draw, x, int(right + 0.999) + NAME_MARGIN - x


def gold_rule(s, x, y, length):
    """The double gold rule with the shadow under it: one rectangle, one gradient."""
    s.vfill(x, y, length, 6, x + length // 2, 8)


def strip(s, x0, y, h, sample=STRIP_SAMPLE):
    """The strip's metal in one gradient, with the three bevel lines at each end drawn over it."""
    s.vfill(x0, y, W, h, x0 + sample, 2)
    for d in range(3):
        s.line(x0 + d, y + d, h - d)
        s.line(x0 + W - 1 - d, y + d, h - d)


def window_buttons(s, x0, y):
    for x, glyph_name, w, sample_dx in WINDOW_BUTTONS:
        boxed(s, x0 + x, y + 4, glyph_name, w, sample_dx=sample_dx)


def main_strip(s, y, active, h=14, x0=X0):
    strip(s, x0, y, h)
    for gx, gl in ((19, 93), (163, 80)):
        gold_rule(s, x0 + gx, y + 5, gl)
    boxed(s, x0 + 6, y + 4, "menu")
    window_buttons(s, x0, y)
    name(s, x0 + 137, y, active)


# The shaded main window's transport: (x, width) of each button with the black after it, all alike in a bay as
# tight round them; the window takes clicks on the same spots
SHADE_TRANSPORT = tuple((168 + 9 * i, 9) for i in range(6))


def shade_strip(s, y, active):
    strip(s, X0, y, 13 if y == 29 else 14)
    boxed(s, X0 + 6, y + 4, "menu")
    name(s, X0 + 44.5, y, active)
    s.ring(X0 + 78, y + 2, 82, 11)  # song title display
    s.rect(X0 + 79, y + 3, 80, 9, BLACK)
    s.path(f"M{X0 + 144} {y + 6}h2v1h-2zM{X0 + 144} {y + 8}h2v1h-2z", "#ffffff")  # the clock's colon
    s.rect(X0 + SHADE_TRANSPORT[0][0] - 1, y + 3, 9 * len(SHADE_TRANSPORT) + 1, 9, BLACK)  # the mini transport's bay
    fx = X0 + 177  # one face for all, fitted on the classic Play: fitted each on its own they differ
    paint = s.lin(fx, y + 4, 8, 7)
    for (x, w), glyph_name in zip(SHADE_TRANSPORT, (*MINI_TRANSPORT, "eject")):
        s.rect(fx, y + 4, w - 1, 7, paint, f' transform="translate({X0 + x - fx} 0)"')
        glyph(s, glyph_name, X0 + x, y + 4)
    # the position bar's slot, EDGE shorter than the classic one as the buttons sit EDGE further left; its paints
    # are the classic slot's
    tl, br = s.ring_paints(X0 + 225, y + 3, 19, 9)
    s.rect(X0 + 225, y + 3, 19 - EDGE, 9, br)
    s.rect(X0 + 225, y + 3, 18 - EDGE, 8, tl)
    s.rect(X0 + 226, y + 4, 17 - EDGE, 7, s.lin(X0 + 226, y + 4, 17, 7))
    window_buttons(s, X0, y)


def loose_buttons(s):
    """The separate button sprites at the sheet's left: normal row and pressed row."""
    s.rect(0, 0, X0, 44, BLACK)
    for y in (1, 10):
        small_button(s, 0, y, 8, 7, "menu")
        small_button(s, 10, y, 7, 7, "shade")
        # Close: Shade's face moved beside it, 7 wide as Minimize's, with a pixel cross
        s.rect(10, y, 7, 7, s.lin(10, y, 7, 7), ' transform="translate(9 0)"')
        glyph(s, "cross", 19, y)
    for y in (19, 28):
        small_button(s, 1, y, 7, 7, "min")
        small_button(s, 10, y, 7, 7, "min")
    s.rect(0, 36, 17, 7, s.lin(0, 36, 17, 7))
    ribbed_thumb(s, 17, 36, 9, 7, (2, 5, 8), 5, s.color(19, 39))


def maximize(s):
    """The library's Maximize, normal over pressed: Minimize's buttons at their place on the titlebar sheet, so
    they take its faces, with Maximize's glyph. It is a picture of its own, MAXIMIZE_SIZE, cut like the sheets."""
    s.rect(9, 0, 9, 18, BLACK)
    for y in (1, 10):
        small_button(s, 10, y, 7, 7, "max")


MAXIMIZE_SIZE = (18, 18)  # normal at 9, 0 and pressed at 9, 9, as Minimize on the titlebar sheet

CLUTTER = ((1, "O", 9), (9, "A", 17), (17, "I", 25), (25, "D", 33), (32, "V", 40))


def clutter_column(s, x, lit):
    """One column of the clutterbar's letters on black: grey, the `lit` one green."""
    for i, (_, letter, base) in enumerate(CLUTTER):
        ink = s.color(309, 47) if i == lit else s.color(309, 3)
        label(s, letter, x + 5.5, base + 44 if lit is not None else base, 6, ink, "Bold")


def clutterbar(s):
    s.rect(304, 0, 40, 87, BLACK)
    s.rect(304, 0, 1, 87, s.color(304, 20))
    clutter_column(s, 304, None)
    for k in range(5):
        clutter_column(s, 304 + 8 * k, k)


def titlebar(s):
    loose_buttons(s)
    main_strip(s, 0, True, h=15)  # the reference has a spare row under the first strip
    main_strip(s, 15, False)
    shade_strip(s, 29, True)
    shade_strip(s, 42, False)
    # The reference's easter-egg strips carried a slogan; here they repeat the normal title.
    with s.source(dy=-57):
        main_strip(s, 57, True)
    with s.source(dy=-57):
        main_strip(s, 72, False)
    clutterbar(s)
