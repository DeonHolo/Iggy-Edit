/* GPU skinning for the editor, with a coarser canvas path for software-only views. */
function viewport(canvas, art, size, bg) {
  const gl = canvas.getContext("webgl2", {
    alpha: false,
    antialias: false,
    preserveDrawingBuffer: true,
  });
  const [w, h] = size;
  canvas.width = w;
  canvas.height = h;
  if (!gl) return flatView(canvas, art, size, bg);
  const vert = `#version 300 es
  precision highp float;
  layout(location=0) in vec2 uv;
  uniform mat4 bones[4];
  uniform vec4 rect;
  uniform vec2 size;
  uniform vec4 pins[3];
  uniform int count;
  out vec2 coord;
  void main(){
    vec2 xy=rect.xy+uv*rect.zw;
    mat4 m=bones[0];
    for(int i=0;i<3;i++){
      if(i>=count)break;
      float k=smoothstep(-.5,.5,dot(xy-pins[i].xy,pins[i].zw));
      m=m*(1.-k)+bones[i+1]*k;
    }
    vec3 p=(m*vec4(xy,0.,1.)).xyz;
    vec2 screen=(p.xy*2./size-1.)*vec2(1.,-1.);
    gl_Position=vec4(screen,0.,max(.2,1.-p.z/(2.55*size.x)));
    coord=uv;
  }`;
  const frag = `#version 300 es
  precision highp float;
  uniform sampler2D image0;
  uniform float alpha;
  in vec2 coord;
  out vec4 color;
  void main(){color=texture(image0,coord)*alpha;}`;
  const program = gl.createProgram();
  for (const [type, src] of [
    [gl.VERTEX_SHADER, vert],
    [gl.FRAGMENT_SHADER, frag],
  ]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, src);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const loc = (k) => gl.getUniformLocation(program, k);
  const u = Object.fromEntries(
    ["bones[0]", "rect", "size", "pins[0]", "count", "alpha"].map((k) => [k, loc(k)]),
  );
  gl.uniform2fv(u.size, size);
  gl.viewport(0, 0, w, h);
  gl.clearColor(...bg.map((v) => v / 255), 1);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  const textures = art.map((img) => {
    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    return tex;
  });
  const grids = [];
  function grid(i, rect, joints) {
    const step = Math.min(9, ...joints.map((j) => (j.feather ?? 32) / 4));
    const [cols, rows] = rect
      .slice(2)
      .map((d) => (joints.length ? Math.min(513, 1 + Math.ceil(d / step)) : 2));
    let g = grids[i];
    if (g && cols === g.cols && rows === g.rows) return g;
    if (g) {
      gl.deleteVertexArray(g.vao);
      gl.deleteBuffer(g.vb);
      gl.deleteBuffer(g.eb);
    }
    const vao = gl.createVertexArray(),
      vb = gl.createBuffer(),
      eb = gl.createBuffer();
    gl.bindVertexArray(vao);
    const vs = new Float32Array(cols * rows * 2),
      ix = new Uint32Array((cols - 1) * (rows - 1) * 6);
    let n = 0,
      q = 0;
    for (let y = 0; y < rows; y++)
      for (let x = 0; x < cols; x++) {
        const id = y * cols + x;
        vs[n++] = x / (cols - 1);
        vs[n++] = y / (rows - 1);
        if (x === cols - 1 || y === rows - 1) continue;
        ix[q++] = id;
        ix[q++] = id + 1;
        ix[q++] = id + cols;
        ix[q++] = id + cols;
        ix[q++] = id + 1;
        ix[q++] = id + cols + 1;
      }
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, vs, gl.STATIC_DRAW);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.enableVertexAttribArray(0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, eb);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
    return (grids[i] = { vao, vb, eb, cols, rows, n: ix.length });
  }
  const bones = new Float32Array(64),
    pins = new Float32Array(12);
  return {
    type: "WebGL",
    draw(cfg, states, visible) {
      gl.clear(gl.COLOR_BUFFER_BIT);
      states.forEach(({ mats, rect, opacity }, i) => {
        if (!visible(i) || opacity <= 0) return;
        const joints = cfg.layers[i].joints || [];
        const geo = grid(i, rect, joints);
        gl.bindVertexArray(geo.vao);
        gl.bindTexture(gl.TEXTURE_2D, textures[i]);
        for (let j = 0; j < 4; j++) {
          const m = mats[j] || mats.at(-1);
          for (let k = 0; k < 16; k++) bones[16 * j + k] = m[4 * (k % 4) + (k >> 2)];
        }
        for (let j = 0; j < joints.length; j++) {
          const node = joints[j],
            [x, y] = node.axis || [0, 1],
            d = (node.feather ?? 32) * Math.hypot(x, y);
          pins.set([...node.pivot, x / d, y / d], j * 4);
        }
        gl.uniform4fv(u.rect, rect);
        gl.uniform1f(u.alpha, opacity);
        gl.uniform1i(u.count, joints.length);
        gl.uniform4fv(u["pins[0]"], pins);
        gl.uniformMatrix4fv(u["bones[0]"], false, bones);
        gl.drawElements(gl.TRIANGLES, geo.n, gl.UNSIGNED_INT, 0);
      });
    },
  };
}

function flatView(canvas, art, size, bg) {
  const ctx = canvas.getContext("2d");
  const [w, h] = size;
  function weighted(x, y, joints, mats) {
    let m = mats[0];
    joints.forEach((j, k) => {
      const [a, b] = j.axis || [0, 1];
      let u = Motion.clamp(
        0.5 + ((x - j.pivot[0]) * a + (y - j.pivot[1]) * b) / (Math.hypot(a, b) * (j.feather ?? 32)),
        0,
        1,
      );
      u = u * u * (3 - 2 * u);
      if (u === 1) m = mats[k + 1];
      else if (u > 0) m = m.map((v, i) => v + (mats[k + 1][i] - v) * u);
    });
    return Motion.project(m, [x, y], size);
  }
  function tri(img, o, a, b, x, y, dx, dy) {
    ctx.save();
    const cx = (o[0] + a[0] + b[0]) / 3,
      cy = (o[1] + a[1] + b[1]) / 3;
    ctx.beginPath();
    for (const [u, v] of [o, a, b]) {
      const d = Math.max(1, Math.hypot(u - cx, v - cy));
      ctx.lineTo(u + (u - cx) / d, v + (v - cy) / d);
    }
    ctx.closePath();
    ctx.clip();
    ctx.transform(
      (a[0] - o[0]) / dx,
      (a[1] - o[1]) / dx,
      (b[0] - o[0]) / dy,
      (b[1] - o[1]) / dy,
      o[0],
      o[1],
    );
    const left = Math.min(x, x + dx) - 2,
      top = Math.min(y, y + dy) - 2,
      sx = Math.abs(dx) + 4,
      sy = Math.abs(dy) + 4;
    ctx.drawImage(img, left, top, sx, sy, left - x, top - y, sx, sy);
    ctx.restore();
  }
  return {
    type: "Canvas preview",
    draw(cfg, states, visible) {
      ctx.globalAlpha = 1;
      ctx.fillStyle = "rgb(" + bg.join(",") + ")";
      ctx.fillRect(0, 0, w, h);
      states.forEach(({ mats, rect, opacity }, i) => {
        if (!visible(i) || opacity <= 0) return;
        const joints = cfg.layers[i].joints || [],
          img = art[i];
        const [x, y, r, s] = rect,
          sw = img.naturalWidth,
          sh = img.naturalHeight;
        ctx.globalAlpha = opacity;
        const proj = (a, b) => weighted(x + a * r, y + b * s, joints, mats);
        if (!joints.length && Math.abs(mats[0][8]) + Math.abs(mats[0][9]) < 1e-6) {
          const o = proj(0, 0),
            a = proj(1, 0),
            b = proj(0, 1);
          ctx.save();
          ctx.transform(
            (a[0] - o[0]) / sw,
            (a[1] - o[1]) / sw,
            (b[0] - o[0]) / sh,
            (b[1] - o[1]) / sh,
            ...o,
          );
          ctx.drawImage(img, 0, 0);
          ctx.restore();
          return;
        }
        const nx = Motion.clamp(Math.ceil(r / 46), 3, 26),
          ny = Motion.clamp(Math.ceil(s / 46), 3, 32);
        let prev = Array.from({ length: nx + 1 }, (_, x) => proj(x / nx, 0));
        for (let j = 0; j < ny; j++) {
          const next = prev.map((_, k) => proj(k / nx, (j + 1) / ny));
          for (let k = 0; k < nx; k++) {
            tri(img, prev[k], prev[k + 1], next[k], (k * sw) / nx, (j * sh) / ny, sw / nx, sh / ny);
            tri(
              img,
              next[k + 1],
              next[k],
              prev[k + 1],
              ((k + 1) * sw) / nx,
              ((j + 1) * sh) / ny,
              -sw / nx,
              -sh / ny,
            );
          }
          prev = next;
        }
      });
    },
  };
}
