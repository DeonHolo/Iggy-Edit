"""Solstice, an original mechanical mobile. All layers and audio are built locally."""

import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw
from scipy.io import wavfile

TAU = math.tau
W, H = 1080, 1920
GOLD = "#ffc788"
DARK = "#0a1a2c"
IVORY = "#ffecc9"
BRONZE = "#a8683f"


def disc(p, r):
    x, y = p
    return (x - r, y - r, x + r, y + r)


def polar(p, r, a):
    return (p[0] + r * math.cos(a), p[1] + r * math.sin(a))


def star(draw, center, r, col, n=4):
    draw.polygon(
        [
            polar(center, r if i % 2 == 0 else r * 0.235, i * math.pi / n)
            for i in range(2 * n)
        ],
        col,
    )


def gear(draw, center, count, radius):
    # Six pixels of clearance between neighboring wheels at the pitch circle.
    for i in range(count):
        draw.polygon(
            [
                polar(center, radius + add, TAU * (i + f) / count)
                for f, add in [(-0.33, -11), (-0.19, 10), (0.19, 10), (0.33, -11)]
            ],
            GOLD,
        )
    draw.ellipse(disc(center, radius - 9), fill=BRONZE, outline=GOLD, width=5)
    draw.ellipse(disc(center, radius - 22), fill=(0, 0, 0, 0), outline=GOLD, width=3)
    for i in range(6):
        end = polar(center, radius - 15, TAU * i / 6)
        draw.line((center, end), BRONZE, 16)
        draw.line((center, end), GOLD, 7)
    for i, r in enumerate([44, 32, 16, 7]):
        draw.ellipse(
            disc(center, r), fill=[DARK, BRONZE, DARK, IVORY][i], outline=GOLD, width=3
        )


def music(folder):
    rate = 48000
    t = np.arange(rate * 6) / rate
    rng = np.random.default_rng(64)
    bus = np.zeros((len(t), 2))
    # Circular mixing carries the last chime's decay through frame zero.
    for j, hz in enumerate([293.665, 440, 587.33, 659.255, 440, 329.63]):
        age = (t - j - 0.024) % 6.0
        bell = sum(
            np.cos(TAU * hz * ratio * age) * np.exp(-age * decay) * v
            for ratio, decay, v in [
                (1, 2, 0.19),
                (2.01, 3, 0.073),
                (3.07, 5, 0.054),
                (5.6, 15, 0.04),
            ]
        )
        tone = (1.0 - np.exp(-age * 370)) * bell * np.clip(6 - age, 0, 1)
        tick = rng.normal(size=len(t)) * np.exp(-age * 160) * 0.056
        tone += tick + 0.1 * np.exp(-age * 37) * np.sin(TAU * 98 * age)
        bus += np.column_stack([tone, np.roll(tone, 241)])[:, :: 1 if j % 2 else -1]
    for i in range(2):
        for delay, amount in [(0.138, 0.19), (0.361, 0.10), (0.58, 0.064)]:
            bus[:, i] += amount * np.roll(bus[:, i], round(delay * rate) + i * 221)
    wavfile.write(
        folder / "bells.wav", rate, (bus / np.abs(bus).max() * 24576).astype("<i2")
    )


def build(folder):
    if folder.exists():
        raise FileExistsError("Use a fresh name for the example")
    folder.mkdir(parents=True)
    rng = random.Random(749)
    layers = []

    def blank(w=W, h=H):
        return Image.new("RGBA", (w, h))

    def save(name, img, origin=(0, 0), **attrs):
        file = name + ".png"
        img.save(folder / file)
        layers.append(dict(id=name, media=file, rect=[*origin, *img.size], **attrs))

    sky = blank(1680, 2560)
    y, x = np.ogrid[: sky.height, : sky.width]
    horizon = np.exp(-(((y - 1540) / 455) ** 2) - ((x - 820) / 1020) ** 2)
    glow = np.exp(-(((y - 1300) / 525) ** 2) - ((x - 840) / 420) ** 2)
    noise = np.random.default_rng(28).normal(0, 2.2, (sky.height, sky.width))
    rgb = np.stack(
        [
            v + horizon * h + glow * g + noise
            for v, h, g in [(7, 24, 28), (17, 73, 35), (35, 85, 17)]
        ],
        axis=2,
    )
    sky = Image.fromarray(np.clip(rgb, 0, 255).astype("u1")).convert("RGBA")
    d = ImageDraw.Draw(sky)
    for i in range(790):
        p = (rng.randrange(sky.width), rng.randrange(1830))
        if i % 23 == 0:
            star(d, p, rng.randint(4, 10), IVORY)
        else:
            d.ellipse(
                disc(p, rng.choice([0.6, 1, 1, 2])),
                rng.choice(["#6993a5", "#528693", IVORY]),
            )
    save("twilight", sky, (-300, -320), z=-440)

    # Thin engraved circles behind the pendulum.
    dial = blank(1560, 2320)
    d = ImageDraw.Draw(dial)
    center = (780, 1140)
    for r, line, c in [
        (740, 2, "#588292"),
        (692, 1, GOLD),
        (664, 2, "#719ca2"),
        (586, 4, "#659094"),
        (574, 1, IVORY),
        (466, 1, "#6b9ca2"),
    ]:
        d.ellipse(disc(center, r), outline=c, width=line)
    for i in range(120):
        a = i * TAU / 120
        d.line(
            [polar(center, 669, a), polar(center, 637 if i % 5 == 0 else 655, a)],
            GOLD,
            3 if i % 5 == 0 else 1,
        )
        if i % 10 == 0:
            star(d, polar(center, 611, a), 13, GOLD)
    for a in [0, 0.5, 1, 1.5]:
        d.ellipse(disc(polar(center, 466, a * math.pi), 9), fill=IVORY)
    save(
        "dial",
        dial,
        (-240, -200),
        pivot=[540, 940],
        z=-220,
        angle=[[0, 0], [6, 90]],
        ease="linear",
    )

    for i, (base, colour, edge, z) in enumerate(
        [
            (1310, "#477c8b", "#84a8a8", -160),
            (1480, "#254e62", "#5f8891", -72),
            (1620, "#153348", "#32657a", 70),
        ]
    ):
        ridge = blank(1760, 1200)
        d = ImageDraw.Draw(ridge)
        pts = []
        for k in range(18):
            x = k * 106
            y = 490 - abs(x - 880) * 0.32 + rng.randrange(-125, 80)
            pts.append((x, y))
        d.polygon(pts + [(1800, 1200), (0, 1200)], colour)
        for j, (px, py) in enumerate(pts[1:-1], 1):
            if py < pts[j - 1][1] and py < pts[j + 1][1]:
                d.polygon(
                    [
                        (px, py),
                        pts[j - 1],
                        (px - 47, py + 94),
                        (px - 22, py + 51),
                        (px - 36, py + 145),
                    ],
                    edge,
                )
        d.line(pts, edge, 3)
        save("ridge" + str(i), ridge, (-340, base - 490), z=z)
    swing = [[i, -14.5 if i % 2 == 0 else 14.5] for i in range(7)]
    # Fixed axle. Its hanging weight follows the arm in the same coordinates.
    arm = blank(108, 972)
    d = ImageDraw.Draw(arm)
    d.polygon(
        [(54, 15), (92, 135), (68, 865), (54, 947), (40, 865), (16, 135)],
        DARK,
        outline=GOLD,
        width=5,
    )
    d.line([(54, 34), (54, 935)], BRONZE, 6)
    for y0 in [190, 486, 813]:
        d.ellipse(disc((54, y0), 31), fill=BRONZE, outline=IVORY, width=3)
        d.ellipse(disc((54, y0), 21), fill=DARK, outline=GOLD, width=3)
        star(d, (54, y0), 16, IVORY)
    save("arm", arm, (486, 306), pivot=[540, 360], angle=swing, z=84)

    # A flexible hanging ribbon. The final jewel follows the second hinge.
    ribbon = blank(88, 373)
    d = ImageDraw.Draw(ribbon)
    d.polygon(
        [(38, 0), (50, 0), (64, 340), (44, 363), (24, 340)],
        "#b73e2a",
        outline=GOLD,
        width=4,
    )
    d.line([(44, 3), (44, 344)], GOLD, 4)

    def keys(m, phase):
        return [
            [j / 10, round(m * math.cos(j * math.pi / 10 - phase), 3)]
            for j in range(61)
        ]

    save(
        "silk",
        ribbon,
        (496, 1326),
        parent="arm",
        pivot=[540, 1326],
        angle=keys(18, 0.34),
        ease="linear",
        joints=[
            {
                "pivot": [540, 1415],
                "angle": keys(14, 1.6),
                "feather": 156,
                "ease": "linear",
            },
            {
                "pivot": [540, 1555],
                "angle": keys(16, 2.24),
                "feather": 186,
                "ease": "linear",
            },
        ],
    )
    bead = blank(92, 124)
    d = ImageDraw.Draw(bead)
    d.polygon([(46, 1), (87, 59), (46, 119), (5, 59)], DARK, outline=GOLD, width=5)
    star(d, (46, 59), 31, IVORY)
    save("jewel", bead, (494, 1650), parent="silk/2", pivot=[540, 1650])

    globe = blank(526, 526)
    d = ImageDraw.Draw(globe)
    for r, c in [(251, BRONZE), (240, DARK), (219, "#b5442a"), (208, "#fa773f")]:
        d.ellipse(disc((263, 263), r), fill=c, outline=IVORY, width=3)
    for i in range(64):
        a = i * TAU / 64
        d.line([polar((263, 263), 226, a), polar((263, 263), 235, a)], GOLD, 3)
        d.line(
            [polar((263, 263), 140, a), polar((263, 263), 194 if i % 2 else 174, a)],
            GOLD,
            3,
        )
    d.ellipse(disc((263, 263), 129), IVORY)
    d.ellipse(disc((313, 236), 113), "#be422a")
    star(d, (314, 236), 63, IVORY)
    star(d, (264, 171), 16, GOLD)
    star(d, (370, 286), 13, GOLD)
    save(
        "sun",
        globe,
        (277, 946),
        pivot=[540, 1209],
        parent="arm",
        angle=keys(9, 0.44),
        ease="linear",
    )

    for name, axle, teeth, r, ang in [
        ("escapement", (540, 360), 36, 180, 0),
        ("pinion", (810, 360), 18, 90, 10),
    ]:
        cog = blank(420, 420)
        gear(ImageDraw.Draw(cog), (210, 210), teeth, r)
        save(
            name,
            cog,
            (axle[0] - 210, axle[1] - 210),
            pivot=list(axle),
            z=84,
            ease="linear",
            angle=[[0, ang], [6, ang + (120 if teeth == 36 else -240)]],
        )
    music(folder)
    cfg = {
        "title": "Solstice",
        "engine": "rig",
        "format": "vertical",
        "frames": 360,
        "audio": "bells.wav",
        "offset": 0,
        "camera": {
            "x": [[0, -19], [3, 19], [6, -19]],
            "zoom": [[0, 1], [3, 1.04], [6, 1]],
        },
        "layers": layers,
        "cues": [
            [
                0,
                "The escapement",
                "The small gear rotates twice as fast in the opposite direction. Both wheels share a tooth pitch.",
            ],
            [
                1,
                "The swing",
                "Select arm under Guides. Its pin stays at the axle as the camera moves. The sun inherits the swing.",
            ],
            [
                2,
                "The ribbon",
                "Select silk to see two hinges. Their timing lags behind the arm. The jewel follows the second hinge.",
            ],
            [
                3,
                "Depth",
                "The camera moves past several ridges. Their different distances give them different speeds on screen.",
            ],
            [
                4,
                "The return",
                "The weight reaches the end of its arc on the chime. At six seconds the sky, gears and camera return to their starting positions.",
            ],
        ],
    }
    (folder / "edit.json").write_text(json.dumps(cfg, indent=2), encoding="utf8")
    print("Created", folder)
