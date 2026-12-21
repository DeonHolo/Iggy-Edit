/* The editor uses the same rest canvas, joint order and timebase as Engine/rig.py. */
const Motion = (() => {
  const D = Math.PI / 180,
    clamp = (v, min, max) => Math.min(max, Math.max(min, v));
  const I = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  function mul(a, b) {
    const out = Array(16);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++) {
        const k = i * 4;
        out[k + j] = a[k] * b[j] + a[k + 1] * b[4 + j] + a[k + 2] * b[8 + j] + a[k + 3] * b[12 + j];
      }
    return out;
  }
  function matrix([px, py], { x = 0, y = 0, z = 0, pitch = 0, yaw = 0, angle = 0, scale = 1 } = {}) {
    const [a, b, c] = [pitch * D, yaw * D, angle * D];
    const [A, B, C] = [Math.cos(a), Math.cos(b), Math.cos(c)],
      [u, v, w] = [Math.sin(a), Math.sin(b), Math.sin(c)];
    const m = [
      C * B,
      C * v * u - w * A,
      C * v * A + w * u,
      0,
      w * B,
      w * v * u + C * A,
      w * v * A - C * u,
      0,
      -v,
      B * u,
      B * A,
      0,
      0,
      0,
      0,
      1,
    ];
    for (let i = 0; i < 12; i++) m[i] *= scale;
    m[3] = px + x - m[0] * px - m[1] * py;
    m[7] = py + y - m[4] * px - m[5] * py;
    m[11] = z - m[8] * px - m[9] * py;
    return m;
  }
  function project(m, [x, y], [w, h]) {
    const z = m[8] * x + m[9] * y + m[11],
      d = Math.max(0.2, 1 - z / (w * 2.55));
    return [
      w / 2 + (m[0] * x + m[1] * y + m[3] - w / 2) / d,
      h / 2 + (m[4] * x + m[5] * y + m[7] - h / 2) / d,
    ];
  }
  function local(m, [x, y], [w, h]) {
    // Inverse of the plane's camera homography. Degenerate edge-on poses
    // remain editable in the numeric inspector.
    const a = (x - w / 2) / (w * 2.55),
      b = (y - h / 2) / (w * 2.55);
    const p = m[0] + a * m[8],
      q = m[1] + a * m[9],
      r = m[4] + b * m[8],
      s = m[5] + b * m[9];
    const u = x - m[3] - a * m[11],
      v = y - m[7] - b * m[11],
      det = p * s - q * r;
    return Math.abs(det) < 1e-7 ? null : [(u * s - v * q) / det, (v * p - u * r) / det];
  }
  const base = { x: 0, y: 0, z: 0, angle: 0, pitch: 0, yaw: 0, scale: 1, opacity: 1, zoom: 1, roll: 0 };
  function at(obj, k, t) {
    const arr = obj[k] ?? base[k];
    if (!Array.isArray(arr)) return arr;
    if (t <= arr[0][0]) return arr[0][1];
    if (t >= arr.at(-1)[0]) return arr.at(-1)[1];
    let lo = 0,
      hi = arr.length - 1;
    while (hi - lo > 1) {
      const mid = (hi + lo) >> 1;
      if (arr[mid][0] <= t) lo = mid;
      else hi = mid;
    }
    let a = arr[lo],
      b = arr[hi],
      u = (t - a[0]) / (b[0] - a[0]);
    if (obj.ease !== "linear") u = u * u * (3 - 2 * u);
    return a[1] + u * (b[1] - a[1]);
  }
  const properties = ["angle", "x", "y", "scale", "opacity", "z", "pitch", "yaw"];
  function pose(cfg, frame, size, fps = 60) {
    const t = frame / fps,
      [w, h] = size,
      cam = cfg.camera || {};
    const view = mul(
      matrix([w / 2, h / 2], { angle: at(cam, "roll", t), scale: at(cam, "zoom", t) }),
      matrix([0, 0], { x: -at(cam, "x", t), y: -at(cam, "y", t) }),
    );
    view[10] = 1;
    const nodes = new Map([[undefined, [I(), 1]]]);
    return cfg.layers.map((l) => {
      const [x, y, r, s] = l.rect || [0, 0, w, h],
        pivot = l.pivot || [x + r / 2, y + s / 2];
      const [parent, alpha] = nodes.get(l.parent),
        op = alpha * at(l, "opacity", t);
      let world = parent;
      const pins = [],
        mats = [],
        before = [];
      for (const [i, node] of [l, ...(l.joints || [])].entries()) {
        const pin = i === 0 ? pivot : node.pivot;
        before.push(mul(view, world));
        const keys = i ? ["angle", "pitch", "yaw"] : properties;
        world = mul(world, matrix(pin, Object.fromEntries(keys.map((k) => [k, at(node, k, t)]))));
        nodes.set(i ? l.id + "/" + i : l.id, [world, op]);
        const mat = mul(view, world);
        mats.push(mat);
        pins.push(project(mat, pin, size));
      }
      return { pins, mats, before, opacity: op, rect: [x, y, r, s], pivot };
    });
  }
  function sample(node, key, frame, fps = 60) {
    return Array.isArray(node[key]) ? node[key].findIndex(([s]) => Math.round(s * fps) === frame) : -1;
  }
  function put(node, key, frame, value, fps = 60) {
    if (!Number.isFinite(value)) return;
    const initial = node[key] ?? base[key],
      old = sample(node, key, frame, fps);
    const keys = Array.isArray(initial) ? initial : frame ? [[0, initial]] : [];
    if (old !== -1) keys[old][1] = value;
    else keys.push([frame / fps, value]);
    node[key] = keys.sort((a, b) => a[0] - b[0]);
  }
  function remove(node, key, frame, fps = 60) {
    const i = sample(node, key, frame, fps);
    if (i < 0) return;
    const v = node[key].splice(i, 1)[0][1];
    if (!node[key].length) node[key] = v;
  }
  function check(next, original, fps = 60) {
    const fail = (msg) => {
      throw new Error(msg);
    };
    if (
      !next ||
      ["engine", "format", "frames", "offset", "audio"].some((k) => next[k] !== original[k]) ||
      !Array.isArray(next.layers) ||
      next.layers.length !== original.layers.length
    )
      fail("Open a take from this same shot.");
    function vec(v, n) {
      if (!Array.isArray(v) || v.length !== n || !v.every(Number.isFinite)) fail("Invalid coordinates.");
    }
    function tracks(n, props, extra) {
      if (
        !n ||
        typeof n !== "object" ||
        Array.isArray(n) ||
        Object.keys(n).some((k) => ![...props, ...extra, "ease"].includes(k))
      )
        fail("Unknown animation control.");
      if (n.ease !== undefined && !["linear", "smooth"].includes(n.ease)) fail("Invalid easing.");
      for (const k of props) {
        if (n[k] === undefined) continue;
        const a = Array.isArray(n[k]) ? n[k] : [[0, n[k]]];
        if (!a.length) fail("Empty keys.");
        let prev = -1;
        for (const pair of a) {
          vec(pair, 2);
          const [s, v] = pair;
          if (s < 0 || s <= prev || s > next.frames / fps) fail("Invalid key timing.");
          if ((["scale", "zoom"].includes(k) && v <= 0) || (k === "opacity" && (v < 0 || v > 1)))
            fail("Value outside its range.");
          prev = s;
        }
      }
    }
    tracks(next.camera === undefined ? {} : next.camera, ["x", "y", "zoom", "roll"], []);
    const seen = new Set();
    next.layers.forEach((l, i) => {
      if (
        !l ||
        l.id !== original.layers[i].id ||
        l.media !== original.layers[i].media ||
        (l.parent !== undefined && !seen.has(l.parent))
      )
        fail("The source layers don't match this shot.");
      tracks(l, properties, ["media", "id", "rect", "pivot", "parent", "joints"]);
      if (l.rect !== undefined) {
        vec(l.rect, 4);
        if (Math.min(...l.rect.slice(2)) <= 0) fail("Invalid bounds.");
      }
      if (l.pivot !== undefined) vec(l.pivot, 2);
      seen.add(l.id);
      if (l.joints !== undefined && (!Array.isArray(l.joints) || l.joints.length > 3))
        fail("Up to three joints per layer.");
      (l.joints || []).forEach((j, n) => {
        tracks(j, ["angle", "pitch", "yaw"], ["pivot", "axis", "feather"]);
        vec(j.pivot, 2);
        if (j.axis !== undefined) {
          vec(j.axis, 2);
          if (!Math.hypot(...j.axis)) fail("Invalid hinge direction.");
        }
        if (j.feather !== undefined && (!Number.isFinite(j.feather) || j.feather <= 0))
          fail("Invalid bend width.");
        seen.add(l.id + "/" + (n + 1));
      });
    });
    return { ...original, camera: next.camera || {}, layers: next.layers };
  }
  return {
    D,
    clamp,
    I,
    mul,
    matrix,
    project,
    local,
    at,
    pose,
    sample,
    put,
    remove,
    check,
    properties,
    base,
  };
})();
if (typeof module !== "undefined") module.exports = Motion;
