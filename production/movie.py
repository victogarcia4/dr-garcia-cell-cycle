import os
import sys
import json
import time
import subprocess
import imageio_ffmpeg
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageOps
from models import *

os.chdir(Path(__file__).resolve().parent)
sc = json.loads(Path("cache/scenes.json").read_text())
preview = "render" not in sys.argv
W = 960 if preview and "bench" not in sys.argv else 1920
H = W * 9 // 16
fps = 24
gl.init(W, H)

env = environment()


def step(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def drawgroup(group, *args):
    for o in group:
        o.draw(*args)


def atom(p, r, c, g=0):
    if r > 0.001:
        atoms.append([*p, r, *c, g])


def link(a, b, r, c, g=0):
    p = np.array(a)
    q = np.array(b)
    gl.show(cloud(np.linspace(p, q, max(3, int(np.linalg.norm(p - q) * 1.6 / r) + 1)), r, c, g))


palette = [color(h) for h in ("ff9269", "6ce6c4", "c49afe", "ffcd65")]
cyto = color("35779b")
nuclear = color("785795")


def dots(p, r, c, g=0):
    if len(p):
        gl.show(cloud(p, r, c, g))


def shell(t, center, rx, ry, pinch=0, nucleus=False, remain=1):
    # Open the near hemisphere to show internal structures and the cut rim.
    angles = np.linspace(0, 2 * pi * remain, 200)
    a, d = np.meshgrid(angles, np.linspace(0.04, 1.54, 38))
    x = rx * np.cos(a) * np.cos(d)
    factor = 1 - pinch * np.exp(-((x / (rx * 0.24)) ** 2))
    y = ry * np.sin(a) * np.cos(d) * factor
    z = -ry * np.sin(d) * factor
    wav = (
        1
        + 0.018 * np.sin(7 * a + t * 0.42) * np.cos(d) ** 2
        + 0.011 * np.cos(14 * a - t * 0.3) * np.cos(d)
    )
    p = np.stack([x * wav, y * wav, z * wav], -1) + center
    ob = sheet(p, nuclear if nucleus else cyto)
    ob.draw()
    ob.release()
    edge = p[0]
    dots(edge, 0.063 if nucleus else 0.091, color("ccaff8") if nucleus else mint, 0.08)
    dots(edge[::5], 0.094 if nucleus else 0.118, color("bb92ec") if nucleus else blue, 0.14)
    if not nucleus:
        # Granules along the exposed inner membrane.
        dots(p[3:14:3, ::3].reshape(-1, 3), 0.055, color("65b5ba"))


def nucleus(t, x, size, remain=1):
    if remain > 0.03:
        shell(t, [x, 0.03, -0.45], size, size * 0.88, nucleus=True, remain=remain)
        atom([x - 0.21 * size, 0.16 * size, -0.27], 0.31 * size * remain, color("ae729d"))


def pole(center, t, scale=1):
    for j in range(13):
        a = j * 2.4
        d = np.array([0.48 * cos(a), 0.48 * sin(a), 0.18 * cos(3 * a)]) * scale
        link(center, center + d, 0.026 * scale, gold, 0.33)
    for j in [-1, 1]:
        link(
            center + [j * 0.07, -0.15 * scale, 0],
            center + [j * 0.07, 0.15 * scale, 0],
            0.072 * scale,
            gold,
            0.24,
        )


def set_of_four(t, centers, condense=1, copy=1, split=0, spindle=0, poles=4.1, offset=0, scale=1):
    # One colored thread per model chromosome. Sisters have matching colors.
    for j, (x, y) in enumerate(centers):
        for sign in [-1, 1]:
            if sign > 0 and copy <= 0.01:
                continue
            length = copy if sign > 0 else 1
            q = np.linspace(-1, 1, 253)
            angle = 13 * q + 2.2 * j + t * 0.16
            thread = np.stack(
                [
                    0.44 * np.sin(angle) + q * 0.61,
                    0.29 * np.cos(angle * 1.62) + 0.49 * q,
                    0.24 * np.cos(angle * 0.6),
                ],
                1,
            )
            thread[:, 0] += sign * copy * 0.058
            chrom = np.stack(
                [
                    sign * ((0.095 + 0.21 * abs(q)) * (1 - split) + (0.085 - 0.21 * abs(q)) * split),
                    q * (0.43 + 0.04 * (j % 2)),
                    0.071 * np.cos(q * 4 + t * 0.46 + j),
                ],
                1,
            )
            p = (thread * (1 - condense) + chrom * condense) * scale + [x + offset, y, 0.38]
            p = p[: max(2, int(len(p) * length))]
            dots(p, (0.044 + 0.065 * condense) * scale, palette[j], 0.09)
            if condense > 0.35:
                pt = np.array([x + offset + sign * 0.09 * scale, y, 0.42])
                atom(pt, 0.109 * scale, gold, 0.31)
                if spindle > 0.012:
                    polepos = np.array([sign * poles, 0, 0.12])
                    q1 = np.linspace(0, spindle, 75)[:, None]
                    for bend in [-1, 1]:
                        curve = polepos + q1 * (pt - polepos) + np.sin(q1 * pi) * [0, bend * 0.087, 0.14]
                        dots(curve, 0.023, white, 0.33)


def separating(t, dist, spread, loose=0, fibers=1, off=0, poles=4.1):
    for sign in (-1, 1):
        for j in range(4):
            out = sign * (dist + spread * [-0.6, 0.6, 0.6, -0.6][j])
            y = (j - 1.5) * 1.09 * (1 - spread) + spread * [-0.54, -0.54, 0.54, 0.54][j]
            q = np.linspace(-1, 1, 235)
            angle = q * 15 + j * 1.9 + t * 0.27
            w = np.stack(
                [
                    (0.21 - 0.465 * step(dist - 0.12)) * sign * abs(q),
                    q * 0.46,
                    0.09 * np.sin(q * 4 + t * 0.5),
                ],
                1,
            )
            coil = np.stack(
                [
                    0.31 * np.sin(angle) + 0.36 * q,
                    0.21 * np.cos(angle * 1.51) + 0.31 * q,
                    0.17 * np.cos(angle * 2),
                ],
                1,
            )
            p = w * (1 - loose) + coil * loose + [out, y, 0.39]
            dots(p, 0.106 - 0.065 * loose, palette[j], 0.1)
            pt = np.array([out, y, 0.43])
            if fibers > 0.02:
                atom(pt, 0.091 * fibers, gold, 0.3)
                link(pt, pt + fibers * (np.array([sign * poles, 0, 0.12]) - pt), 0.027, white, 0.28)


def cell_frame(k, u, v, line, cue):
    initial = [(-0.78, -0.64), (0.77, -0.64), (0.74, 0.64), (-0.78, 0.64)]
    if k == 0:
        shell(u, [3.22, 0, -0.24], 3.47, 3.22, 0.17 + 0.07 * sin(u * 0.55))
        for sign in [-1, 1]:
            pole(np.array([3.22 + sign * 2.8, 0, 0.15]), u)
        set_of_four(u, [(0, (i - 1.5) * 1.22) for i in range(4)], offset=3.22)
        for sign in [-1, 1]:
            for j in range(4):
                link(
                    np.array([3.22 + sign * 2.8, 0, 0.11]),
                    np.array([3.22 + 0.09 * sign, (j - 1.5) * 1.22, 0.44]),
                    0.021,
                    white,
                    0.28,
                )
    elif k <= 2:
        r = (0.81 + 0.19 * cue(1, -0.6, 1.8)) if k == 1 else 1
        shell(u, [0, 0, -0.37], 4.58 * r, 2.68 * r)
        nucleus(u, 0, 2.13 * r)
        copied = cue(0, 0.08, 0.97) if k == 2 else 0
        set_of_four(u, [(x * r, y * r) for x, y in initial], 0, copied, scale=r)
        for j in range(10 + int(12 * r)):
            a = j * 2.4 + u * 0.028
            p = np.array(
                [
                    r * (3.28 + 0.3 * sin(j)) * cos(a),
                    r * (1.9 + 0.22 * cos(j)) * sin(a),
                    -0.29 + 0.26 * sin(j),
                ]
            )
            for h in range(7):
                atom(
                    p + [0.055 * (h - 3), 0.077 * sin(0.75 * h + j), 0.04 * cos(0.82 * h)], 0.106, coral
                )
        pole(np.array([-2.51 * r, 0.55, 0.1]), u, 0.68)
        if copied > 0.03:
            pole(np.array([-2.27, -0.46, 0.1]), u, copied * 0.68)
    elif k in (3, 4):
        shell(u, [0, 0, -0.37], 4.6, 2.71)
        c = cue(0, -0.17, 0.96) if k == 3 else 1
        travel = cue(2, -0.68, 0.6) if k == 3 else 1
        align = 0 if k == 3 else cue(0, -0.12, 0.78)
        ends = 3.92
        nucleus(u, 0, 2.15, 1 - cue(2, 0.25, 0.96) if k == 3 else 0)
        for sign in [-1, 1]:
            pole(
                np.array([-2.5 * (1 - travel) + sign * ends * travel, sign * (1 - travel) * 0.48, 0.12]),
                u,
                0.85,
            )
        stagger = [(-0.88, -1.18), (0.73, -0.41), (-0.76, 0.49), (0.9, 1.22)]
        centers = [
            ((1 - align) * x, (1 - align) * y + align * (j - 1.5) * 1.12)
            for j, (x, y) in enumerate(stagger)
        ]
        set_of_four(u, centers, c, 1, 0, cue(3, 0.03, 0.93) if k == 3 else 1, ends)
    elif k in (5, 6):
        travel = cue(0, 0.19, 3.3) if k == 5 else 1
        spread = cue(2, 0.4, 1.6) if k == 5 else 1
        dist = 0.12 + 2.77 * travel
        pinch = 0.26 * cue(3, -0.14, 0.93) if k == 5 else 0.26 + 0.46 * v
        rim = 0 if k == 5 else cue(1, -0.14, 0.88)
        loose = 0 if k == 5 else cue(2, -0.12, 0.92)
        ends = 3.92 + 0.77 * travel
        shell(u, [0, 0, -0.37], 4.6 + 1.02 * travel, 2.71 - 0.18 * travel, pinch)
        for sign in [-1, 1]:
            if rim < 0.97:
                pole(np.array([sign * ends, 0, 0.12]), u, 0.8 * (1 - rim))
            nucleus(u, sign * dist, 1.56, rim)
        separating(u, dist, spread, loose, 1 - rim, poles=ends)
        if pinch > 0.02:
            a = np.linspace(0, 2 * pi, 148)
            dots(
                np.column_stack(
                    [
                        0.057 * np.sin(a * 3),
                        2.47 * (1 - pinch) * np.sin(a),
                        -0.31 + 2.47 * (1 - pinch) * np.cos(a),
                    ]
                ),
                0.066,
                gold,
                0.3,
            )
    elif k == 7:
        pinch = 0.72 + 0.26 * cue(0, 0.15, 1.9)
        apart = cue(2, 0.02, 0.7)
        dist = 2.89 + 0.64 * apart
        if apart < 0.02:
            shell(u, [0, 0, -0.37], 5.62, 2.53, pinch)
            a = np.linspace(0, 2 * pi, 120)
            dots(
                np.column_stack(
                    [
                        0.06 * np.sin(a * 4),
                        2.5 * (1 - pinch) * np.sin(a),
                        -0.28 + 2.5 * (1 - pinch) * np.cos(a),
                    ]
                ),
                0.066,
                gold,
                0.4,
            )
        for sign in [-1, 1]:
            if apart >= 0.02:
                shell(u, [sign * dist, 0, -0.37], 2.73 - 0.26 * apart, 2.24 + 0.1 * apart)
            nucleus(u, sign * dist, 1.56)
        separating(u, dist, 1, 1, 0)


coral = color("e67f57")


def frame(t):
    global atoms
    atoms = []
    k = next((i for i, c in enumerate(sc) if t < c["end"]), 8)
    c = sc[min(k, 7)]
    u = t - c["start"]
    v = u / (c["end"] - c["start"])
    line = sum(t >= l[0] for l in c["lines"][1:])

    def cue(i, a=0, b=1):
        x, y, _ = c["lines"][i]
        return step(((t - x) / (y - x) - a) / (b - a))

    gl.begin()
    dark = 0
    if k < 8:
        drift(t)
        drawgroup(
            env,
            (0.4 * sin(t * 0.25), 0.38 * cos(t * 0.28), 0),
            1,
            gl.rot(0.08 * sin(t * 0.18), 0.07 * cos(t * 0.25)),
        )
    dark = 0.95 if k == 0 else 0
    if k < 8:
        cell_frame(k, u, v, line, cue)
    gl.show(atoms)
    label(k, line)
    fade = (
        step(min(u, c["end"] - t) / 0.35) if k < 8 else step(min(t - c["end"], c["end"] + 4 - t) / 0.48)
    )
    return gl.end(0.25, 0.65, fade, dark)


last = None


def label(k, line):
    global last
    if last == (k, line):
        return
    last = k, line
    im = Image.new("RGBA", (1920, 1080))
    d = ImageDraw.Draw(im)

    def txt(x, y, s, size=46, col="#ffffff", bold=True, anchor="lm"):
        f = ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size)
        d.text(
            (x + 2, y + 3),
            s,
            font=f,
            fill="#071827",
            anchor=anchor,
            stroke_width=3,
            stroke_fill="#071827",
        )
        d.text((x, y), s, font=f, fill=col, anchor=anchor)

    def tag(x, y, s, col="#ffffff", size=34):
        f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size)
        width = d.textlength(s, font=f) + 44
        d.rounded_rectangle((x - width / 2, y - 33, x + width / 2, y + 33), 14, "#071827ed")
        txt(x, y - 2, s, size, col, True, "mm")

    teal = "#83f6de"
    tan = "#ffd288"
    if k == 8:
        im.paste("#05233e", (0, 0, 1920, 1080))
        logo = Image.open("../app/assets/lsc-north-harris.png").convert("RGBA")
        logo.thumbnail((290, 220))
        d.rectangle(
            (960 - logo.width // 2 - 52, 108, 960 + logo.width // 2 + 52, 212 + logo.height), "white"
        )
        im.alpha_composite(logo, (960 - logo.width // 2, 160))
        pic = ImageOps.fit(
            Image.open("../app/assets/author-victor-garcia.png").convert("RGB"),
            (161, 161),
            centering=(0.5, 0.25),
        )
        mask = Image.new("L", pic.size)
        ImageDraw.Draw(mask).ellipse((0, 0, 160, 160), 255)
        d.ellipse((389, 527, 561, 699), "#C7EAFB")
        im.paste(pic, (395, 533), mask)
        txt(590, 498, "CREATED BY", 30, tan)
        txt(590, 574, "Dr. Victor Garcia Martinez, MSN-FNP, RN", 50)
        txt(590, 651, "Associate Professor", 41, teal, False)
        txt(590, 710, "Lone Star College-North Harris", 41, "white", False)
        txt(
            960,
            926,
            "Narration   /   Kokoro · af_heart       •       Original 3D teaching models",
            31,
            "#C7EAFB",
            False,
            "mm",
        )
    elif k == 0:
        d.rectangle((108, 329, 196, 336), teal)
        txt(108, 391, "CHAPTER 03   /   CELLS", 34, teal)
        txt(102, 511, "The cell cycle", 99)
        txt(108, 633, "From one cell to two", 48, tan, False)
    else:
        txt(84, 77, f"0{k + 1}   /   " + sc[k]["loc"].upper(), 30, teal)
        txt(80, 148, sc[k]["title"], 61)
        tag(
            960,
            866,
            [
                [],
                [
                    "Interphase   •   G1, S and G2",
                    "G1   •   growth and normal cell functions",
                    "Chromatin inside the nucleus",
                    "Some cells leave the cycle and enter G0",
                ],
                [
                    "S phase   •   DNA replication",
                    "4 duplicated chromosomes   •   8 chromatids",
                    "G2   •   preparation for mitosis",
                    "A checkpoint can delay entry into mitosis",
                ],
                [
                    "Chromatin condenses",
                    "Two sister chromatids per chromosome",
                    "Spindle poles move apart   •   nuclear envelope breaks down",
                    "Spindle fibers attach to kinetochores",
                ],
                [
                    "Chromosomes align at the metaphase plate",
                    "Sister kinetochores connect to opposite poles",
                    "The spindle checkpoint monitors attachment",
                    "Correct attachments allow separation",
                ],
                [
                    "Sister chromatids separate",
                    "Each former chromatid is now a chromosome",
                    "Four chromosomes move toward each pole",
                    "Cytokinesis begins in late anaphase",
                ],
                [
                    "Two complete sets of chromosomes",
                    "Nuclear envelopes form as the spindle disassembles",
                    "Chromosomes decondense   •   nucleoli return",
                    "Two nuclei still share cytoplasm",
                ],
                [
                    "An actin–myosin ring contracts",
                    "The cleavage furrow deepens",
                    "Two daughter cells   •   four chromosomes each",
                    "Copy DNA   →   separate chromosomes   →   divide cytoplasm",
                ],
            ][k][line],
            tan,
            36,
        )
        tag(1577, 103, "Model   /   4 starting chromosomes", size=27)
        if k == 1:
            tag(1622, 474, "G1", teal, 43)
        if k == 2:
            tag(1622, 474, "S" if line < 2 else "G2", tan, 44)
        if k == 3 and line > 1:
            tag(960, 753, "Spindle poles", teal)
        if k == 4:
            tag(960, 224, "Midline", teal)
            if line > 0:
                tag(328, 379, "Spindle pole", tan)
        if k == 5 and line >= 2:
            tag(422, 308, "←   4", tan, 38)
            tag(1498, 308, "4   →", tan, 38)
        if k == 6:
            tag(960, 264, "Two nuclei", teal)
        if k == 7:
            if line < 2:
                tag(960, 327, "Cleavage furrow", tan)
            else:
                tag(536, 769, "Daughter cell", teal)
                tag(1384, 769, "Daughter cell", teal)
    if W != 1920:
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    gl.overlay.write(im.tobytes())


def still(t):
    im = (
        Image.frombytes("RGBA", (W, H), frame(t))
        .transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        .convert("RGB")
    )
    im.save(f"cache/test{t}.jpg", quality=92)


if __name__ == "__main__":
    start = time.time()
    if preview:
        for i, c in enumerate(sc):
            for j, (a, b, _) in enumerate(c["lines"]):
                still(round(a + 0.72 * (b - a), 2))
        still(round(sc[-1]["end"] + 2, 2))
        if "bench" in sys.argv:
            for j in range(90):
                frame([2, 19, 99][j // 30] + (j % 30) / 24)
        print(time.time() - start)
    else:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        total = round((sc[-1]["end"] + 4) * fps)
        pipe = subprocess.Popen(
            [
                exe,
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgba",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-vf",
                "vflip,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "16",
                "-threads",
                "5",
                "cache/clean.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(total):
            pipe.stdin.write(frame(i / fps))
            if i % 96 == 0:
                print(i, total, round(time.time() - start, 1), flush=True)
        pipe.stdin.close()
        assert pipe.wait() == 0
