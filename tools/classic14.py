"""The classic layout as the windows of a skin for Popamp 1.4.0: the main window, the equalizer, the playlist and
the plug-in windows' frame, on one shared title bar, each with its shade bar.

Every picture is an area of a classic sheet, where the classic layout has it, so the windows look as they did
when the player laid them out; cut.py then cuts the areas into the skin's own files. What differs between skins
is the title bar: where its corners, rules and plain ground are on the titlebar sheet and where each window's
name plate is (`Look`). The main window's bar view and the media library are each skin's own.

The same file is in every skin made from classic sheets (Classified, D11, Purple Glow); change all three.
"""
from dataclasses import dataclass, field

TITLE_H = 14
BOX = 9  # a title button


@dataclass
class Look:
    """Where a skin's title bar pieces are. x is on the titlebar sheet (the main title starts at 27); the
    plates are (x, w) on each window's own title strip; the gaps are the plain ground beside Main Menu and
    Minimize before the rules start."""

    sheet: object  # a sheet's name -> its path as skin.toml names it
    left: int  # the corner at the bar's left end, from 27
    right: int  # the corner at its right end, ending at 302
    plain: int  # a column of plain ground
    fill: int  # a column of the rules (the plain one again where there are none)
    plates: dict = field(default_factory=dict)  # main, eq, playlist: (x, w)
    # a window whose name is drawn elsewhere: (sheet, x, w, focused y, unfocused y), in place of its plate
    names: dict = field(default_factory=dict)
    menu_gap: int = 3
    min_gap: int = 3
    # How much further from the right end than the classic layout the right buttons sit; the shaded strips'
    # pictures then stop before their buttons and the position slot is as much shorter
    edge: int = 0
    pl_ground: int = 29  # the column of the shaded playlist's right end that its buttons sit on, when `edge`
    pl_end: int = 2  # the shaded playlist's right corner then: its edge and ground, so the edge scales as the window's
    # How much taller than the classic 116 the main window is: the position bar, the grooves round it, the
    # transport and Shuffle and Repeat sit as much lower, under controls at the bar's height
    taller: int = 0
    # The plug-in windows' plain frame, cut from the playlist's outer edges without its list frame, scrollbar
    # or buttons: left, right, top (under the title bar) and bottom; the bottom-right 25 columns hold the grip
    plugin_frame: tuple = (5, 5, 4, 9)
    # Where the shaded main window's transport buttons take clicks: (x, width) of each, the classic spots
    shade_transport: tuple = ((169, 8), (177, 10), (187, 10), (197, 9), (206, 8), (216, 9))
    # The shaded playlist as the shaded main window's strip instead of the classic one: its ground under the
    # buttons and its song display as the title's well, (left end, tile, right end) columns of it and the ends'
    # width; empty keeps the classic strip
    pl_shade_well: tuple = ()


def toml(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {toml(x)}" for k, x in v.items()) + " }"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(toml(x) for x in v) + "]"
    return f'"{v}"' if isinstance(v, str) else str(v)


def element(kind, place, table, **keys):
    """One element as TOML; a place with a text in it is `edges`, else `rect`."""
    where = "edges" if any(isinstance(v, str) for v in place) else "rect"
    return ["", f"[[{table}]]", f'type = "{kind}"', f"{where} = {toml(list(place))}", *(f"{k} = {toml(v)}" for k, v in keys.items())]


class Classic:
    def __init__(self, look):
        self.look = look

    def area(self, sheet, x, y, w, h, **more):
        return {"file": self.look.sheet(sheet), "area": [x, y, w, h], **more}

    def button(self, sheet, normal, pressed, w, h):
        return {"normal": self.area(sheet, *normal, w, h), "pressed": self.area(sheet, *pressed, w, h)}

    def toggle(self, sheet, states, w, h):
        """Off, off pressed, on and on pressed."""
        return {k: self.area(sheet, x, y, w, h) for k, (x, y) in zip(("normal", "pressed", "on", "on_pressed"), states)}

    def frames(self, sheet, first, step, count, **more):
        return {"file": self.look.sheet(sheet), "first": list(first), "step": list(step), "count": count, **more}

    # --- the title bar and its buttons ---------------------------------------------------------------------

    def strip(self, x, w):
        """A slice of the main title strip, by focus."""
        return {"normal": self.area("titlebar", x, 0, w, TITLE_H), "inactive": self.area("titlebar", x, 15, w, TITLE_H)}

    def title_bar(self):
        k = self.look
        plain, fill = self.strip(k.plain, 1), self.strip(k.fill, 1)
        pieces = {"left": self.strip(27, k.left), "left_buttons": plain, "left_fill": fill, "title_left": plain, "title_back": plain,
                  "title_right": plain, "right_fill": fill, "right_buttons": plain, "right": self.strip(302 - k.right, k.right)}  # fmt: skip
        return ["", "[bars.title]", f"height = {TITLE_H}", *(f"{name} = {toml(v)}" for name, v in pieces.items())]

    def letters(self, window):
        """`title_bar` and the window's name plate on it."""
        if window in self.look.names:
            sheet, x, w, y, y2 = self.look.names[window]
        else:
            x, w = self.look.plates[window]
            sheet, y, dy = {"main": ("titlebar", 0, 15), "eq": ("eqmain", 134, 15), "playlist": ("pledit", 0, 21)}[window]
            y2 = y + dy
        name = {"normal": self.area(sheet, x, y, w, TITLE_H), "inactive": self.area(sheet, x, y2, w, TITLE_H)}
        return ['title_bar = "title"', f"title_letters = {toml(name)}"]

    def bar_button(self, look, x, corner="right", gap=None, **keys):
        room = {} if gap is None else {"gap": gap}
        x += self.look.edge if corner == "right" else 0
        return element("button", (x, 3, BOX, BOX), "window.bar_button", corner=corner, **room, **look, **keys)

    def title_button(self, sx):
        return self.button("titlebar", (sx, 0), (sx, 9), BOX, BOX)

    def gap(self):
        """The ground beside a window's first button from the right before the rules, as Minimize's on the main window."""
        return [self.look.min_gap, 0]

    def close(self, command, cursor, x=2, **keys):
        return self.bar_button(self.title_button(18), x, click=command, cursor=cursor, tip="Close", **keys)

    def shade(self, x, command, **keys):
        """Shade on the window's bars: Unshade while the window is shaded."""
        looks = self.toggle("titlebar", ((0, 18), (9, 18), (0, 27), (9, 27)), BOX, BOX)
        return element("toggle", (x + self.look.edge, 3, BOX, BOX), "window.bar_button", corner="right", flag="shaded", **looks, click=command, **keys)

    def shade_pieces(self, sheet, focused, unfocused, buttons, width=275):
        """A shade bar of a fixed window: the title strip's corners and ground, and its middle as one picture, as
        the classic strip shows it; with `edge`, up to its buttons (`buttons` from the right end), which then
        sit on the ground."""
        k = self.look
        x0 = 27 if sheet == "titlebar" else 0
        pic = lambda x, w: {"normal": self.area(sheet, x0 + x, focused, w, TITLE_H), "inactive": self.area(sheet, x0 + x, unfocused, w, TITLE_H)}
        plain = pic(k.plain - 27, 1)
        pieces = {"left": pic(0, k.left), "left_buttons": plain, "fill": plain, "right_buttons": plain, "right": pic(width - k.right, k.right)}
        middle = pic(k.left, width - k.left - (buttons + k.edge if k.edge else k.right))
        return [f"height = {TITLE_H}", *(f"{name} = {toml(v)}" for name, v in pieces.items())], middle

    # --- the main window -------------------------------------------------------------------------------------

    def main_window(self, bar=()):
        """The main window; `bar` is the skin's bar view, `[window.bar]` and its elements."""
        v = "window.normal.element"
        e = ["", "[[window]]", 'id = "main"', 'placement = "free"', 'empty_press = "move-if-easy"', "wheel_volume = 8"]
        t = self.look.taller
        e += ["", "[window.normal]", f"size = [275, {116 + t}]", 'cursor = "normal"', *self.letters("main")]
        e += element("image", (0, TITLE_H, 275, 116 + t - TITLE_H), v, normal=self.area("main", 0, TITLE_H, 275, 116 + t - TITLE_H))
        e += element("drag", (0, 0, 275, TITLE_H), v, double="toggle-windowshade", cursor="titlebar")
        e += self.clutter_bar(v)
        e += self.status(v)
        e += element("clock", (36, 26, 63, 13), v, hide="stopped")
        e += element("button", (36, 26, 63, 13), v, press="toggle-time-mode", menu="time")
        e += element("marquee", (109, 24, 158, 12), v, area=[2, 3, 154, 6], double="file-info", cursor="songname",
                     tip="Song Title (right-click for options)", menu="song-title")  # fmt: skip
        e += element("text", (111, 43, 15, 6), v, text="kbps")
        e += element("text", (156, 43, 10, 6), v, text="khz")
        e += self.mono_stereo(v)
        e += element("vis", (24, 43, 76, 16), v)
        e += element("button", (24, 43, 76, 16), v, press="cycle-vis-mode", menu="vis")
        e += element("slider", (16, 72 + t, 248, 10), v, value="position", track=self.frames("posbar", (0, 0, 248, 10), (0, 0), 1),
                     thumb=self.button("posbar", (248, 0), (278, 0), 29, 10), thumb_len=29, live=False, show="seekable", cursor="posbar",
                     menu="seek")  # fmt: skip
        e += self.volume(v, (107, 57))
        e += self.balance(v, (177, 57))
        for i, (x, y) in enumerate(((16, 88), (39, 88), (62, 88), (85, 88), (108, 88), (136, 89))):
            e += element("button", (x, y + t, *self.TRANSPORT[i][0][2:]), v, **self.transport(i))
        e += self.toggles(v, (164, 89 + t), (210, 89 + t), (219, 58), (242, 58))
        e += ["", "[window.shade]", "size = [275, 14]", 'cursor = "wsnormal"', 'shade_bar = "main"']
        e += self.bar_button(self.title_button(0), 6, corner="left", gap=[0, self.look.menu_gap], menu_press="main", cursor="mainmenu",
                             tip="Main Menu")  # fmt: skip
        e += self.bar_button(self.title_button(9), 22, gap=[self.look.min_gap, 0], click="minimize", cursor="min", tip="Minimize")
        e += self.shade(12, "toggle-windowshade", cursor="winbut", tip="Toggle Windowshade Mode")
        e += self.close("exit", "close")
        return e + list(bar)

    # The transport: its sprite (x, y, w, h) on cbuttons, pressed under it, what a click runs with Shift and
    # Ctrl, and its menu
    TRANSPORT = (
        ((0, 0, 23, 18), ("previous", "back5s", "start-of-list"), "previous", "Previous"),
        ((23, 0, 23, 18), ("play", "open-file", "open-url"), "play", "Play"),
        ((46, 0, 23, 18), ("pause", None, None), "pause", "Pause"),
        ((69, 0, 23, 18), ("stop", "stop-fadeout", "stop-after-current"), "stop", "Stop"),
        ((92, 0, 22, 18), ("next", "fwd5s", "end-of-list"), "next", "Next"),
        ((114, 0, 22, 16), ("open-file", "open-folder", "open-url"), "eject", "Open"),
    )

    def transport(self, i, click=None):
        """Transport button `i`'s looks and what it does; `click` in place of its own (the library's Play)."""
        (x, y, w, h), (plain, shift, ctrl), menu, tip = self.TRANSPORT[i]
        does = {"click": click or plain} | ({"shift": shift, "ctrl": ctrl} if shift else {})
        return self.button("cbuttons", (x, y), (x, y + h), w, h) | does | {"menu": menu, "tip": tip}

    def toggles(self, v, shuffle, repeat, eq, pl):
        e = []
        for at, (sx, w, h, sy), flag, command, menu in (
            (shuffle, (28, 47, 15, 0), "shuffle", "toggle-shuffle", "shuffle"),
            (repeat, (0, 28, 15, 0), "repeat", "toggle-repeat", "repeat"),
            (eq, (0, 23, 12, 61), "eq-window", "toggle-eq-window", None),
            (pl, (23, 23, 12, 61), "playlist-window", "toggle-playlist-window", None),
        ):
            states = ((sx, sy), (sx, sy + h), (sx, sy + 2 * h), (sx, sy + 3 * h)) if sy == 0 else \
                ((sx, sy), (sx + 46, sy), (sx, sy + h), (sx + 46, sy + h))  # fmt: skip
            more = {"menu": menu} if menu else {}
            e += element("toggle", (*at, w, h), v, **self.toggle("shufrep", states, w, h), flag=flag, click=command, **more)
        return e

    def slider_thumb(self, sheet):
        return {k: self.area(sheet, x, 422, 14, 11, offset=[0, 1]) for k, x in (("normal", 15), ("pressed", 0))}

    def volume(self, v, at, **more):
        x, y = at
        place = (x, y, 68, 13) if isinstance(x, int) else (x, y, *more.pop("to"))
        return element("slider", place, v, value="volume", track=self.frames("volume", (0, 0, 68, 13), (0, 15), 28),
                       thumb=self.slider_thumb("volume"), thumb_len=14, **more, cursor="volbal", tip="Volume")  # fmt: skip

    def balance(self, v, at):
        return element("slider", (*at, 38, 13), v, value="balance", track=self.frames("balance", (9, 0, 38, 13), (0, 15), 28, map="from-middle"),
                       thumb=self.slider_thumb("balance"), thumb_len=14, detent=16, cursor="volbal", tip="Balance")  # fmt: skip

    def mono_stereo(self, v):
        """MONO and STEREO, each lit while the track is."""
        e = []
        for (x, w), sx, flag in (((239, 29), 0, "stereo"), ((212, 27), 29, "mono")):
            e += element("image", (x, 41, w, 12), v, normal=self.area("monoster", sx, 12, w, 12), on=self.area("monoster", sx, 0, w, 12), lit=flag)
        return e

    def clutter_bar(self, v, at=22, h=43):
        """The O A I D V buttons; A and D light up while their option is on. The bar's picture is `h` high from
        the sheet's top row and sits at row `at`."""
        e = element("image", (10, at, 8, h), v, normal=self.area("titlebar", 304, 0, 8, h))
        tops, ends = (0, 11, 18, 25, 33), (11, 18, 25, 33, h)
        offsets = (3, 11, 18, 25, 33)
        lit_at = ((304, 47, 8), (312, 55, 7), (320, 62, 7), (328, 69, 8), (336, 77, 7))
        for i, (top, bottom) in enumerate(zip(tops, ends)):
            sx, sy, lh = lit_at[i]
            lit = self.area("titlebar", sx, sy, 8, lh, **({"offset": [0, offsets[i] - top]} if offsets[i] != top else {}))
            place = (10, at + top, 8, bottom - top)
            if i == 0:
                e += element("button", place, v, menu_press="options", tip="Options Menu")
            elif i in (1, 3):
                flag, command, tip = (("always-on-top", "toggle-always-on-top", "Toggle Always-On-Top") if i == 1 else
                                      ("double-size", "toggle-double-size", "Toggle Doublesize Mode"))  # fmt: skip
                e += element("toggle", place, v, pressed=lit, on=lit, on_pressed=lit, flag=flag, click=command, tip=tip)
            elif i == 2:
                e += element("button", place, v, pressed=lit, click="file-info", tip="File Info Box")
            else:
                e += element("button", place, v, pressed=lit, menu_release="vis", tip="Visualization Menu", menu="vis")
        return e

    def status(self, v):
        """Play, pause or stop, and the lamp beside it while playing."""
        pp = lambda sx, w: self.area("playpaus", sx, 0, w, 9)
        e = element("image", (26, 28, 9, 9), v, normal=pp(0, 9), show="playing")
        e += element("image", (24, 28, 3, 9), v, normal=pp(39, 3), show="playing")
        e += element("image", (26, 28, 9, 9), v, normal=pp(9, 9), show="paused")
        e += element("image", (26, 28, 9, 9), v, normal=pp(18, 9), show="stopped")
        return e

    def main_shade_bar(self):
        """The shaded main window: the classic strip, with the clock, the position and the transport's spots."""
        t = "shade_bars.main.element"
        pieces, middle = self.shade_pieces("titlebar", 29, 42, 31)
        e = ["", "[shade_bars.main]", *pieces]
        e += element("image", (self.look.left, 0, middle["normal"]["area"][2], TITLE_H), t, **middle)
        e += element("drag", (0, 0, "end", TITLE_H), t, double="toggle-windowshade")
        e += element("text", (130, 4, 25, 6), t, text="short-time", hide="stopped")
        slot = 17 - self.look.edge
        e += element("slider", (226, 4, slot, 7), t, value="position", track=self.frames("titlebar", (0, 36, slot, 7), (0, 0), 1),
                     thumb={"normal": self.area("titlebar", 20, 36, 3, 7)}, thumb_len=3, live=False, show="seekable",
                     cursor="wsposbar")  # fmt: skip
        for i, (x, w) in enumerate(self.look.shade_transport):
            (_, (plain, shift, ctrl), _, _) = self.TRANSPORT[i]
            e += element("button", (x, 2, w, 10), t, click=plain, **({"shift": shift, "ctrl": ctrl} if shift else {}))
        return e

    # --- the equalizer -----------------------------------------------------------------------------------------

    def eq_window(self):
        v = "window.normal.element"
        e = ["", "[[window]]", 'id = "equalizer"', 'placement = "docked"', 'empty_press = "move"', "wheel_volume = 8"]
        e += ["", "[window.normal]", "size = [275, 116]", 'cursor = "eqnormal"', *self.letters("eq")]
        e += element("image", (0, TITLE_H, 275, 116 - TITLE_H), v, normal=self.area("eqmain", 0, TITLE_H, 275, 116 - TITLE_H))
        e += element("drag", (0, 0, 275, TITLE_H), v, double="toggle-eq-shade", cursor="eqtitle")
        for at, (x, w), flag, command in (((14, 18), (10, 26), "eq-on", "toggle-eq"), ((40, 18), (36, 32), "eq-autoload", "toggle-eq-autoload")):
            states = ((x, 119), (x + 118, 119), (x + 59, 119), (x + 177, 119))
            e += element("toggle", (*at, w, 12), v, **self.toggle("eqmain", states, w, 12), flag=flag, click=command)
        e += element("button", (217, 18, 44, 12), v, **self.button("eqmain", (224, 164), (224, 176), 44, 12), menu_press="eq-presets",
                     menu="eq-presets")  # fmt: skip
        track = self.frames("eqmain", (13, 164, 14, 63), (15, 65), 28, per_row=14, map="falling")
        thumb = {k: self.area("eqmain", 0, y, 11, 11, offset=[1, 0]) for k, y in (("normal", 164), ("pressed", 176))}
        for value, x in [("preamp", 21)] + [(f"eq-band-{i + 1}", 78 + 18 * i) for i in range(10)]:
            e += element("slider", (x, 38, 14, 63), v, value=value, vertical=True, track=track, thumb=thumb, thumb_len=11, reset=31,
                         wheel_step=-2, cursor="eqslid", menu="eq-presets")  # fmt: skip
        e += element("eq-graph", (86, 17, 113, 19), v, ground=self.area("eqmain", 0, 294, 113, 19), line=self.area("eqmain", 115, 294, 1, 19),
                     preamp=self.area("eqmain", 0, 314, 113, 1))  # fmt: skip
        e += ["", "[window.shade]", "size = [275, 14]", 'cursor = "eqnormal"', 'shade_bar = "eq"']
        e += self.shade(12, "toggle-eq-shade", gap=self.gap())
        e += self.close("toggle-eq-window", "eqclose")
        return e

    def eq_shade_bar(self):
        """The shaded equalizer: the classic strip, with the volume and the balance by third."""
        t = "shade_bars.eq.element"
        pieces, middle = self.shade_pieces("eq_ex", 0, 15, 21)
        e = ["", "[shade_bars.eq]", *pieces]
        e += element("image", (self.look.left, 0, middle["normal"]["area"][2], TITLE_H), t, **middle)
        e += element("drag", (0, 0, "end", TITLE_H), t, double="toggle-eq-shade", cursor="eqtitle")
        for value, place, xs, detent in (("volume", (61, 4, 97, 7), (1, 4, 7), 0), ("balance", (164, 4, 42, 7), (11, 14, 17), 4)):
            thirds = [self.area("eq_ex", x, 30, 3, 7) for x in xs]
            e += element("slider", place, t, value=value, thumb_thirds=thirds, thumb_len=3, detent=detent, cursor="volbal")
        return e

    # --- the playlist -------------------------------------------------------------------------------------------

    def pl(self, x, y, w, h):
        return self.area("pledit", x, y, w, h)

    def under_bar(self, v):
        """The playlist frame's top under the title bar: its corners and its tile, by focus."""
        under = lambda x: {"normal": self.pl(x, TITLE_H, 25, 20 - TITLE_H), "inactive": self.pl(x, 21 + TITLE_H, 25, 20 - TITLE_H)}
        e = element("image", (0, TITLE_H, 25, 20), v, **under(0))
        e += element("image", (25, TITLE_H, "end-25", 20), v, **under(127), fill="tile")
        e += element("image", ("end-25", TITLE_H, "end", 20), v, **under(153))
        return e

    def sides(self, v, top, bottom):
        e = element("image", (0, top, 12, bottom), v, normal=self.pl(0, 42, 12, 29), fill="tile")
        e += element("image", ("end-20", top, "end", bottom), v, normal=self.pl(31, 42, 20, 29), fill="tile")
        return e

    def playlist_window(self):
        v = "window.normal.element"
        e = ["", "[[window]]", 'id = "playlist"', 'placement = "docked"', 'empty_press = "nothing"', "wheel_scrolls_list = true"]
        e += ["", "[window.normal]", "size = [275, 116]", "resize_step = [25, 29]", 'cursor = "pnormal"', *self.letters("playlist")]
        e += self.under_bar(v)
        e += self.sides(v, 20, "end-38")
        e += element("image", (125, "end-38", "end-150", "end"), v, normal=self.pl(179, 0, 25, 38), fill="tile")
        e += element("image", (0, "end-38", 125, "end"), v, normal=self.pl(0, 72, 125, 38))
        e += element("image", ("end-225", "end-38", "end-150", "end"), v, normal=self.pl(205, 0, 75, 38), min_width=350)
        e += element("image", ("end-150", "end-38", "end", "end"), v, normal=self.pl(126, 72, 150, 38))
        e += element("drag", (0, 0, "end", 20), v, double="toggle-pl-shade", cursor="ptbar")
        e += element("list", (12, 20, "end-20", "end-38"), v, menu="playlist-row")
        e += element("list-scroll", ("end-15", 20, "end-7", "end-38"), v, thumb=self.button("pledit", (52, 53), (61, 53), 8, 18),
                     cursor="pvscroll")  # fmt: skip
        e += element("text", ("end-143", "end-28", "end-58", "end-22"), v, text="playlist-time")
        e += element("text", ("end-82", "end-14", "end-52", "end-8"), v, text="playlist-clock", hide="stopped")
        e += element("vis", ("end-222", "end-28", "end-150", "end-10"), v, min_width=350)
        e += element("resize", ("end-20", "end-20", "end", "end"), v, cursor="psize")
        e += self.mini_transport(v)
        e += self.playlist_menus(v)
        e += ["", "[window.shade]", "size = [275, 14]", "resize_step = [25, 0]", 'cursor = "pwsnorm"', 'shade_bar = "playlist"']
        # Shade is a pixel further from the end on the shaded strip than on the title, as the classic pictures have
        # it; with `edge` the strip's buttons sit on its ground, and Shade is where the equalizer has it on both
        if self.look.edge:
            e += self.shade(12, "toggle-pl-shade", gap=self.gap(), cursor="pwinbut")
        else:
            e += self.shade(11, "toggle-pl-shade", gap=self.gap(), cursor="pwinbut", hide="shaded")
            e += self.shade(12, "toggle-pl-shade", gap=self.gap(), cursor="pwinbut", show="shaded")
        e += self.close("toggle-playlist-window", "pclose")
        return e

    def mini_transport(self, v, play="play"):
        """The small transport signs in the playlist's bottom right, as spots that click."""
        spots = ((6, 8, "previous"), (14, 8, play), (22, 9, "pause"), (31, 8, "stop"), (39, 8, "next"), (48, 9, "open-file"))
        e = []
        for x, w, command in spots:
            e += element("button", (f"end-{150 - x}", "end-16", f"end-{150 - x - w}", "end-7"), v, click=command)
        return e

    # The ADD, REM, SEL, MISC and LIST menus: where each sits, its items' column on pledit (pressed 23 to the
    # right), each item's row bottom up and what it does, and the bar left of the menu
    MENUS = (
        (14, 0, ((149, {"click": "pl-add-files"}), (130, {"click": "pl-add-folder"}), (111, {"click": "pl-add-url"})), (48, 111, 54)),
        (43, 54, ((168, {"menu_release": "playlist-remove-misc"}), (149, {"click": "pl-remove-selected"}),
                  (130, {"click": "pl-crop-selected"}), (111, {"click": "clear-playlist"})), (100, 111, 72)),
        (72, 104, ((149, {"click": "select-all"}), (130, {"click": "select-none"}), (111, {"click": "invert-selection"})), (150, 111, 54)),
        (101, 154, ((149, {"menu_release": "playlist-misc"}), (130, {"click": "file-info"}), (111, {"menu_release": "playlist-sort"})),
         (200, 111, 54)),
        ("end-44", 204, ((149, {"click": "playlist-open"}), (130, {"click": "playlist-save"}), (111, {"click": "clear-playlist"})),
         (250, 111, 54)),
    )  # fmt: skip

    def playlist_menus(self, v):
        e = []
        for left, sx, items, (bx, by, bh) in self.MENUS:
            entries = [self.button("pledit", (sx, y), (sx + 23, y), 22, 18) | act for y, act in items]
            w = 22 if isinstance(left, str) else 25
            right = f"end-{44 - w}" if isinstance(left, str) else left + w
            bar = self.pl(bx, by, 3, bh) | {"offset": [-3, -(len(items) - 1) * 18]}
            e += element("popup", (left, "end-30", right, "end-12"), v, item=entries, bar=bar)
        return e

    def playlist_shade_bar(self):
        """The shaded playlist: the classic strip's ends and tile, the song's title along it. With `edge` the right
        end is cut before its buttons and moved left by `edge`, and the buttons sit on its ground column."""
        t = "shade_bars.playlist.element"
        if self.look.pl_shade_well:
            return self.playlist_shade_well(t)
        end = lambda x, w: {"normal": self.pl(99 + x, 42, w, 14), "inactive": self.pl(99 + x, 57, w, 14)}
        tile = {"normal": self.pl(72, 57, 25, 14)}
        pieces = {"left": {"normal": self.pl(72, 42, 25, 14)}, "fill": tile, "right": end(0, 50)}
        k = self.look
        if k.edge:
            pieces |= {"right_buttons": end(k.pl_ground, 1), "right": end(50 - k.pl_end, k.pl_end)}
        e = ["", "[shade_bars.playlist]", f"height = {TITLE_H}", *(f"{n} = {toml(p)}" for n, p in pieces.items())]
        if k.edge:
            e += element("image", (f"end-{50 + k.edge}", 0, f"end-{50 + k.edge - k.pl_ground}", TITLE_H), t, **end(0, k.pl_ground))
        e += element("drag", (0, 0, "end", TITLE_H), t, double="toggle-pl-shade")
        e += element("text", (5, 4, "end-55", 10), t, text="title")
        return e

    def playlist_shade_well(self, t):
        """The shaded playlist on the shaded main window's ground, with the title in a well cut from its song
        display that stops short of the buttons, which sit as on every bar."""
        (lx, tx, rx, n), buttons = self.look.pl_shade_well, 22 + self.look.edge
        pieces, _ = self.shade_pieces("titlebar", 29, 42, 0)
        pic = lambda x, w: {"normal": self.area("titlebar", 27 + x, 29, w, TITLE_H), "inactive": self.area("titlebar", 27 + x, 42, w, TITLE_H)}
        e = ["", "[shade_bars.playlist]", *pieces]
        a, b = self.look.left + 1, f"end-{buttons + 3}"
        e += element("image", (a, 0, a + n, TITLE_H), t, **pic(lx, n))
        e += element("image", (a + n, 0, f"end-{buttons + 3 + n}", TITLE_H), t, **pic(tx, 10), fill="tile")
        e += element("image", (f"end-{buttons + 3 + n}", 0, b, TITLE_H), t, **pic(rx, n))
        e += element("drag", (0, 0, "end", TITLE_H), t, double="toggle-pl-shade")
        e += element("text", (a + n + 2, 4, f"end-{buttons + 3 + n + 1}", 10), t, text="title")
        return e

    # --- the plug-in windows' frame ------------------------------------------------------------------------

    def plugin_window(self):
        """The frame of plug-in windows: the shared title bar with the plug-in's name and Close, and round the
        panel only the playlist's outer edges (`plugin_frame`), the grip in the bottom-right corner."""
        v = "window.normal.element"
        e = ["", "[[window]]", 'id = "plugin"', 'placement = "docked"', 'empty_press = "nothing"',
             "", "[window.normal]", "size = [100, 80]", "resize_step = [1, 1]", 'cursor = "pnormal"', 'title_bar = "title"']  # fmt: skip
        left, right, top, bottom = self.look.plugin_frame
        y0, y1 = TITLE_H + top, f"end-{bottom}"
        under = lambda x, w: {"normal": self.pl(x, TITLE_H, w, top), "inactive": self.pl(x, 21 + TITLE_H, w, top)}
        e += element("image", (0, TITLE_H, left, y0), v, **under(0, left))
        e += element("image", (left, TITLE_H, f"end-{right}", y0), v, **under(127, 25), fill="tile")
        e += element("image", (f"end-{right}", TITLE_H, "end", y0), v, **under(178 - right, right))
        e += element("image", (0, y0, left, y1), v, normal=self.pl(0, 42, left, 29), fill="tile")
        e += element("image", (f"end-{right}", y0, "end", y1), v, normal=self.pl(51 - right, 42, right, 29), fill="tile")
        e += element("image", (0, y1, left, "end"), v, normal=self.pl(0, 110 - bottom, left, bottom))
        e += element("image", (left, y1, "end-25", "end"), v, normal=self.pl(179, 38 - bottom, 25, bottom), fill="tile")
        e += element("image", ("end-25", y1, "end", "end"), v, normal=self.pl(251, 110 - bottom, 25, bottom))
        e += element("drag", (0, 0, f"end-{13 + self.look.edge}", TITLE_H), v, cursor="ptbar")
        e += element("content", (left, y0, f"end-{right}", y1), v)
        e += element("resize", ("end-10", "end-10", "end", "end"), v, cursor="psize")
        e += self.close("close-window", "pclose", gap=self.gap())
        return e

    def shade_bars(self):
        return [*self.main_shade_bar(), *self.eq_shade_bar(), *self.playlist_shade_bar()]
