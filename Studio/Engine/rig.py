"""Declarative, absolute-time puppet poses shared by the GPU and review player."""

import math
import re
from bisect import bisect_right

import numpy as np
from PIL import Image, ImageOps

from .encode import FPS
from .stage import SIZES

CONTROLS = {
    "x": 0,
    "y": 0,
    "z": 0,
    "angle": 0,
    "scale": 1,
    "opacity": 1,
    "pitch": 0,
    "yaw": 0,
}
CAMERA = {"x": 0, "y": 0, "zoom": 1, "roll": 0}


def number(value, where):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{where} must be a finite number")
    return value


def vector(data, length, where):
    if not isinstance(data, list) or len(data) != length:
        raise ValueError(f"{where} needs {length} coordinates")
    return [number(v, where) for v in data]


def track(value, t, ease):
    if not isinstance(value, list):
        return value
    i = bisect_right(value, t, key=lambda k: k[0])
    if not i or i == len(value):
        return value[0 if not i else -1][1]
    a, b = value[i - 1], value[i]
    u = (t - a[0]) / (b[0] - a[0])
    if ease == "smooth":
        u = u * u * (3 - 2 * u)
    return a[1] + u * (b[1] - a[1])


def controls(node, t, fields):
    return {
        k: track(node.get(k, default), t, node.get("ease", "smooth"))
        for k, default in fields.items()
    }


def validate_tracks(node, fields, allowed, duration, where):
    unknown = set(node) - set(fields) - set(allowed) - {"ease"}
    if unknown:
        raise ValueError(f"{where} unknown field(s) {sorted(unknown)}")
    if node.get("ease", "smooth") not in ("smooth", "linear"):
        raise ValueError(f"{where} ease must be smooth or linear")
    for name in fields:
        if name not in node:
            continue
        value = node[name]
        keys = value if isinstance(value, list) else [[0, value]]
        if not keys:
            raise ValueError(f"{where}.{name} has no keyframes")
        last = -1
        for key in keys:
            time, v = vector(key, 2, f"{where}.{name} [seconds, value]")
            if not 0 <= time <= duration or time <= last:
                raise ValueError(
                    f"{where}.{name} times must increase within 0..{duration:g}"
                )
            if name in ("scale", "zoom") and v <= 0:
                raise ValueError(f"{where}.{name} must be positive")
            if name == "opacity" and not 0 <= v <= 1:
                raise ValueError(f"{where}.opacity must be between 0 and 1")
            last = time


def validate(cfg, project):
    duration = cfg["frames"] / FPS
    w, h = SIZES[cfg["format"]]
    validate_tracks(cfg.get("camera", {}), CAMERA, (), duration, "camera")
    layers = cfg.get("layers")
    if not isinstance(layers, list) or not layers:
        raise ValueError("A rig needs at least one layer")
    available = set()
    for layer in layers:
        name = layer.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or name in available:
            raise ValueError(f"Use a unique layer id for {name!r}")
        if "parent" in layer and layer["parent"] not in available:
            raise ValueError(f"{name} parent must be an earlier layer or its joint")
        validate_tracks(
            layer,
            CONTROLS,
            ("id", "media", "parent", "pivot", "rect", "joints"),
            duration,
            name,
        )
        rect = vector(layer.get("rect", [0, 0, w, h]), 4, name + ".rect")
        if min(rect[2:]) <= 0:
            raise ValueError(f"{name} needs positive width and height")
        if "pivot" in layer:
            vector(layer["pivot"], 2, name + ".pivot")
        path = project / layer["media"]
        with Image.open(path) as src:
            if getattr(src, "n_frames", 1) != 1:
                raise ValueError(f"{name} needs a still image")
            if not src.convert("RGBA").getchannel("A").getbbox():
                raise ValueError(f"{name} is fully transparent")
        available.add(name)
        if len(layer.get("joints", [])) > 3:
            raise ValueError(f"{name} supports up to three sequential joints")
        for j, joint in enumerate(layer.get("joints", []), 1):
            label = f"{name}/{j}"
            validate_tracks(
                joint,
                ("angle", "pitch", "yaw"),
                ("pivot", "axis", "feather"),
                duration,
                label,
            )
            vector(joint["pivot"], 2, label + ".pivot")
            axis = vector(joint.get("axis", [0, 1]), 2, label + ".axis")
            if not math.hypot(*axis) or number(joint.get("feather", 32), label) <= 0:
                raise ValueError(f"{label} needs a direction and positive feather")
            available.add(label)
    return len(available)


def placed(path, size):
    with Image.open(path) as src:
        w, h = ImageOps.exif_transpose(src).size
    scale = min(size[0] / w, size[1] / h)
    return [(size[0] - w * scale) / 2, (size[1] - h * scale) / 2, w * scale, h * scale]


def transform(pivot, angle=0, x=0, y=0, z=0, scale=1, pitch=0, yaw=0, **_):
    # Rotate around a pin in the original painting. Y is down in this space.
    a, b, c = map(math.radians, (pitch, yaw, angle))
    ca, cb, cc = map(math.cos, (a, b, c))
    sa, sb, sc = map(math.sin, (a, b, c))
    m = np.eye(4)
    m[:3, :3] = (
        np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
        @ np.array([[cb, sb * sa, sb * ca], [0, ca, -sa], [-sb, cb * sa, cb * ca]])
        * scale
    )
    pin = np.array([*pivot, 0])
    m[:3, 3] = pin + [x, y, z] - m[:3, :3] @ pin
    return m


def weights(points, joints):
    # Each new joint receives the portion of the mesh beyond its hinge.
    w = np.zeros((len(points), 4), dtype="f4")
    w[:, 0] = 1
    for j, joint in enumerate(joints, 1):
        axis = np.asarray(joint.get("axis", [0, 1]), dtype=float)
        d = (points - joint["pivot"]) @ (axis / np.linalg.norm(axis))
        u = np.clip(0.5 + d / joint.get("feather", 32), 0, 1)
        u = u * u * (3 - 2 * u)
        w *= 1 - u[:, None]
        w[:, j] = u
    return w


def pose(cfg, frame):
    t = frame / FPS
    width, height = SIZES[cfg["format"]]
    cam = controls(cfg.get("camera", {}), t, CAMERA)
    view = transform([width / 2, height / 2], angle=cam["roll"], scale=cam["zoom"])
    view = view @ transform([0, 0], x=-cam["x"], y=-cam["y"])
    view[2] = [0, 0, 1, 0]
    nodes = {None: (np.eye(4), 1.0)}
    for layer in cfg["layers"]:
        key = layer["id"]
        x, y, w, h = layer.get("rect", [0, 0, width, height])
        pivot = layer.get("pivot", [x + w / 2, y + h / 2])
        parent, alpha = nodes[layer.get("parent")]
        anim = controls(layer, t, CONTROLS)
        m = parent @ transform(pivot, **anim)
        alpha *= anim["opacity"]
        nodes[key] = m, alpha
        matrices = [view @ m]
        pins = [pivot]
        for j, joint in enumerate(layer.get("joints", []), 1):
            pin = joint["pivot"]
            m = m @ transform(
                pin, **controls(joint, t, {"angle": 0, "pitch": 0, "yaw": 0})
            )
            nodes[f"{key}/{j}"] = m, alpha
            pins.append(pin)
            matrices.append(view @ m)
        yield (
            layer,
            np.stack(matrices + [matrices[-1]] * (4 - len(matrices))),
            pins,
            alpha,
        )


def guides(cfg, frame):
    width, height = SIZES[cfg["format"]]

    def project(pos):
        d = np.maximum(0.2, 1 - pos[:, 2:3] / (width * 2.55))
        return np.round((pos[:, :2] / [width, height] - 0.5) / d + 0.5, 5).tolist()

    rows = []
    for layer, matrices, pins, alpha in pose(cfg, frame):
        x, y, w, h = layer.get("rect", [0, 0, width, height])
        corners = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])
        blend = weights(corners, layer.get("joints", []))
        pts = np.column_stack([corners, np.zeros(4), np.ones(4)])
        pos = np.einsum("ij,jkl,il->ik", blend, matrices, pts)
        pivots = np.array([m @ [*p, 0, 1] for m, p in zip(matrices, pins)])
        rows.append([round(alpha, 3), project(pos), project(pivots)])
    return rows
