/* Each editor embeds one verified project. Editing never writes into the source directory. */
(() => {
  "use strict";
  const $ = (q) => document.querySelector(q),
    $$ = (q) => [...document.querySelectorAll(q)];
  const seed = $("#data").textContent;
  const shell = "<!doctype html>\n" + document.documentElement.outerHTML;
  const doc = JSON.parse(seed);
  const { size, fps } = doc,
    [W, H] = size,
    original = doc.cfg,
    end = original.frames,
    initial = original.editor || {};
  const { clamp, at, sample, put, remove, local, project, D } = Motion;
  const clone = (x) => JSON.parse(JSON.stringify(x)),
    text = (id, value) => {
      $(id).textContent = value;
    };
  const pressed = (id, yes) => $(id).setAttribute("aria-pressed", String(yes));
  const round = (v, p = 2) => +v.toFixed(p);
  const name = (s) =>
    initial.labels?.[s] || s.replace(/[_-]/g, " ").replace(/^\w/, (c) => c.toUpperCase());
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = (f) =>
    pad(Math.floor(f / fps / 60)) +
    ":" +
    pad(Math.floor(f / fps) % 60) +
    "." +
    pad(Math.floor(((f % fps) * 100) / fps));
  const paths = {
    rig: "M7 8l6 7M15 14l3-6M3 6a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M12 17a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M16 6a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0",
    undo: "M8 4 3 9l5 5 M3 9h11a6 6 0 0 1 0 12h-3",
    redo: "m16 4 5 5-5 5 M21 9H10a6 6 0 0 0 0 12h3",
    save: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
    help: "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M9 9a3 3 0 1 1 4.2 2.75q-1.2.6-1.2 2.25M12 17h.01",
    film: "M3 4h18v16H3zM3 9h18M3 15h4m10 0h4M7 4v16M17 4v16",
    camera: "M2 5h13v14H2zM15 10l7-4v12l-7-4",
    pose: "M4 11a8 8 0 1 1 6 9M1 8l3 4 4-4M10 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
    move: "M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3",
    pins: "M9 10a3 3 0 1 0 6 0 3 3 0 1 0-6 0M12 22s8-7 8-12a8 8 0 1 0-16 0c0 5 8 12 8 12Z",
    compare: "M12 2v20M9 5H3v14h6M15 5h6v14h-6",
    spline: "M3 16h5v5H3zM16 3h5v5h-5zM6 16c0-6 12-2 12-8",
    minus: "M4 12h16",
    plus: "M4 12h16M12 4v16",
    reset: "M4 11a8 8 0 1 1 2 7M4 4v7h7",
    solo: "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5M9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
    key: "M12 3l9 9-9 9-9-9z",
    prev: "M4 5v14M15 6l6 6-6 6-6-6z",
    next: "M20 5v14M9 6l6 6-6 6-6-6z",
    start: "M5 5v14M19 5 9 12l10 7Z",
    left: "M6 5v14M18 6l-6 6 6 6",
    right: "M18 5v14M6 6l6 6-6 6",
    play: "M6 4v16l13-8z",
    pause: "M6 4h4v16H6zM14 4h4v16h-4z",
    loop: "M3 11V9a3 3 0 0 1 3-3h13l-3-3m0 6 3-3M21 13v2a3 3 0 0 1-3 3H5l3 3m0-6-3 3",
    sound: "M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q6 7 0 14",
    mute: "M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6",
    eye: "M2 12Q12-3 22 12 12 27 2 12zM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
    hidden: "M2 3l20 18M9 5.5q7-2 13 6.5l-3 3M5 8l-3 4q6 9 13 6",
    open: "M3 19V5h7l2 2h8v3M3 19l3-8h16l-3 8z",
    copy: "M8 8h12v13H8zM4 16V3h12v2",
    close: "M5 5l14 14M5 19 19 5",
  };
  const icon = (k) =>
    '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="' + paths[k] + '"/></svg>';
  $$("[data-icon]").forEach((b) => b.insertAdjacentHTML("afterbegin", icon(b.dataset.icon)));
  function button(label, fn, ico) {
    const b = document.createElement("button");
    b.type = "button";
    b.onclick = fn;
    if (ico) {
      b.innerHTML = icon(ico);
      b.title = label;
      b.setAttribute("aria-label", label);
    } else b.textContent = label;
    return b;
  }
  const art = original.layers.map((l) => {
    const img = new Image();
    img.src = doc.images[l.media];
    return img;
  });
  const audio = new Audio(doc.audio);
  const space = $("#space"),
    stage = $("#stage"),
    svg = $("#rig"),
    scrub = $("#scrub");
  const startIndex = original.layers.findIndex((l) => l.id === initial.layer);
  const defaultIndex =
    startIndex >= 0
      ? startIndex
      : Math.max(
          0,
          original.layers.findIndex((l) => l.joints?.length),
        );
  let cfg = clone(original),
    index = defaultIndex,
    joint = 0,
    mode = "pose",
    channel = "angle";
  let frame = clamp(Math.round(initial.frame || 0), 0, end),
    view,
    states,
    playing = false,
    playStart = 0,
    loop = true,
    anim;
  let showGuides = true,
    allPins = false,
    solo = false,
    compare = false,
    zoom = 1,
    pan = [0, 0],
    ratio = 1,
    drag = null,
    toastTimer;
  let pending = null,
    lastSaved = JSON.stringify(cfg),
    fieldInfo = [],
    pinInfo = [],
    keySignature = "";
  const hidden = new Set(),
    doUndo = [],
    doRedo = [],
    rows = [];
  const active = () => cfg.layers[index],
    camera = () => index === -1;
  const focusNode = () => (camera() ? cfg.camera || {} : joint ? active().joints[joint - 1] : active());
  const editNode = () => (camera() ? (cfg.camera ??= {}) : focusNode());
  const partName = (j) => initial.names?.[active().id]?.[j] || (j ? "Joint " + j : "Root");
  const nJoints = () => active()?.joints?.length || 0;
  const title = String(original.title || name(doc.slug));
  joint = clamp(Math.floor(initial.joint || 0), 0, nJoints());
  text("#title", title);
  document.title = title + " · Iggy Edit";
  function toast(msg) {
    clearTimeout(toastTimer);
    text("#toast", msg);
    $("#toast").hidden = false;
    toastTimer = setTimeout(() => ($("#toast").hidden = true), 2600);
  }

  // A pointer drag or text edit occupies one undo step, however many values it visits.
  function snapshot() {
    return { cfg: clone(cfg), index, joint, mode, channel, frame };
  }
  function begin() {
    if (playing) stop();
    if (compare) {
      compare = false;
      pressed("#compare", false);
    }
    if (!pending) pending = snapshot();
  }
  function finish() {
    if (!pending) return;
    if (JSON.stringify(pending.cfg) !== JSON.stringify(cfg)) {
      doUndo.push(pending);
      if (doUndo.length > 75) doUndo.shift();
      doRedo.length = 0;
    }
    pending = null;
    syncHistory();
  }
  function syncHistory() {
    $("#undo").disabled = !doUndo.length;
    $("#redo").disabled = !doRedo.length;
    $("#dirty").hidden = JSON.stringify(cfg) === lastSaved;
  }
  function restore(s) {
    ({ cfg, index, joint, mode, channel, frame } = s);
    compare = false;
    pressed("#compare", false);
    if (camera()) solo = false;
    syncHistory();
    refresh();
    centerPin();
  }
  function historyStep(from, to) {
    if (drag) return;
    stop();
    finish();
    if (!from.length) return;
    to.push(snapshot());
    restore(from.pop());
  }
  $("#undo").onclick = () => historyStep(doUndo, doRedo);
  $("#redo").onclick = () => historyStep(doRedo, doUndo);
  function reset() {
    finish();
    begin();
    cfg = clone(original);
    index = defaultIndex;
    frame = clamp(Math.round(initial.frame || 0), 0, end);
    joint = clamp(Math.floor(initial.joint || 0), 0, nJoints());
    mode = "pose";
    channel = "angle";
    hidden.clear();
    solo = false;
    zoom = 1;
    pan = [0, 0];
    finish();
    fit();
    refresh();
    toast("Opening pose restored. Undo brings your changes back.");
  }
  $("#reset").onclick = reset;
  $("#revert").onclick = () => {
    $("#helpDialog").close();
    reset();
  };

  function select(i, j = 0, m = mode, center = true) {
    finish();
    stop();
    index = i;
    mode = camera() ? "move" : m;
    joint = mode === "move" ? 0 : clamp(j, 0, nJoints());
    if (camera()) solo = false;
    else hidden.delete(i);
    channel = camera() ? "zoom" : mode === "move" ? "x" : "angle";
    refresh();
    if (center) centerPin();
  }
  function buildLayers() {
    for (let i = cfg.layers.length - 1; i >= 0; i--) {
      const l = cfg.layers[i],
        caption = name(l.id),
        row = document.createElement("div");
      row.className = "layer";
      const pick = button("", () => select(i, 0, camera() ? "pose" : mode));
      pick.title = caption + (l.parent ? " · attached to " + l.parent : "");
      const thumb = art[i].cloneNode(),
        label = document.createElement("span"),
        count = document.createElement("span");
      thumb.alt = "";
      label.className = "name";
      label.textContent = caption;
      count.className = "count";
      pick.append(thumb, label, count);
      const eye = button(
        "Hide " + caption,
        () => {
          if (hidden.has(i)) hidden.delete(i);
          else hidden.add(i);
          if (solo && i === index) solo = false;
          layerUI();
          draw();
        },
        "eye",
      );
      eye.className = "eye";
      row.append(pick, eye);
      $("#layers").append(row);
      rows[i] = { row, pick, count, eye, caption };
      $("#pick").add(new Option(caption, String(i)));
    }
    $("#pick").add(new Option("Camera", "-1"));
    $("#pick").onchange = (e) => select(+e.target.value, 0, camera() ? "pose" : mode);
    $("#camera").onclick = () => select(-1);
    $("#isolate").onclick = () => {
      solo = !solo;
      hidden.delete(index);
      layerUI();
      draw();
    };
    for (const m of ["pose", "move", "pins"]) $("#" + m).onclick = () => select(index, joint, m);
  }
  function visible(i) {
    return solo ? i === index : !hidden.has(i);
  }
  function layerUI() {
    rows.forEach(({ row, pick, count, eye, caption }, i) => {
      const n = cfg.layers[i].joints?.length || 0;
      count.innerHTML = n ? icon("spline") + n : "";
      count.title = n + " bend joints";
      row.classList.toggle("chosen", i === index);
      row.classList.toggle("quiet", !visible(i));
      pick.setAttribute("aria-current", String(i === index));
      eye.innerHTML = icon(hidden.has(i) ? "hidden" : "eye");
      eye.title = (hidden.has(i) ? "Show " : "Hide ") + caption + " in preview";
      eye.setAttribute("aria-label", eye.title);
    });
    $("#camera").classList.toggle("chosen", camera());
    $("#pick").value = String(index);
    pressed("#isolate", solo);
    $("#isolate").disabled = camera();
    text("#layerCount", cfg.layers.length);
  }

  // Transform between CSS pixels and the full-resolution project canvas.
  function fit() {
    const w = space.clientWidth,
      h = space.clientHeight;
    ratio = zoom * Math.min((w - 26) / W, (h - 26) / H);
    if (ratio <= 0) return;
    Object.assign(stage.style, {
      width: W * ratio + "px",
      height: H * ratio + "px",
      left: (w - W * ratio) / 2 + pan[0] + "px",
      top: (h - H * ratio) / 2 + pan[1] + "px",
    });
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    text("#fit", zoom === 1 ? "Fit" : Math.round(zoom * 100) + "%");
    text("#scale", W + " × " + H + "  ·  " + (view?.type || ""));
    drawGuides();
  }
  function centerPin() {
    if (zoom === 1) return;
    const pin = states?.[index]?.pins[joint] || [W / 2, H / 2];
    pan = [(W / 2 - pin[0]) * ratio, (H / 2 - pin[1]) * ratio];
    fit();
  }
  function magnify(next) {
    zoom = clamp(round(next), 1, 6);
    if (zoom === 1) pan = [0, 0];
    fit();
    centerPin();
    $("#zoomOut").disabled = zoom === 1;
    $("#zoomIn").disabled = zoom === 6;
  }
  $("#zoomOut").onclick = () => magnify(zoom / 1.5);
  $("#zoomIn").onclick = () => magnify(zoom * 1.5);
  $("#fit").onclick = () => magnify(1);
  $("#guides").onclick = () => {
    showGuides = !showGuides;
    if (!showGuides) {
      allPins = false;
      pressed("#allPins", false);
    }
    pressed("#guides", showGuides);
    drawGuides();
  };
  $("#allPins").onclick = () => {
    allPins = !allPins;
    if (allPins) {
      showGuides = true;
      pressed("#guides", true);
    }
    pressed("#allPins", allPins);
    drawGuides();
  };
  $("#compare").onclick = () => {
    compare = !compare;
    pressed("#compare", compare);
    draw();
  };
  function draw() {
    if (!view) return;
    const projectData = compare ? original : cfg;
    states = Motion.pose(projectData, frame, size, fps);
    view.draw(projectData, states, visible);
    drawGuides();
    const badge = compare
      ? "Opening project"
      : solo
        ? "Solo · " + name(active().id)
        : !camera() && hidden.has(index)
          ? "Layer hidden"
          : "";
    $("#badge").hidden = !badge;
    text("#badge", badge);
  }
  function drawGuides() {
    svg.replaceChildren();
    if (!states || !showGuides || compare || (playing && !allPins)) return;
    const u = 1 / ratio;
    const amber = "#ffb568",
      blue = "#8ed3db",
      ink = "#231c17";
    function add(tag, attrs) {
      const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
      svg.append(node);
    }
    function line(a, b, color, width, dash = "") {
      add("line", {
        x1: a[0],
        y1: a[1],
        x2: b[0],
        y2: b[1],
        stroke: color,
        "stroke-width": width * u,
        "stroke-dasharray": dash,
      });
    }
    function dot(a, b, r, fill, stroke = "none", weight = 0, attrs = {}) {
      add("circle", { cx: a, cy: b, r: r * u, fill, stroke, "stroke-width": weight * u, ...attrs });
    }
    if (allPins) {
      const slots = new Map();
      for (let i = 0; i < states.length; i++) {
        const l = cfg.layers[i],
          p = states[i].pins;
        p.forEach((v, j) => slots.set(j ? l.id + "/" + j : l.id, v));
        if (!visible(i) || states[i].opacity <= 0) continue;
        const parent = slots.get(l.parent);
        if (parent) line(parent, p[0], "#bde4e3b3", 1, 3 * u + " " + 4 * u);
        if (i === index || (!l.pivot && !l.joints?.length && !parent)) continue;
        const color = p.length >= 3 ? "#fff3dc" : blue;
        for (let j = 1; j < p.length; j++) {
          line(p[j - 1], p[j], ink, 3.3);
          line(p[j - 1], p[j], color, 1.45);
        }
        p.forEach(([a, b], j) => {
          dot(a, b, 4.2, color, ink, 1.3);
          dot(a, b, 1.8, ink);
          dot(a, b, 9, "transparent", "none", 0, { "data-pin": j, "data-layer": i });
        });
      }
    }
    if (camera() || !visible(index)) return;
    const state = states[index],
      pts = state.pins,
      [x, y] = pts[joint];
    pts.slice(1).forEach((p, i) => {
      line(pts[i], p, "#191311ab", 3.5);
      line(pts[i], p, allPins ? amber : "#ffe5bfe8", 1.55);
    });
    if (mode === "pose" || (mode === "pins" && joint)) {
      const axes = mode === "pins",
        c = axes ? blue : amber;
      const node = focusNode(),
        [a, b] = node.axis || [0, 1];
      const origin = joint ? node.pivot : state.pivot;
      const mat = axes ? state.before[joint] : state.mats[joint];
      const ref = project(mat, [origin[0] + (axes ? a : 1), origin[1] + (axes ? b : 0)], size);
      // Offset the turning handle so it clears a horizontal shoulder link.
      const angle = Math.atan2(ref[1] - y, ref[0] - x) + (axes ? 0 : Math.PI / 5);
      const radius = Math.min(59, space.clientWidth * 0.14),
        dx = Math.cos(angle),
        dy = Math.sin(angle);
      const tip = [x + dx * radius * u, y + dy * radius * u];
      if (axes) {
        const span = 36 * u,
          dist = (node.feather ?? 32) / 2;
        for (const k of [-dist, dist])
          line(
            [x + dx * k - dy * span, y + dy * k + dx * span],
            [x + dx * k + dy * span, y + dy * k - dx * span],
            blue,
            1,
            4 * u + " " + 4 * u,
          );
      } else {
        dot(x, y, radius, "none", "#18181bc0", 2.5);
        dot(x, y, radius, "none", "#ffcd8ecb", 1.1);
      }
      line([x, y], tip, ink, 3.6);
      line([x, y], tip, c, 1.9);
      dot(...tip, 8, c, ink, 1.8);
      dot(...tip, 2.4, ink);
      dot(...tip, 16, "transparent", "none", 0, { "data-grip": "true" });
    }
    pts.forEach(([a, b], i) => {
      const chosen = joint === i;
      dot(a, b, chosen ? 7 : 5.1, chosen ? ink : "#fff6eb", chosen ? amber : ink, chosen ? 2 : 1.7);
      if (chosen) dot(a, b, 1.8, amber);
      dot(a, b, 11, "transparent", "none", 0, { "data-pin": i });
    });
  }

  // A track is a list of time/value pairs. The inspector selects one track for the timeline.
  const fields = {
    angle: ["Angle (°)", -100, 100, 0.1],
    pitch: ["Pitch (°)", -85, 85, 0.1],
    yaw: ["Yaw (°)", -85, 85, 0.1],
    x: ["X (px)", -W, W, 1],
    y: ["Y (px)", -H, H, 1],
    z: ["Depth (px)", -W, 0.8 * W, 1],
    scale: ["Scale", 0.05, 3, 0.01],
    opacity: ["Opacity", 0, 1, 0.01],
    zoom: ["Zoom", 0.05, 3, 0.01],
    roll: ["Roll (°)", -90, 90, 0.1],
  };
  const trackLabel = (k) => fields[k][0].split(" (")[0];
  function choose(k) {
    channel = k;
    keySignature = "";
    for (const f of fieldInfo) f.holder.classList.toggle("active", k === f.k);
    syncKeys();
  }
  function toggle(k = channel) {
    if (mode === "pins") return;
    finish();
    begin();
    choose(k);
    const n = editNode();
    if (sample(n, k, frame, fps) !== -1) remove(n, k, frame, fps);
    else put(n, k, frame, at(n, k, frame / fps), fps);
    finish();
    update();
  }
  function control(k) {
    const [label, min, max, step] = fields[k],
      holder = document.createElement("div"),
      row = document.createElement("div");
    holder.className = "field";
    row.className = "row";
    const num = document.createElement("input"),
      slider = document.createElement("input");
    num.type = "number";
    num.step = step;
    num.setAttribute("aria-label", label);
    if (k === "opacity") {
      num.min = 0;
      num.max = 1;
    }
    if (["scale", "zoom"].includes(k)) num.min = 0.001;
    slider.type = "range";
    slider.step = step;
    slider.min = min;
    slider.max = max;
    slider.setAttribute("aria-label", trackLabel(k) + " slider");
    const selectKey = button(label, () => choose(k)),
      diamond = button("Toggle " + trackLabel(k) + " key", () => toggle(k), "key");
    diamond.className = "diamond";
    for (const input of [num, slider]) {
      input.onfocus = () => {
        stop();
        choose(k);
      };
      input.oninput = () => {
        const v = input.valueAsNumber;
        if (!Number.isFinite(v) || input.validity.rangeUnderflow || input.validity.rangeOverflow) return;
        begin();
        if (channel !== k) choose(k);
        put(editNode(), k, frame, v, fps);
        update(input);
      };
      input.onchange = input.onblur = () => {
        finish();
        syncFields();
      };
      input.onkeydown = (e) => {
        if (e.key === "Enter") input.blur();
      };
    }
    const v = at(focusNode(), k, frame / fps);
    slider.min = Math.min(min, Math.floor(v));
    slider.max = Math.max(max, Math.ceil(v));
    row.append(selectKey, num, diamond);
    holder.append(row, slider);
    fieldInfo.push({ holder, k, num, slider, diamond });
    return holder;
  }
  function syncFields(skip = null) {
    const n = focusNode();
    for (const { k, holder, num, slider, diamond } of fieldInfo) {
      const v = round(at(n, k, frame / fps), 3),
        has = sample(n, k, frame, fps) >= 0;
      if (skip !== num) num.value = v;
      if (skip !== slider) {
        if (v < +slider.min) slider.min = v;
        if (v > +slider.max) slider.max = v;
        slider.value = v;
      }
      holder.classList.toggle("active", k === channel);
      diamond.classList.toggle("has-key", has);
      diamond.title = (has ? "Remove " : "Add ") + trackLabel(k).toLowerCase() + " key";
    }
    for (const { el, get } of pinInfo) if (el !== skip) el.value = round(get());
  }
  function buildPins() {
    const box = $("#pinFields"),
      n = focusNode(),
      state = states[index];
    const pivot = () => n.pivot || state.pivot;
    function pinField(label, get, apply, min) {
      const row = document.createElement("div"),
        el = document.createElement("input"),
        lab = document.createElement("label");
      lab.textContent = label;
      el.type = "number";
      el.step = "1";
      el.id = "pin-" + pinInfo.length;
      lab.htmlFor = el.id;
      row.className = "row";
      if (min) el.min = min;
      el.oninput = () => {
        if (!Number.isFinite(el.valueAsNumber) || el.validity.rangeUnderflow) return;
        begin();
        apply(el.valueAsNumber);
        update(el);
      };
      el.onchange = el.onblur = () => {
        finish();
        syncFields();
      };
      el.onkeydown = (e) => {
        if (e.key === "Enter") el.blur();
      };
      pinInfo.push({ el, get });
      row.append(lab, el);
      box.append(row);
    }
    pinField(
      "Pin X (px)",
      () => pivot()[0],
      (v) => (n.pivot = [v, pivot()[1]]),
    );
    pinField(
      "Pin Y (px)",
      () => pivot()[1],
      (v) => (n.pivot = [pivot()[0], v]),
    );
    if (joint) {
      pinField(
        "Direction (°)",
        () => Math.atan2(...[...(n.axis || [0, 1])].reverse()) / D,
        (v) => (n.axis = [Math.cos(v * D), Math.sin(v * D)]),
      );
      pinField(
        "Bend width (px)",
        () => n.feather ?? 32,
        (v) => (n.feather = v),
        0.1,
      );
    }
    const note = document.createElement("p");
    note.textContent = joint
      ? "Point the blue handle toward the moving part. A wider bend spreads the turn across more of the drawing."
      : "This pin is the center of rotation. Pins apply to every frame.";
    const add = button("Add joint", () => {
      begin();
      const layer = active(),
        list = (layer.joints ??= []),
        base = list.at(-1) || layer;
      const [l, t, w, h] = state.rect,
        [a, b] = base.pivot || state.pivot;
      const axis = base.axis || (w > h ? [a < l + w / 2 ? 1 : -1, 0] : [0, b < t + h / 2 ? 1 : -1]);
      const length = Math.max(w, h) / 4 / Math.hypot(...axis);
      list.push({
        pivot: [round(a + length * axis[0]), round(b + length * axis[1])],
        axis: [...axis],
        feather: Math.max(12, Math.round(length * 0.7)),
        angle: 0,
      });
      finish();
      select(index, list.length, "pins");
      toast("Place the new pin, then switch to Pose.");
    });
    const del = button("Remove last", () => {
      begin();
      active().joints.pop();
      finish();
      select(index, nJoints(), "pins");
    });
    add.disabled = nJoints() >= 3;
    const child = cfg.layers.find((l) => l.parent === active().id + "/" + nJoints());
    del.disabled = !nJoints() || !!child;
    if (child) del.title = "Attached to " + name(child.id);
    const actions = document.createElement("div");
    actions.className = "key-actions";
    actions.append(add, del);
    box.append(note, actions);
  }
  function buildInspector() {
    const parts = $("#parts"),
      box = $("#settings"),
      pins = $("#pinFields");
    text("#selection", camera() ? "Camera" : name(active().id));
    for (const m of ["pose", "move", "pins"]) {
      pressed("#" + m, m === mode);
      $("#" + m).disabled = camera() && m !== "move";
    }
    parts.replaceChildren();
    parts.hidden = camera() || mode === "move" || !nJoints();
    if (!parts.hidden)
      for (let i = 0; i <= nJoints(); i++) {
        const b = button(partName(i), () => select(index, i, mode));
        b.setAttribute("aria-pressed", String(joint === i));
        parts.append(b);
      }
    fieldInfo = [];
    pinInfo = [];
    box.replaceChildren();
    pins.replaceChildren();
    $("#timing").hidden = mode === "pins";
    pins.hidden = mode !== "pins";
    if (mode === "pins") buildPins();
    else {
      const keys = camera()
        ? ["zoom", "x", "y", "roll"]
        : mode === "move"
          ? ["x", "y", "z", "scale"]
          : joint
            ? ["angle", "pitch", "yaw"]
            : ["angle", "scale", "opacity", "pitch", "yaw"];
      if (!keys.includes(channel)) channel = keys[0];
      for (const k of keys) box.append(control(k));
      $("#ease").value = focusNode().ease || "smooth";
    }
    text(
      "#tip",
      camera()
        ? "Drag to pan the camera. Zoom changes the rendered shot."
        : mode === "pose"
          ? "Drag the amber handle to turn the " + partName(joint).toLowerCase() + "."
          : mode === "move"
            ? "Drag to move the layer at this frame."
            : "Drag a pin to place it across the entire shot.",
    );
    text("#hint", "Changes add keys automatically. Drag a diamond below to adjust timing.");
  }
  $("#ease").onchange = (e) => {
    begin();
    editNode().ease = e.target.value;
    finish();
    update();
  };
  $("#toggleKey").onclick = () => toggle();

  // Playback stops at end-1. The final boundary can also hold a closing key for loops.
  const keyFrames = () =>
    Array.isArray(focusNode()[channel]) ? focusNode()[channel].map((k) => Math.round(k[0] * fps)) : [];
  const position = (f) => (100 * f) / end + "%";
  function syncKeys() {
    const locked = mode === "pins",
      times = locked ? [] : keyFrames();
    text(
      "#curveName",
      locked ? "Rig setup" : (camera() ? "Camera" : partName(joint)) + " · " + trackLabel(channel),
    );
    const signature = JSON.stringify([index, joint, channel, mode, ...times]);
    if (keySignature !== signature) {
      keySignature = signature;
      const keys = $("#keys");
      keys.replaceChildren();
      times.forEach((f, i) => {
        const b = button("", (e) => {
          if (!e.detail) go(f);
        });
        b.dataset.key = i;
        b.title = "Key at frame " + f;
        b.setAttribute("aria-label", b.title);
        b.style.left = position(f);
        keys.append(b);
      });
    }
    $$("#keys button").forEach((b, i) => b.classList.toggle("on", times[i] === frame));
    text("#toggleKey span", times.includes(frame) ? "Remove key" : "Add key");
    $("#toggleKey").classList.toggle("has-key", times.includes(frame));
    $("#prevKey").disabled = !times.some((f) => f < frame);
    $("#nextKey").disabled = !times.some((f) => f > frame);
  }
  function drawRuler() {
    const ruler = $("#ruler"),
      n = Math.max(2, Math.floor(ruler.clientWidth / 64));
    const step =
      [0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 90].find((s) => s * fps * n >= end) || 120;
    ruler.replaceChildren();
    for (let i = 0; i * step * fps < end; i++) {
      const t = round(i * step);
      if (t > 0 && (t * fps) / end > 1 - 46 / ruler.clientWidth) break;
      const tick = document.createElement("span");
      tick.textContent = t + "s";
      tick.style.left = position(t * fps);
      ruler.append(tick);
    }
    const last = document.createElement("span");
    last.textContent = round(end / fps) + "s";
    last.style.right = "0";
    ruler.append(last);
  }
  function drawWave() {
    const canvas = $("#wave"),
      ctx = canvas.getContext("2d"),
      v = doc.wave;
    ctx.fillStyle = "#84c7cc";
    v.forEach((amp, i) => {
      const h = Math.max(1, amp * 0.25);
      ctx.fillRect(i * 2, 26 - h, 1.7, h * 2);
    });
    text(
      "#soundName",
      name(
        cfg.audio
          .split(/[\\/]/)
          .pop()
          .replace(/\.[^.]*$/, ""),
      ),
    );
  }
  function update(skip) {
    draw();
    syncFields(skip);
    syncKeys();
    $("#needle").style.left = position(frame);
    scrub.value = frame;
    $("#frame").value = frame;
    text("#time", stamp(frame));
  }
  function refresh() {
    layerUI();
    draw();
    buildInspector();
    syncFields();
    syncKeys();
    $("#needle").style.left = position(frame);
    scrub.value = frame;
    $("#frame").value = frame;
    text("#time", stamp(frame));
  }
  function go(f) {
    if (!Number.isFinite(f)) return;
    stop();
    finish();
    frame = clamp(Math.round(f), 0, end);
    update();
  }
  function stop() {
    if (!playing) return;
    playing = false;
    cancelAnimationFrame(anim);
    audio.pause();
    drawGuides();
    $("#play").innerHTML = icon("play");
    $("#play").setAttribute("aria-label", "Play");
  }
  function startSound() {
    audio.currentTime = frame / fps;
    audio.play().catch((e) => {
      if (e.name !== "AbortError" && playing) toast("Audio unavailable in this browser.");
    });
  }
  function tick(now) {
    if (!playing) return;
    let f = Math.max(0, Math.floor(((now - playStart) * fps) / 1000));
    if (f >= end) {
      if (!loop) {
        stop();
        go(end - 1);
        return;
      }
      playStart += ((Math.floor(f / end) * end) / fps) * 1000;
      f %= end;
      frame = f;
      startSound();
      update();
    } else if (f !== frame) {
      frame = f;
      update();
    }
    anim = requestAnimationFrame(tick);
  }
  function togglePlay() {
    if (playing) return stop();
    finish();
    if (frame >= end - 1) frame = 0;
    playing = true;
    playStart = performance.now() - (frame / fps) * 1000;
    $("#play").innerHTML = icon("pause");
    $("#play").setAttribute("aria-label", "Pause");
    startSound();
    update();
    anim = requestAnimationFrame(tick);
  }
  $("#play").onclick = togglePlay;
  $("#loop").onclick = () => {
    loop = !loop;
    pressed("#loop", loop);
  };
  $("#volume").onclick = () => {
    audio.muted = !audio.muted;
    $("#volume").innerHTML = icon(audio.muted ? "mute" : "sound");
    $("#volume").setAttribute("aria-label", audio.muted ? "Unmute" : "Mute");
  };
  $("#prevKey").onclick = () =>
    go(
      keyFrames()
        .filter((k) => k < frame)
        .at(-1),
    );
  $("#nextKey").onclick = () => go(keyFrames().find((k) => k > frame));
  $("#start").onclick = () => go(0);
  $("#previous").onclick = () => go(frame - 1);
  $("#next").onclick = () => go(frame + 1);
  scrub.max = end;
  scrub.oninput = () => go(+scrub.value);
  $("#frame").max = end;
  $("#frame").onchange = (e) => go(+e.target.value);
  text("#duration", "/ " + stamp(end));
  text("#fps", fps + " fps");

  // Capture on stable containers because handles and diamonds are redrawn during the drag.
  const point = (e) => {
    const bounds = stage.getBoundingClientRect();
    return [(e.clientX - bounds.left) / ratio, (e.clientY - bounds.top) / ratio];
  };
  const bearing = (p, c) => Math.atan2(p[1] - c[1], p[0] - c[0]) / D;
  const deltaAngle = (b, a) => ((b - a + 540) % 360) - 180;
  function capture(el, e, props) {
    drag = { ...props, id: e.pointerId, client: [e.clientX, e.clientY], el };
    el.setPointerCapture(e.pointerId);
    e.preventDefault();
  }
  function release(e, cancel = false) {
    if (!drag || e.pointerId !== drag.id) return;
    const d = drag;
    drag = null;
    if (d.el.hasPointerCapture(d.id)) d.el.releasePointerCapture(d.id);
    space.classList.remove("panning");
    if (cancel && pending) {
      const snapshot = pending;
      pending = null;
      restore(snapshot);
    } else {
      finish();
      syncFields();
    }
  }
  for (const el of [space, $("#strip")]) {
    el.addEventListener("pointerup", (e) => release(e));
    el.addEventListener("pointercancel", (e) => release(e, true));
    el.addEventListener("lostpointercapture", (e) => release(e));
  }
  $("#strip").addEventListener("pointerdown", (e) => {
    const b = e.target.closest("[data-key]");
    if (!b || drag || e.button !== 0) return;
    const i = Number(b.dataset.key),
      times = keyFrames();
    go(times[i]);
    begin();
    capture($("#strip"), e, {
      i,
      kind: "key",
      start: frame,
      lo: i === 0 ? 0 : times[i - 1] + 1,
      hi: i === times.length - 1 ? end : times[i + 1] - 1,
    });
  });
  $("#strip").addEventListener("pointermove", (e) => {
    if (!drag || drag.kind !== "key" || drag.id !== e.pointerId || drag.lo > drag.hi) return;
    const offset = (e.clientX - drag.client[0]) / $("#strip").clientWidth;
    const next = clamp(drag.start + Math.round(offset * end), drag.lo, drag.hi);
    if (next === frame) return;
    frame = next;
    editNode()[channel][drag.i][0] = frame / fps;
    update();
  });
  space.addEventListener("pointerdown", (e) => {
    if (drag || !states || (e.button !== 0 && e.button !== 1)) return;
    if (e.shiftKey || e.button === 1) {
      space.classList.add("panning");
      capture(space, e, { kind: "pan", pan });
      return;
    }
    if (compare) {
      toast("Turn off Compare to edit.");
      return;
    }
    const pin = e.target.getAttribute("data-pin"),
      grip = e.target.hasAttribute("data-grip");
    const layer = e.target.getAttribute("data-layer");
    if (layer !== null) {
      select(+layer, +pin, mode === "pins" ? "pins" : "pose", false);
      return;
    }
    if (!camera() && !visible(index)) {
      toast("Show the layer before editing it.");
      return;
    }
    if (mode !== "move" && pin === null && !grip) return;
    stop();
    finish();
    if (mode !== "move" && pin !== null && joint !== +pin) select(index, +pin, mode, false);
    const n = focusNode(),
      t = frame / fps,
      p = point(e);
    if (camera()) {
      const c = at(n, "roll", t) * D;
      capture(space, e, {
        kind: "camera",
        p,
        c,
        zoom: at(n, "zoom", t),
        x: at(n, "x", t),
        y: at(n, "y", t),
      });
      return;
    }
    const s = states[index],
      mat = [...s.before[joint]],
      pivot = joint ? n.pivot : s.pivot;
    // Account for the root plane's depth before converting a drag to local artwork units.
    if (!joint) {
      const z = at(n, "z", t);
      for (let i = 0; i < 3; i++) mat[4 * i + 3] += mat[4 * i + 2] * z;
    }
    const q = local(mat, p, size),
      center = local(mat, s.pins[joint], size);
    if (!q || !center) {
      toast("Edge-on joint. Use the numeric fields to turn it back.");
      return;
    }
    const kind = mode === "pins" ? (grip ? "axis" : "pin") : mode === "pose" && !grip ? "nudge" : mode;
    const props = {
      kind,
      mat,
      q,
      center,
      pivot: [...pivot],
      angle: at(n, "angle", t),
      x: at(n, "x", t),
      y: at(n, "y", t),
      rotation: 0,
    };
    if (kind === "pose" || kind === "nudge") {
      choose("angle");
      props.bearing = bearing(q, center);
    }
    capture(space, e, props);
  });
  space.addEventListener("pointermove", (e) => {
    const d = drag;
    if (!d || d.el !== space || d.id !== e.pointerId) return;
    const dx = e.clientX - d.client[0],
      dy = e.clientY - d.client[1];
    if (!pending && Math.hypot(dx, dy) < 2.5) return;
    if (d.kind === "pan") {
      pan = [d.pan[0] + dx, d.pan[1] + dy];
      fit();
      return;
    }
    const p = point(e),
      q = d.mat ? local(d.mat, p, size) : p;
    if (!q) return;
    begin();
    const n = editNode();
    if (d.kind === "pin") {
      n.pivot = q.map((v, i) => round(d.pivot[i] + v - d.q[i]));
    } else if (d.kind === "axis") {
      const a = bearing(q, d.center) * D;
      n.axis = [round(Math.cos(a), 6), round(Math.sin(a), 6)];
    } else if (d.kind === "nudge") {
      put(n, "angle", frame, round(d.angle + dx * 0.5), fps);
    } else if (d.kind === "pose") {
      const a = bearing(q, d.center);
      d.rotation += deltaAngle(a, d.bearing);
      d.bearing = a;
      put(n, "angle", frame, round(d.angle + d.rotation), fps);
    } else {
      let x, y;
      if (d.kind === "camera") {
        const u = p[0] - d.p[0],
          v = p[1] - d.p[1];
        x = -(u * Math.cos(d.c) + v * Math.sin(d.c)) / d.zoom;
        y = (u * Math.sin(d.c) - v * Math.cos(d.c)) / d.zoom;
      } else {
        x = q[0] - d.q[0];
        y = q[1] - d.q[1];
      }
      if (channel !== "x" && channel !== "y") choose(Math.abs(x) > Math.abs(y) ? "x" : "y");
      put(n, "x", frame, round(d.x + x), fps);
      put(n, "y", frame, round(d.y + y), fps);
    }
    update();
  });

  // Everything needed to reopen a take travels inside the HTML. JSON uses the original media.
  function dialog(id) {
    stop();
    finish();
    $(id).showModal();
  }
  $("#help").onclick = () => dialog("#helpDialog");
  $("#export").onclick = () => dialog("#saveDialog");
  $$("[data-close]").forEach((b) => (b.onclick = () => b.closest("dialog").close()));
  $("#watch").hidden = !doc.film;
  $("#watch").setAttribute("aria-label", "Watch film");
  $("#watch").onclick = () => {
    dialog("#filmDialog");
    const film = $("#film");
    if (!film.hasAttribute("src")) film.src = doc.film;
    film.play().catch(() => {});
  };
  $("#filmDialog").onclose = () => $("#film").pause();
  if (Number.isFinite(initial.sourceStart)) {
    const seek = button("Jump to this shot", () => {
      const film = $("#film");
      film.currentTime = initial.sourceStart;
      film.play().catch(() => {});
    });
    seek.className = "ts-button";
    $("#filmDialog").append(seek);
  }
  text(
    "#filmCaption",
    "The finished film plays here. The editor works on a separate " + round(end / fps) + "-second shot.",
  );
  const slug = doc.slug;
  text("#cmd", "python Studio/editkit.py final " + slug + " --take " + slug + ".json --tag pose01");
  if (slug === "glory-roar" || slug === "solstice") {
    text(
      "#setup",
      "First time in a clean copy? Run python Studio/editkit.py " +
        (slug === "glory-roar" ? "glory" : "demo") +
        " " +
        slug +
        " first.",
    );
  }
  function download(filename, body, type) {
    const link = document.createElement("a");
    const url = URL.createObjectURL(new Blob([body], { type }));
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    lastSaved = JSON.stringify(cfg);
    syncHistory();
    $("#saveDialog").close();
    toast("Download requested · " + filename);
  }
  $("#pageSave").onclick = () => {
    const take = clone(cfg);
    take.editor = {
      ...initial,
      frame,
      layer: camera() ? initial.layer : active().id,
      joint: camera() ? 0 : joint,
    };
    const data = JSON.stringify({ ...doc, cfg: take }).replace(/</g, "\\u003c");
    download(
      slug + "-edit.html",
      shell.replace(seed, () => data),
      "text/html;charset=utf-8",
    );
  };
  $("#saveTake").onclick = () =>
    download(slug + ".json", JSON.stringify(cfg, null, 2) + "\n", "application/json");
  $("#openTake").onclick = () => $("#takeFile").click();
  $("#takeFile").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    e.target.value = "";
    $("#saveDialog").close();
    try {
      if (file.size > 8000000) throw Error("This file is too large for a shot.");
      const data = JSON.parse((await file.text()).replace(/^\uFEFF/, ""));
      const work = Motion.check(data, original, fps);
      begin();
      cfg = work;
      joint = clamp(joint, 0, nJoints());
      lastSaved = JSON.stringify(cfg);
      finish();
      refresh();
      toast("Opened " + file.name);
    } catch (error) {
      toast("Couldn’t open file. " + error.message);
    }
  };
  document.addEventListener("keydown", (e) => {
    if (drag) {
      if (e.key === "Escape") release({ pointerId: drag.id }, true);
      return;
    }
    if (
      $("dialog[open]") ||
      e.target.closest("input:not([type=range]),select,textarea,[contenteditable]")
    )
      return;
    if (
      e.target.matches("input[type=range]") &&
      ["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)
    )
      return;
    const k = e.key.toLowerCase(),
      ctrl = e.ctrlKey || e.metaKey;
    if (ctrl && k === "z") $(e.shiftKey ? "#redo" : "#undo").click();
    else if (ctrl && k === "y") $("#redo").click();
    else if (ctrl && k === "s") $("#export").click();
    else if (ctrl || e.altKey) return;
    else if (k === " ") togglePlay();
    else if (k === "arrowleft") go(frame - (e.shiftKey ? 10 : 1));
    else if (k === "arrowright") go(frame + (e.shiftKey ? 10 : 1));
    else if (k === "home") go(0);
    else if (k === "end") go(end - 1);
    else if (k === "k") toggle();
    else if (k === "a") $("#allPins").click();
    else if (k === "g") $("#guides").click();
    else if (k === "b") $("#compare").click();
    else if (k === "?") $("#help").click();
    else return;
    e.preventDefault();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  window.addEventListener("beforeunload", (e) => {
    if (lastSaved !== JSON.stringify(cfg)) {
      e.preventDefault();
      e.returnValue = true;
    }
  });
  async function init() {
    await Promise.all(art.map((img) => img.decode()));
    const canvas = $("#picture");
    try {
      view = viewport(canvas, art, size, doc.bg);
    } catch (error) {
      console.warn("Switching to canvas preview", error);
      const spare = canvas.cloneNode();
      canvas.replaceWith(spare);
      spare.width = W;
      spare.height = H;
      view = flatView(spare, art, size, doc.bg);
    }
    buildLayers();
    drawWave();
    syncHistory();
    magnify(1);
    refresh();
    const layout = new ResizeObserver(() => {
      fit();
      centerPin();
      drawRuler();
    });
    layout.observe(space);
    layout.observe($("#strip"));
    $("#loading").hidden = true;
  }
  init().catch((err) => {
    console.error(err);
    text("#loading", "Couldn’t load this shot. " + err.message);
  });
})();
