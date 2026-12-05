"""Cuts the pieces a skin.toml names out of drawings in the classic sheet layout, into the skin's own files.

The generator draws on sheets in the classic layout (main, cbuttons, titlebar...) and writes them to a folder
outside the skin; skin.toml names areas of them. `cut` lays every named area out once in the file it belongs to
(controls/transport.svg, main.svg...), copies there the shapes of its sheet that reach into the area, clipped
to it, and rewrites skin.toml to name the new places. Nothing of a sheet that no element shows stays in the skin.

A slider's track (`first`, `step`, `count`) is one piece: all its frames, as they lie on the sheet.

The same file is in every skin made from classic sheets (Classified, D11, Purple Glow); change all three.
"""
import copy
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)
GAP = 2  # between pieces, so that none bleeds into the next at any scale
REACH = 2  # how far past its box a shape may draw (strokes, blur), in sheet units
REF = re.compile(r"url\(#([^)]+)\)")
PICTURE = re.compile(r'\{ file = "([^"]+)", (area|first) = \[([^\]]+)\]([^}]*)\}')


def local(tag):
    return tag.rsplit("}", 1)[-1]


# --- a sheet: its shapes and where each one draws -----------------------------------------------------------


class Sheet:
    def __init__(self, name, path):
        self.name = name
        root = ET.parse(path).getroot()
        self.w, self.h = float(root.get("width")), float(root.get("height"))
        # where the picture's own coordinates start: a picture may be drawn in a sheet's coordinates, from its place there
        self.vx, self.vy = (float(v) for v in (root.get("viewBox") or "0 0").split()[:2])
        self._prefix_ids(root)
        self.defs = {}  # id: element, from <defs> anywhere at the top
        self.shapes = []  # (element, box), in drawing order
        for el in list(root):
            if local(el.tag) == "defs":
                for d in el:
                    self.defs[d.get("id")] = d
            elif local(el.tag) in ("title", "desc", "metadata", "style"):
                continue
            else:
                self.shapes.append([el, None])
        self._measure(root)

    def _prefix_ids(self, root):
        """Gives every id the sheet's name in front, so that two sheets' ids do not meet in one file."""
        p = f"{self.name}-"
        for el in root.iter():
            if el.get("id"):
                el.set("id", p + el.get("id"))
            for k, v in el.attrib.items():
                if k in ("href", f"{{{XLINK}}}href") and v.startswith("#"):
                    el.set(k, "#" + p + v[1:])
                elif "url(#" in v:
                    el.set(k, REF.sub(lambda m: f"url(#{p}{m.group(1)})", v))

    def _measure(self, root):
        """Every top shape's box, as Inkscape draws it (transforms, strokes and uses included)."""
        for i, (el, _) in enumerate(self.shapes):
            if not el.get("id"):
                el.set("id", f"{self.name}-q{i}")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.svg")
            ET.ElementTree(root).write(path, encoding="unicode")
            out = subprocess.run(["inkscape", "--query-all", path], capture_output=True, text=True, check=True).stdout
        boxes = {}
        for line in out.splitlines():
            parts = line.split(",")
            if len(parts) == 5:
                boxes[parts[0]] = tuple(float(v) for v in parts[1:])
        for shape in self.shapes:
            shape[1] = boxes.get(shape[0].get("id"))
        for el, _ in self.shapes:
            if el.get("id", "").startswith(f"{self.name}-q"):
                del el.attrib["id"]

    def reaching(self, area):
        """The sheet's shapes that draw into `area` (x, y, w, h, from the picture's top left), big paths cut down to
        their parts that do."""
        out = []
        for el, box in self.shapes:
            if box is None:
                out.append(el)  # not measured (empty group...): keep, clipping hides what lies outside
            elif meets(grow(box, REACH + (6 if el.get("filter") else 0)), area):
                own = (area[0] + self.vx, area[1] + self.vy, area[2], area[3])  # the area in the shapes' coordinates
                out.append(only_near(el, own) if local(el.tag) == "path" and not inside(box, area) else el)
        return [e for e in out if e is not None]

    def used_defs(self, shapes):
        """The defs the shapes name, and the defs those name, in the sheet's order."""
        want, todo = set(), [s for s in shapes]
        while todo:
            el = todo.pop()
            for sub in el.iter():
                for k, v in sub.attrib.items():
                    ids = REF.findall(v) + ([v[1:]] if k in ("href", f"{{{XLINK}}}href") and v.startswith("#") else [])
                    for i in ids:
                        if i in self.defs and i not in want:
                            want.add(i)
                            todo.append(self.defs[i])
        return [d for i, d in self.defs.items() if i in want]


def grow(box, by):
    x, y, w, h = box
    return (x - by, y - by, w + 2 * by, h + 2 * by)


def meets(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def inside(a, b):
    """Whether area `a` lies within area `b` (x, y, w, h)."""
    return b[0] <= a[0] and b[1] <= a[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3]


# --- a path's parts near an area ------------------------------------------------------------------------------

TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def subpaths(d):
    """The path's subpaths, each as (its text starting with an absolute M, a box holding all its points), or
    None when the path cannot be split safely."""
    tokens = TOKEN.findall(d)
    parts, cur, start, i, cmd = [], (0.0, 0.0), (0.0, 0.0), 0, None
    text, points = None, []
    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            cmd, i = t, i + 1
            if cmd in "Zz":
                text.append(cmd)
                cur = start
                continue
        elif cmd is None or cmd in "Zz":
            return None  # numbers with no command, or a drawing on from a closed subpath without a move
        n = ARGS[cmd.upper()]
        args = [float(v) for v in tokens[i : i + n]]
        if len(args) < n:
            return None
        i += n
        rel = cmd.islower()
        ox, oy = cur if rel else (0.0, 0.0)
        if cmd in "Mm":
            if text is not None:
                parts.append((text, points))
            cur = start = (ox + args[0], oy + args[1])
            text, points = [f"M{cur[0]:g} {cur[1]:g}"], [cur]
            cmd = "l" if rel else "L"  # further pairs after a move are lines
            continue
        up = cmd.upper()
        if up == "H":
            cur = (ox + args[0] if rel else args[0], cur[1])
            pts = [cur]
        elif up == "V":
            cur = (cur[0], oy + args[0] if rel else args[0])
            pts = [cur]
        elif up == "A":
            end = (ox + args[5], oy + args[6])
            r = max(abs(args[0]), abs(args[1]))
            pts = [(cur[0] - 2 * r, cur[1] - 2 * r), (cur[0] + 2 * r, cur[1] + 2 * r), end]
            cur = end
        else:
            pts = [(ox + args[k], oy + args[k + 1]) for k in range(0, n, 2)]
            cur = pts[-1]
        text.append(cmd + " ".join(f"{a:g}" for a in args))
        points += pts
    if text is not None:
        parts.append((text, points))
    out = []
    for text, pts in parts:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append(("".join(text), (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))))
    return out


def only_near(el, area):
    """A path with only the subpaths that come near `area`. A hole is dropped only with what it is a hole in, or
    where it lies wholly outside the area, which the clip hides anyway. A path drawn through a transform stays whole."""
    if el.get("transform"):
        return el
    parts = subpaths(el.get("d", ""))
    if parts is None:
        return el
    stroke = float(el.get("stroke-width", "1")) if el.get("stroke") not in (None, "none") else 0
    keep = [text for text, box in parts if meets(grow(box, REACH + stroke), area)]
    if not keep:
        return None
    out = copy.deepcopy(el)
    out.set("d", "".join(keep))
    return out


# --- the skin's files: where each piece goes ------------------------------------------------------------------


def classic_home(sheet, area):
    """The file a piece of a classic sheet goes to: each control in its own under controls/, the title bar's
    pieces, names and buttons under title/, the rest in the file of the window that shows it."""
    x, y, w, h = area
    simple = {"cbuttons": "controls/transport.svg", "shufrep": "controls/toggles.svg", "volume": "controls/volume.svg",
              "balance": "controls/balance.svg", "posbar": "controls/position.svg", "eq_ex": "equalizer.svg",
              "main": "main.svg", "monoster": "main.svg", "playpaus": "main.svg"}  # fmt: skip
    if sheet in simple:
        return simple[sheet]
    if sheet == "eqmain":
        if 119 <= y < 131 or (x >= 224 and 164 <= y < 188):
            return "controls/eq-buttons.svg"
        if 164 <= y < 294:
            return "controls/eq-slider.svg"
        return "title/names.svg" if 134 <= y < 164 else "equalizer.svg"
    if sheet == "titlebar":
        if x < 27 and not 36 <= y < 43:  # the title buttons; the shaded position bar is between them
            return "title/buttons.svg"
        if 27 <= x < 302 and y < 29:  # the title strip: a slice of it for the bar, or the main window's name plate
            return "title/names.svg" if w >= 8 else "title/bar.svg"
        return "main.svg"
    if sheet == "pledit":
        return "title/names.svg" if h == 14 and (y == 0 or y == 21) and 26 <= x < 126 else "playlist.svg"
    raise ValueError(f"no file for a piece of {sheet}")


class Piece:
    def __init__(self, sheet, area):
        self.sheet, self.area = sheet, area  # area: x, y, w, h on the sheet
        self.file, self.at = None, None  # the file it went to and its place there
        self.users = []  # what names it, for the comment over it


class Cutter:
    """`sheets`: {path as skin.toml names it: (sheet name, file on disk)}; `home(sheet, area)` gives the file in
    the skin that a piece of that sheet belongs to."""

    def __init__(self, sheets, home):
        self.paths = sheets
        self.home = home
        self.loaded = {}

    def sheet(self, name, path):
        if name not in self.loaded:
            self.loaded[name] = Sheet(name, path)
        return self.loaded[name]

    def cut(self, toml_text, out):
        """Writes the pieces skin.toml names into the skin at `out` and returns skin.toml naming them there."""
        refs = []  # (match, piece, offset of the named area in the piece)
        pieces = {}
        for m in PICTURE.finditer(toml_text):
            path, kind, nums, rest = m.groups()
            if path not in self.paths:
                continue
            name, _ = self.paths[path]
            a = [float(v) for v in nums.split(",")]
            area = tuple(a) if kind == "area" else track_block(a, rest)
            key = (name, area)
            pieces.setdefault(key, Piece(name, area))
            pieces[key].users.append(user(toml_text, m.start()))
            refs.append((m, key))
        self._place(pieces)
        for name, text in self._files(pieces).items():
            path = os.path.join(out, name)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return self._rewrite(toml_text, refs, pieces)

    def _place(self, pieces):
        """Lays each file's pieces out in rows, biggest first; a piece inside another of its sheet is taken from
        there."""
        by_file = {}
        for p in pieces.values():
            p.file = self.home(p.sheet, p.area)
            by_file.setdefault(p.file, []).append(p)
        self.sizes = {}
        for file, ps in by_file.items():
            ps.sort(key=lambda p: (-p.area[2] * p.area[3], p.area[1], p.area[0]))
            whole = []
            for p in ps:
                host = next((q for q in whole if q.sheet == p.sheet and inside(p.area, q.area)), None)
                if host:
                    p.host = host
                else:
                    p.host = None
                    whole.append(p)
            width = max(max(p.area[2] for p in whole), 280)
            x = y = row_h = 0
            for p in sorted(whole, key=lambda p: (-p.area[3], -p.area[2], p.sheet, p.area[1], p.area[0])):
                w, h = p.area[2], p.area[3]
                if x and x + w > width:
                    x, y, row_h = 0, y + row_h + GAP, 0
                p.at = (x, y)
                x += w + GAP
                row_h = max(row_h, h)
            self.sizes[file] = (width, y + row_h)
            for p in ps:
                if p.host:
                    h = p.host
                    p.at = (h.at[0] + p.area[0] - h.area[0], h.at[1] + p.area[1] - h.area[1])

    def _files(self, pieces):
        files = {}
        for file, (w, h) in self.sizes.items():
            whole = [p for p in pieces.values() if p.file == file and not p.host]
            whole.sort(key=lambda p: (p.at[1], p.at[0]))
            defs, body = [], []
            seen = set()
            for i, p in enumerate(whole):
                sheet = self.sheet(p.sheet, self._disk(p.sheet))
                shapes = sheet.reaching(p.area)
                for d in sheet.used_defs(shapes):
                    if d.get("id") not in seen:
                        seen.add(d.get("id"))
                        defs.append(d)
                x, y, pw, ph = p.area
                nx, ny = p.at
                clip = f"{file.replace('/', '-').removesuffix('.svg')}-c{i}"
                defs.append(ET.fromstring(f'<clipPath xmlns="{SVG}" id="{clip}"><rect x="{nx:g}" y="{ny:g}" width="{pw:g}" '
                                          f'height="{ph:g}"/></clipPath>'))  # fmt: skip
                g = ET.Element(f"{{{SVG}}}g", {"clip-path": f"url(#{clip})"})
                dx, dy = nx - x - sheet.vx, ny - y - sheet.vy
                inner = ET.SubElement(g, f"{{{SVG}}}g", {"transform": f"translate({dx:g} {dy:g})"})
                inner.extend(copy.deepcopy(s) for s in shapes)
                users = [u for q in pieces.values() if q is p or q.host is p for u in q.users]
                body.append(("; ".join(dict.fromkeys(users)), g))
            files[file] = document(w, h, defs, body)
        return files

    def _disk(self, name):
        return next(disk for n, disk in self.paths.values() if n == name)

    def _rewrite(self, text, refs, pieces):
        out, last = [], 0
        for m, key in refs:
            p = pieces[key]
            path, kind, nums, rest = m.groups()
            a = [float(v) for v in nums.split(",")]
            ox, oy = p.at[0] - p.area[0], p.at[1] - p.area[1]
            moved = ", ".join(f"{v:g}" for v in [a[0] + ox, a[1] + oy, a[2], a[3]])
            out += [text[last : m.start()], f'{{ file = "{p.file}", {kind} = [{moved}]{rest}}}']
            last = m.end()
        out.append(text[last:])
        return "".join(out)


def user(text, at):
    """What names the picture at `at` in skin.toml: the table, the element's type and what it does, and the key."""
    head = text.rfind("\n[", 0, at)
    table = text[head + 1 : text.index("\n", head + 1)].strip("[]")
    nxt = text.find("\n[", at)
    block = text[head : nxt if nxt >= 0 else len(text)]
    line = text[text.rfind("\n", 0, at) + 1 : at]
    key = line.split(" = ", 1)[0].strip() if " = " in line else ""
    fields = dict(re.findall(r'^(type|value|click|flag|text|menu_press|press|lit|show) = "([^"]+)"', block, re.M))
    what = " ".join(v for k, v in fields.items() if k != "show")
    where = table.removeprefix("window.").removesuffix(".element")
    if where in ("normal", "shade", "bar", "bar_button"):
        win = re.findall(r'^id = "([^"]+)"', text[:at], re.M)
        where = f"{win[-1]} {where}" if win else where
    return " ".join(x for x in (where, what, key) if x)


def track_block(first, rest):
    """The area all of a track's frames cover on its sheet."""
    nums = lambda key: [float(v) for v in re.search(key + r" = \[([^\]]+)\]", rest).group(1).split(",")]
    count = int(re.search(r"count = (\d+)", rest).group(1))
    per_row = re.search(r"per_row = (\d+)", rest)
    per_row = int(per_row.group(1)) if per_row else count
    sx, sy = nums("step")
    x, y, w, h = first
    cols, rows = min(count, per_row), -(-count // per_row)
    if per_row == count:  # one run of frames along the step
        last_x, last_y = x + sx * (count - 1), y + sy * (count - 1)
    else:
        last_x, last_y = x + sx * (cols - 1), y + sy * (rows - 1)
    x0, y0 = min(x, last_x), min(y, last_y)
    return (x0, y0, max(x, last_x) + w - x0, max(y, last_y) + h - y0)


def document(w, h, defs, body):
    lines = [f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}">']
    if defs:
        lines.append("<defs>")
        lines += [ET.tostring(d, encoding="unicode") for d in defs]
        lines.append("</defs>")
    for note, g in body:
        lines.append(f"<!-- {note} -->")
        lines.append(ET.tostring(g, encoding="unicode"))
    lines.append("</svg>")
    text = "\n".join(lines) + "\n"
    return text.replace(f' xmlns="{SVG}"', "").replace(f'<svg xmlns:xlink="{XLINK}"', f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}"', 1)
