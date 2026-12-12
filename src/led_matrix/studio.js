"use strict";
const $ = (id) => document.getElementById(id),
  all = (q) => document.querySelectorAll(q);
const panel = $("panel"),
  ctx = panel.getContext("2d", { willReadFrequently: true });
let frames = [],
  delays = [],
  index = 0,
  timer,
  dirty = false,
  tab,
  tool,
  historyStack = [],
  name = "Untitled",
  painting = false;
const empty = () => btoa("\0".repeat(4608));
function status(s) {
  $("status").textContent = s;
}
async function api(op, data = {}) {
  const r = await fetch("/" + op, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...data, expectedAddress: $("device").textContent }),
  });
  if (!r.headers.get("Content-Type")?.includes("json"))
    throw Error("Studio request failed (" + r.status + ")");
  const result = await r.json();
  if (!r.ok) throw Error(result.error);
  return result;
}
window.onunhandledrejection = (e) => status(e.reason.message);
function paint(c, frame) {
  const bytes = atob(frame),
    im = c.createImageData(96, 16);
  for (let i = 0, j = 0; i < bytes.length; ) {
    for (let k = 0; k < 3; k++) im.data[j++] = bytes.charCodeAt(i++);
    im.data[j++] = 255;
  }
  c.putImageData(im, 0, 0);
}
function capture(c) {
  const d = c.getImageData(0, 0, 96, 16).data;
  let s = "";
  for (let i = 0; i < d.length; i += 4)
    s += String.fromCharCode(d[i], d[i + 1], d[i + 2]);
  return btoa(s);
}
function thumb(frame) {
  let canvas = document.createElement("canvas");
  canvas.width = 96;
  canvas.height = 16;
  paint(canvas.getContext("2d"), frame);
  return canvas;
}
function show() {
  paint(ctx, frames[index]);
  $("counter").textContent = index + 1 + " / " + frames.length;
  $("seek").max = frames.length - 1;
  $("seek").value = index;
  $("time").textContent =
    (delays.reduce((a, b) => a + b, 0) / 1000).toFixed(2) + " s";
  if (!timer) $("delay").value = delays[index];
  if (tab === "frames" && !timer) {
    $("strip").replaceChildren(
      ...frames.map((f, i) => {
        let b = document.createElement("button");
        b.append(thumb(f), i + 1);
        b.classList.toggle("active", i === index);
        b.onclick = () => go(i);
        return b;
      }),
    );
    const b = $("strip").children[index];
    $("strip").scrollLeft =
      b.offsetLeft - $("strip").children[0].offsetLeft - 140;
  }
}
function stop() {
  clearTimeout(timer);
  timer = null;
  $("play").textContent = "▶";
}
function go(i) {
  stop();
  index = (i + frames.length) % frames.length;
  show();
}
function play() {
  if (timer || frames.length < 2) {
    go(index);
    return;
  }
  $("play").textContent = "Ⅱ";
  function tick() {
    timer = setTimeout(() => {
      index = (index + 1) % frames.length;
      show();
      tick();
    }, delays[index]);
  }
  tick();
}
$("prev").onclick = () => go(index - 1);
$("next").onclick = () => go(index + 1);
$("seek").oninput = (e) => go(+e.target.value);
$("play").onclick = play;
$("dots").onchange = (e) => ($("grid").hidden = !e.target.checked);
function select(t) {
  tab = t;
  if (t === "slots") refreshSlots();
  all("[data-tab]").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === t);
    $(b.dataset.tab).hidden = b.dataset.tab !== t;
  });
  panel.style.touchAction = t === "draw" ? "none" : "auto";
  panel.style.cursor = t === "draw" ? "crosshair" : "default";
  if (t === "draw" || t === "frames") go(index);
}
all("[data-tab]").forEach((b) => (b.onclick = () => select(b.dataset.tab)));
function replace(n, data, edited = false) {
  if (dirty && !confirm("Discard unsaved edits?")) return;
  stop();
  name = n;
  frames = data.frames;
  delays = data.delays;
  index = 0;
  historyStack = [];
  dirty = edited;
  $("title").textContent = name;
  all("#tiles button").forEach((b) =>
    b.classList.toggle("active", b.dataset.name === n),
  );
  show();
  if (frames.length > 1) play();
}
window.onbeforeunload = (e) => {
  if (dirty) e.preventDefault();
};
$("blank").onclick = () => {
  replace("Untitled", { frames: [empty()], delays: [100] });
  select("draw");
};
function changed() {
  dirty = true;
  $("title").textContent = name + " *";
}
function edit(fn) {
  go(index);
  historyStack = [];
  fn();
  changed();
  show();
}
function insert(f) {
  if (frames.length >= 500) return status("500 frame limit");
  edit(() => {
    frames.splice(index + 1, 0, f);
    delays.splice(index + 1, 0, delays[index]);
    index++;
  });
}
$("duplicate").onclick = () => insert(frames[index]);
$("add").onclick = () => insert(empty());
$("remove").onclick = () => {
  if (frames.length > 1)
    edit(() => {
      frames.splice(index, 1);
      delays.splice(index, 1);
      index = Math.min(index, frames.length - 1);
    });
};
function move(to) {
  if (to >= 0 && to < frames.length)
    edit(() => {
      for (let a of [frames, delays]) a.splice(to, 0, a.splice(index, 1)[0]);
      index = to;
    });
}
$("left").onclick = () => move(index - 1);
$("right").onclick = () => move(index + 1);
$("reverse").onclick = () =>
  edit(() => {
    frames.reverse();
    delays.reverse();
    index = 0;
  });
$("delay").onchange = () => {
  let d = +$("delay").value;
  if ($("delay").reportValidity() && d) edit(() => (delays[index] = d));
};
$("apply").onclick = () => edit(() => delays.fill(delays[index]));
function choose(t) {
  tool = t;
  all("[data-tool]").forEach((b) =>
    b.classList.toggle("active", b.dataset.tool === t),
  );
}
all("[data-tool]").forEach((b) => (b.onclick = () => choose(b.dataset.tool)));
choose("Pen");
for (let c of "ffffff ff425c ff923d ffe459 baff67 32e6ad 51caff 5374ff b87aff ff6eba 000000".split(
  " ",
)) {
  const b = document.createElement("button");
  b.style.background = "#" + c;
  b.title = "#" + c;
  b.onclick = () => {
    $("ink").value = "#" + c;
    choose("Pen");
  };
  $("colors").append(b);
}
function remember() {
  historyStack.push([index, frames[index]]);
  if (historyStack.length > 50) historyStack.shift();
}
function commit() {
  frames[index] = capture(ctx);
  changed();
}
let last;
function stroke(e) {
  const r = panel.getBoundingClientRect(),
    x = Math.floor(((e.clientX - r.left) * 96) / r.width),
    y = Math.floor(((e.clientY - r.top) * 16) / r.height);
  if (x < 0 || y < 0 || x >= 96 || y >= 16) return;
  const color = (a, b) =>
    "#" +
    Array.from(ctx.getImageData(a, b, 1, 1).data.slice(0, 3), (v) =>
      v.toString(16).padStart(2, "0"),
    ).join("");
  if (tool === "Picker") {
    $("ink").value = color(x, y);
    choose("Pen");
    painting = false;
    return;
  }
  ctx.fillStyle = tool === "Eraser" ? "#000" : $("ink").value;
  if (tool === "Fill") {
    const target = color(x, y),
      q = [[x, y]];
    painting = false;
    if (target === ctx.fillStyle) return;
    while (q.length) {
      let [a, b] = q.pop();
      if (a < 0 || a >= 96 || b < 0 || b >= 16 || color(a, b) !== target)
        continue;
      ctx.fillRect(a, b, 1, 1);
      q.push([a - 1, b], [a + 1, b], [a, b - 1], [a, b + 1]);
    }
  } else {
    let [a, b] = last || [x, y],
      n = Math.max(1, Math.abs(x - a), Math.abs(y - b));
    for (let i = 0; i <= n; i++)
      ctx.fillRect(
        Math.round(a + ((x - a) * i) / n),
        Math.round(b + ((y - b) * i) / n),
        1,
        1,
      );
    last = [x, y];
  }
  commit();
}
panel.onpointerdown = (e) => {
  if (tab !== "draw") return;
  go(index);
  remember();
  painting = true;
  last = null;
  panel.setPointerCapture(e.pointerId);
  stroke(e);
};
panel.onpointermove = (e) => {
  if (painting) stroke(e);
};
panel.onlostpointercapture = () => (painting = false);
$("undo").onclick = () => {
  if (historyStack.length) {
    let [i, f] = historyStack.pop();
    frames[i] = f;
    go(i);
    changed();
  }
};
$("clear").onclick = () => {
  go(index);
  remember();
  ctx.fillStyle = "black";
  ctx.fillRect(0, 0, 96, 16);
  commit();
};
$("flip").onclick = () => {
  go(index);
  remember();
  ctx.save();
  ctx.scale(-1, 1);
  ctx.drawImage(thumb(frames[index]), -96, 0);
  ctx.restore();
  commit();
};
$("make").onclick = () => {
  const msg = $("message").value;
  if (
    !msg ||
    !+$("size").value ||
    !+$("rate").value ||
    !$("size").reportValidity() ||
    !$("rate").reportValidity()
  )
    return status("Enter a message, size and frame rate.");
  const c = thumb(empty()).getContext("2d", { willReadFrequently: true });
  c.font = "bold " + $("size").value + "px " + $("font").value;
  c.textBaseline = "middle";
  const width = Math.ceil(c.measureText(msg).width),
    mode = $("motion").selectedIndex,
    n = mode === 2 ? 1 : Math.min(500, width + 96);
  let data = { frames: [], delays: [] };
  for (let i = 0; i < n; i++) {
    c.fillStyle = $("bg").value;
    c.fillRect(0, 0, 96, 16);
    c.fillStyle = $("fg").value;
    let pos = Math.round((i * (96 + width)) / n);
    c.fillText(
      msg,
      mode === 2
        ? Math.max(0, Math.round((96 - width) / 2))
        : mode === 1
          ? pos - width
          : 96 - pos,
      8,
      mode === 2 ? 96 : width,
    );
    data.frames.push(capture(c));
    data.delays.push(Math.round(100 / +$("rate").value) * 10);
  }
  replace("Text", data, true);
};
$("drop").ondragover = (e) => e.preventDefault();
$("drop").ondrop = (e) => {
  e.preventDefault();
  $("file").files = e.dataTransfer.files;
};
$("load").onclick = async () => {
  let file = $("file").files[0];
  if (!file || file.size > 11000000)
    return status("Choose a file up to 11 MB.");
  let reader = new FileReader();
  reader.onload = async () =>
    replace(
      "Imported",
      await api("import", {
        mode: $("fit").value,
        file: reader.result.split(",")[1],
      }),
      true,
    );
  reader.readAsDataURL(file);
};
function download(url, ext) {
  let a = document.createElement("a");
  a.href = url;
  a.download = name + "." + ext;
  a.click();
}
$("png").onclick = () => download(panel.toDataURL(), "png");
$("download").onclick = async () =>
  download(
    "data:image/gif;base64," + (await api("export", { frames, delays })).gif,
    "gif",
  );
$("save").onclick = async () => {
  const n = prompt("New library name", name + "-copy");
  if (!n) return;
  const snapshot = JSON.stringify({ frames, delays });
  await api("save", { name: n, frames, delays });
  if (snapshot === JSON.stringify({ frames, delays })) {
    dirty = false;
    name = n;
    $("title").textContent = n;
  }
  status("Saved " + n);
  await library(false);
};
$("light").oninput = () => ($("percent").textContent = $("light").value + "%");
function slotWarning() {
  const slot = +$("slot").value;
  const entry = records[slot];
  $("warning").textContent = !slot
    ? "0 plays without selecting a saved slot."
    : (entry ? "Last recorded: " + entry.label + ". " : "Contents unknown. ") +
      "Sending may overwrite slot " +
      slot +
      ".";
}
$("slot").oninput = slotWarning;
function duration(seconds) {
  const n = Math.ceil(seconds);
  return Math.floor(n / 60) + ":" + String(n % 60).padStart(2, "0");
}
function report({ stage, sent, total, elapsed }) {
  $("stage").textContent = stage;
  if (!total) return;
  const complete = stage === "Confirmed";
  const percent = complete
    ? 100
    : Math.min(99, Math.floor((100 * sent) / total));
  $("meter").value = percent;
  $("completion").textContent = percent + "%";
  const rate = elapsed > 0 ? sent / elapsed : 0;
  let stats =
    (sent / 1000).toFixed(1) + " / " + (total / 1000).toFixed(1) + " KB";
  if (rate > 0) {
    stats += " · " + (rate / 1000).toFixed(1) + " KB/s";
    if (complete) stats += "\nTransfer time " + duration(elapsed);
    else if (sent < total && elapsed >= 1)
      stats += "\nAbout " + duration((total - sent) / rate) + " left";
  }
  $("stats").textContent = stats;
}
async function upload(payload) {
  const stop = $("stopTransfer");
  stop.disabled = false;
  stop.hidden = true;
  let stopping = false;
  $("transfer").hidden = false;
  $("transfer").classList.remove("failed");
  $("meter").removeAttribute("value");
  $("completion").textContent = $("stats").textContent = "";
  report({ stage: "Preparing GIF" });
  status(payload.name);
  try {
    const response = await fetch(payload.entries ? "/program" : "/transfer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...payload, expectedAddress: $("device").textContent }),
    });
    if (!response.ok)
      throw Error("Upload request failed (" + response.status + ")");
    const reader = response.body
      .pipeThrough(new TextDecoderStream())
      .getReader();
    let pending = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done)
        throw Error(
          "Connection to Studio lost. Check the panel before retrying.",
        );
      const lines = (pending + value).split("\n");
      pending = lines.pop();
      for (const line of lines) {
        const event = JSON.parse(line);
        if (event.error) throw Error(event.error);
        if (event.id) {
          stop.hidden = false;
          stop.onclick = async () => {
            stopping = true;
            stop.disabled = true;
            $("stage").textContent = "Stopping…";
            try {
              await api("stop", { id: event.id });
            } catch (error) {
              if (stop.hidden) return;
              stopping = false;
              stop.disabled = false;
              status("Stop request failed. Try again.");
            }
          };
        }
        if (event.stopped) {
          $("stage").textContent = "Stopped";
          if (!$("meter").hasAttribute("value")) $("meter").value = 0;
          $("stats").textContent = $("stats").textContent.split("\n")[0];
        }
        if (event.done) return event;
        if (event.total && event.sent === event.total) stop.hidden = true;
        else if (stopping) continue;
        report(event);
      }
    }
  } catch (error) {
    $("transfer").classList.add("failed");
    $("stage").textContent =
      $("meter").value === 100
        ? "Panel confirmed · check status"
        : "Upload interrupted";
    if (!$("meter").hasAttribute("value")) $("meter").value = 0;
    throw error;
  } finally {
    stop.hidden = true;
    stop.onclick = null;
  }
}

function showBrightness(level) {
  $("lastBrightness").textContent = level == null
    ? "Panel brightness unknown"
    : `Last sent by Studio · ${level}%`;
}

async function device(op, params = {}) {
  const slot = +$("slot").value;
  if (
    op === "upload" &&
    (!$("slot").reportValidity() ||
      (slot && !confirm("Write to slot " + slot + "?")))
  )
    return;
  setPanelBusy(true);
  if (op !== "upload") {
    $("transfer").hidden = true;
    status(op === "info" ? "Checking Bluetooth…" : `Applying ${op}…`);
  }
  try {
    const data =
      op !== "upload"
        ? await api(op, params)
        : await upload({
            frames,
            delays,
            slot,
            name: name + (dirty ? " (edited)" : ""),
            brightness: +$("light").value,
          });
    status(data.message);
    if (!data.stopped) showBrightness(data.lastBrightness);
    if (op === "upload" && !data.stopped && slot) await refreshSlots();
  } catch (error) {
    status(error.message);
  } finally {
    setPanelBusy(false);
  }
}
$("scan").onclick = async () => {
  setPanelBusy(true);
  $("picker").hidden = true;
  $("scanStatus").textContent = "Scanning for 10 seconds…";
  try {
    const { devices } = await api("scan");
    const options = Object.entries(devices).map(
      ([address, label]) => new Option(label + " · " + address, address),
    );
    $("panels").replaceChildren(...options);
    $("picker").hidden = !options.length;
    $("scanStatus").textContent = options.length
      ? "Choose your LED panel."
      : "No panels found. Check power and disconnect the phone app.";
  } catch (error) {
    $("scanStatus").textContent = error.message;
  } finally {
    setPanelBusy(false);
  }
};
$("connect").onclick = async () => {
  setPanelBusy(true);
  $("scanStatus").textContent = "Checking panel size…";
  try {
    const result = await api("connect", { address: $("panels").value });
    showBrightness(result.lastBrightness);
    $("picker").hidden = true;
    $("scanStatus").textContent = result.message + " · Selected for this session";
    if ($("device").textContent !== result.address) {
      $("device").textContent = result.address;
      $("slot").value = 0;
      $("orientation").value = "";
      $("programRows").replaceChildren();
      $("programMessage").textContent = "";
      programReady = false;
      await refreshSlots();
    }
  } catch (error) {
    $("scanStatus").textContent = error.message;
  } finally {
    setPanelBusy(false);
  }
};
$("check").onclick = () => device("info");
$("applyBrightness").onclick = () =>
  device("brightness", { brightness: $("light").valueAsNumber });
$("applyOrientation").onclick = () => {
  const select = $("orientation");
  if (select.reportValidity())
    return device("orientation", { orientation: Number(select.value) });
};
$("send").onclick = () => device("upload");
$("reloadLibrary").onclick = async () => {
  $("reloadLibrary").disabled = true;
  try {
    await library(false);
  } finally {
    $("reloadLibrary").disabled = false;
  }
};
async function library(first) {
  const config = await api("library");
  if (first) {
    $("device").textContent = config.address;
    if (!config.address) $("scanStatus").textContent = "Scan to choose a panel.";
    $("light").value = config.brightness;
    showBrightness(config.lastBrightness);
    $("light").oninput();
  }
  $("tiles").replaceChildren();
  const names = config.names.sort(
    (a, b) => Number(b === "cityscape") - Number(a === "cityscape"),
  );
  libraryNames = names;
  $("savedCount").textContent = "Saved on this computer (" + names.length + ")";
  $("slotTitle").replaceChildren(
    new Option("Choose a saved animation", ""),
    ...names.map((n) => new Option(n, n)),
  );
  for (const n of names) {
    const b = document.createElement("button");
    b.dataset.name = n;
    b.textContent = n;
    const details = document.createElement("small");
    const slots = document.createElement("small");
    slots.className = "slotTag";
    b.append(details, slots);
    $("tiles").append(b);
    b.onclick = async () => replace(n, await api("load", { name: n }));
    b.classList.toggle("active", name === n);
    try {
      let data = await api("load", { name: n });
      const seconds = data.delays.reduce((sum, d) => sum + d, 0) / 1000;
      details.textContent =
        data.frames.length === 1
          ? "Still image"
          : data.frames.length +
            " frames · " +
            Number(seconds.toFixed(2)) +
            " s";
      b.prepend(thumb(data.frames[Math.floor(data.frames.length / 3)]));
      if (first && n === names[0] && !dirty && name === "Untitled")
        replace(n, data);
    } catch {
      details.textContent = "Unable to load";
      b.disabled = true;
    }
  }
  await refreshSlots();
}
let libraryNames = [];
let programReady = false;
let panelBusy = false;
select("library");
replace("Untitled", { frames: [empty()], delays: [100] });
library(true);

let records = {};
function slotState() {
  const entry = records[$("target").value];
  $("slotState").textContent = entry
    ? entry.label + " · " + entry.source
    : "Unknown · No record for this slot";
}
$("target").oninput = slotState;
async function refreshSlots() {
  records = await api("slots");
  slotState();
  $("records").replaceChildren();
  const entries = Object.entries(records);
  if (!programReady && libraryNames.length) {
    // Seed once from local history. Subsequent refreshes preserve edits.
    const known = entries.filter(
      ([n, r]) => +n <= 100 && libraryNames.includes(r.label),
    );
    const lastProgram = known
      .filter(([, r]) => r.source === "Program upload")
      .sort((a, b) => a[1].date.localeCompare(b[1].date));
    let savedOrder;
    try {
      savedOrder = JSON.parse(
        localStorage.getItem("program:" + $("device").textContent),
      );
    } catch {
      /* History still works without browser storage. */
    }
    if (
      Array.isArray(savedOrder) &&
      savedOrder.length &&
      savedOrder.every(
        (item) =>
          records[item.slot]?.label === item.name &&
          libraryNames.includes(item.name),
      )
    ) {
      for (const item of savedOrder) addEntry(item.slot, item.name, item.repeats);
    } else {
      for (const [n, r] of lastProgram.length ? lastProgram : known)
        addEntry(+n, r.label);
    }
    if (!$("programRows").children.length) {
      addEntry(1);
      addEntry(2);
    }
    programReady = true;
    $("programEditor").disabled = panelBusy;
  }
  for (const select of all("#programRows select"))
    fillOptions(select, select.value);

  $("slotSummary").textContent = entries.length
    ? "Panel history by title · " +
      entries.map(([n, r]) => "Slot " + n + " — " + r.label).join(" · ")
    : "No panel slots recorded. Use Slots to note content already on your display.";
  if (!entries.length)
    $("records").textContent = "No slot history for this panel yet.";
  slotWarning();
  for (const b of all("#tiles button")) {
    const matches = entries.filter(([, r]) => r.label === b.dataset.name);
    b.querySelector(".slotTag").textContent = matches
      .map(
        ([n, r]) =>
          "Slot " + n + (r.source === "Manual" ? " (note)" : " (upload)"),
      )
      .join(" · ");
  }
  for (const [number, entry] of Object.entries(records)) {
    const row = document.createElement("div");
    row.className = "row";
    const pick = document.createElement("button");
    pick.textContent = "Slot " + number;
    pick.onclick = () => {
      $("target").value = number;
      slotState();
    };
    const label = document.createElement("b");
    label.textContent = entry.label;
    const info = document.createElement("small");
    info.textContent =
      entry.source + " · " + new Date(entry.date).toLocaleString();
    row.append(pick, label, info);
    $("records").append(row);
  }
}
$("linkSlot").onclick = async () => {
  const slot = +$("target").value,
    label = $("slotTitle").value;
  if (!$("target").reportValidity()) return;
  if (!label) {
    $("slotTitle").focus();
    return status("Choose an animation to record.");
  }
  if (
    records[slot] &&
    !confirm("Replace the local record for slot " + slot + "?")
  )
    return;
  await api("note", { slot, label });
  await refreshSlots();
  status("Local note saved. Panel unchanged.");
};
$("noteSlot").onclick = async () => {
  if (!$("target").reportValidity()) return;
  const slot = +$("target").value;
  const label = prompt(
    "Local note only. Enter a title or Empty. Leave blank to forget this record.",
    records[slot]?.label || "",
  );
  if (label === null) return;
  await api("note", { slot, label });
  await refreshSlots();
};
$("showSlot").onclick = async () => {
  if (!$("target").reportValidity()) return;
  setPanelBusy(true);
  status("Requesting playback…");
  try {
    status((await api("show", { slot: +$("target").value })).message);
  } finally {
    setPanelBusy(false);
  }
};

function setPanelBusy(value) {
  panelBusy = value;
  for (const id of [
    "showSlot",
    "check",
    "scan",
    "panels",
    "connect",
    "send",
    "light",
    "applyBrightness",
    "orientation",
    "applyOrientation",
    "linkSlot",
    "noteSlot",
  ])
    $(id).disabled = value;
  $("programEditor").disabled = value || !programReady;
}
function fillOptions(select, value) {
  select.replaceChildren(
    new Option("Choose animation", ""),
    ...libraryNames.map((n) => new Option(n, n)),
  );
  select.value = value;
}
function addEntry(slot, title = "", repeats) {
  const row = document.createElement("div");
  row.className = "row";
  const number = document.createElement("input");
  Object.assign(number, {
    name: "slot",
    type: "number",
    min: 1,
    max: 100,
    required: true,
    value: slot,
  });
  const label = document.createElement("label");
  label.append("Slot ", number);
  const select = document.createElement("select");
  select.required = true;
  select.setAttribute("aria-label", "Program animation");
  fillOptions(select, title);
  const count = document.createElement("input");
  Object.assign(count, {
    name: "repeats",
    type: "number",
    min: 1,
    max: 1500,
    required: true,
    value: repeats ?? (slot === 2 ? 3 : 1),
  });
  number.onchange = () => {
    count.value = number.valueAsNumber === 2 ? 3 : 1;
  };
  const repeatLabel = document.createElement("label");
  repeatLabel.append("Repeat count ", count);
  row.append(label, select, repeatLabel);
  for (const [symbol, description, action] of [
    [
      "↑",
      "Move earlier",
      () => {
        if (row.previousElementSibling) row.previousElementSibling.before(row);
      },
    ],
    [
      "↓",
      "Move later",
      () => {
        if (row.nextElementSibling) row.nextElementSibling.after(row);
      },
    ],
    ["×", "Remove from list", () => row.remove()],
  ]) {
    const button = document.createElement("button");
    button.textContent = symbol;
    button.title = description;
    button.setAttribute("aria-label", description);
    button.onclick = action;
    row.append(button);
  }
  $("programRows").append(row);
}
$("addProgram").onclick = () => {
  const slots = new Set([...all("#programRows [name=slot]")].map((el) => +el.value));
  let n = 1;
  while (slots.has(n)) n++;
  if (n <= 100) addEntry(n);
};
$("sendProgram").onclick = async () => {
  const entries = [];
  for (const row of $("programRows").children) {
    const slot = row.querySelector("[name=slot]"),
      repeats = row.querySelector("[name=repeats]"),
      select = row.querySelector("select");
    if (!slot.reportValidity() || !select.reportValidity() || !repeats.reportValidity()) return;
    entries.push({ slot: +slot.value, name: select.value, repeats: +repeats.value });
  }
  if (
    !entries.length ||
    new Set(entries.map((item) => item.slot)).size !== entries.length
  ) {
    $("programMessage").textContent =
      "Choose at least one animation and a unique slot for each.";
    return;
  }
  const summary = entries
    .map((item) => `Slot ${item.slot} · ${item.name} × ${item.repeats}`)
    .join("\n");
  if (
    !confirm(
      "Replace the panel’s program list and overwrite these slots in order?\n\n" +
        summary +
        "\n\nProgram uploads cannot be stopped midway.",
    )
  )
    return;
  setPanelBusy(true);
  $("programMessage").textContent =
    "Sending program… Keep the display powered on.";
  try {
    const result = await upload({
      name: "Program List",
      entries,
      confirmed: true,
    });
    try {
      localStorage.setItem(
        "program:" + $("device").textContent,
        JSON.stringify(entries),
      );
    } catch {
      /* Do not report a completed transfer as failed. */
    }
    $("programMessage").textContent = result.message;
    status(result.message);
  } catch (error) {
    $("programMessage").textContent = error.message;
    status(error.message);
  } finally {
    setPanelBusy(false);
    await refreshSlots();
  }
};
