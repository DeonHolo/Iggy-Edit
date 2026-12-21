"""Small ModernGL renderer for registered stills. Shares Studio's encoder."""

import math
import os

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageOps

from .encode import encode
from .rig import FPS, SIZES, pose, weights

VERTEX = """
#version 330
in vec2 xy, uv;
in vec4 weights;
uniform mat4 joints[4];
uniform vec2 canvas;
out vec2 st;
void main() {
    mat4 m = weights.x*joints[0]+weights.y*joints[1]+weights.z*joints[2]+weights.w*joints[3];
    vec3 p = (m*vec4(xy,0.,1.)).xyz;
    float d = max(.2,1.-p.z/(2.55*canvas.x));
    gl_Position = vec4(2.*p.xy/canvas-1.,0.,d);
    st = uv;
}
"""
FRAGMENT = """
#version 330
uniform sampler2D paint;
uniform float opacity;
in vec2 st;
out vec4 pixel;
void main() { pixel = texture(paint, st)*opacity; }
"""


def context():
    try:
        import moderngl as gl

        name = os.environ.get("IGGY_GL_BACKEND")
        return gl.create_standalone_context(
            require=330, **({"backend": name} if name else {})
        )
    except Exception as ex:
        raise RuntimeError(
            "Rig rendering needs ModernGL and an OpenGL 3.3 context. "
            "Check the graphics driver or an available headless backend."
        ) from ex


def mesh(ctx, prog, project, layer, size):
    import moderngl as gl

    with Image.open(project / layer["media"]) as original:
        image = ImageOps.exif_transpose(original).convert("RGBA")
    # Premultiply before mipmapping so transparent borders stay clean.
    image = image.convert("RGBa")
    texture = ctx.texture(image.size, 4, image.tobytes())
    texture.repeat_x = texture.repeat_y = False
    texture.build_mipmaps()
    texture.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR
    x, y, w, h = layer.get("rect", [0, 0, *size])
    bends = layer.get("joints", [])
    cell = min([9] + [j.get("feather", 32) / 4 for j in bends])
    cols, rows = [
        min(513, 1 + math.ceil(length / cell)) if bends else 2 for length in (w, h)
    ]
    u, v = np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, rows))
    uv = np.column_stack((u.ravel(), v.ravel()))
    pts = uv * [w, h] + [x, y]
    verts = np.column_stack((pts, uv, weights(pts, bends))).astype("f4")
    ids = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].reshape(-1, 1)
    idx = (ids + [0, 1, cols, cols, 1, cols + 1]).astype("i4")
    vb, ib = ctx.buffer(verts.tobytes()), ctx.buffer(idx.tobytes())
    vao = ctx.vertex_array(prog, [(vb, "2f 2f 4f", "xy", "uv", "weights")], ib)
    return texture, vao, vb, ib


def render(args, project, cfg, lo, hi):
    ctx = context()
    import moderngl as gl

    design = SIZES[cfg["format"]]
    size = design if args.action == "final" else tuple(v // 2 for v in design)
    resources = []
    try:
        target = ctx.simple_framebuffer(size, components=3)
        target.use()
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        prog = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        prog["canvas"].value = design
        for layer in cfg["layers"]:
            resources.append(mesh(ctx, prog, project, layer, design))
        bg = [v / 255 for v in ImageColor.getrgb(cfg.get("background", "#111419"))[:3]]

        def frame(k):
            target.clear(*bg)
            for (_, mats, _, alpha), (texture, vao, _, _) in zip(
                pose(cfg, k), resources
            ):
                if alpha <= 0:
                    continue
                prog["joints"].write(mats.transpose(0, 2, 1).astype("f4").tobytes())
                prog["opacity"].value = alpha
                texture.use(0)
                vao.render()
            # Film Y and GL readback both start with row zero.
            return target.read(components=3, alignment=1)

        if args.action == "board":
            tw, th = [round(360 * v / max(size)) for v in size]
            board = Image.new("RGB", (tw * 4, (th + 26) * 2), "#111419")
            draw = ImageDraw.Draw(board)
            for i, k in enumerate(np.linspace(lo, hi - 1, 8, dtype=int)):
                x, y = i % 4 * tw, i // 4 * (th + 26)
                board.paste(
                    Image.frombytes("RGB", size, frame(k)).resize(
                        (tw, th), Image.Resampling.LANCZOS
                    ),
                    (x, y),
                )
                draw.text((x + 8, y + th + 5), f"{k / FPS:.2f} s", fill="white")
            board.save(args.target, quality=94)
            print(args.target)
        else:
            encode(
                args,
                project,
                dict(cfg, audio=str((project / cfg["audio"]).resolve())),
                lo,
                hi,
                *size,
                frame,
            )
    finally:
        for group in resources:
            for item in group:
                item.release()
        ctx.release()
