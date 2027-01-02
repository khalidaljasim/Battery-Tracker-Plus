import {
  bounded, presence, pollSummary, quarterHours, crankSummary, crankSchedule,
  groupSensors, chargingPreview,
  loaded,
  request,
  identity,
  navigate,
  viewPath,
} from "./session.mjs?v=bb2d32383031fa6d";
const $ = (id) => document.getElementById(id);
const query = new URLSearchParams(location.search);
const detail = document.body.dataset.page === "detail";
const ha = () => parent.document.querySelector("home-assistant")?.hass;
const known = (v) =>
  ![null, undefined, "", "unknown", "unavailable"].includes(v);
const display = (v) => (known(v) ? String(v).replaceAll("_", " ") : "—");
const stamp = (t) =>
  known(t) && Number.isFinite(new Date(t).getTime())
    ? new Date(t).toLocaleString(undefined, { timeZone: ha().config.time_zone })
    : "—";
const flag = (v) => (v === true ? "Yes" : v === false ? "No" : "Unknown");
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function svg(width, height) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  node.setAttribute("viewBox", "0 0 " + width + " " + height);
  node.setAttribute("aria-hidden", "true");
  return node;
}
function shape(node, tag, attrs) {
  const s = document.createElementNS(node.namespaceURI, tag);
  for (const [k, v] of Object.entries(attrs)) s.setAttribute(k, v);
  node.append(s);
}
function row(root, label, value) {
  const line = el("div", null, "row");
  line.append(el("span", label), el("b", display(value)));
  root.append(line);
}
function status(message, error = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", error);
}
const paths = {
  history: "M3 12a9 9 0 1 0 3-7L3 8m0-5v5h5m4-1v6l4 2",
  battery: "M3 6h17v12H3ZM23 10v4M8 12h7m-4-3v6",
  radio: "M6 6l12 12-6 4V2l6 4L6 18",
  bars: "M3 21V3m0 18h18M7 17v-4m5 4V6m5 11V9",
  inbox: "M3 14l3-10h12l3 10v6H3Zm0 0h6l1 2h4l1-2h6",
  gear: "M5 3v18m7-18v18m7-18v18M2 8h6m1 8h6m1-9h6",
};
function section(key, title, subtitle) {
  const wrap = el("details"),
    head = el("summary"),
    words = el("span", title),
    icon = svg(24, 24);
  icon.setAttribute("width", 26);
  shape(icon, "path", {
    d: paths[key],
    stroke: "currentColor",
    "stroke-width": 1.7,
    fill: "none",
    "stroke-linejoin": "round",
    "stroke-linecap": "round",
  });
  words.append(el("small", subtitle));
  head.append(icon, words);
  const body = el("div", null, "body");
  wrap.dataset.area = title;
  wrap.append(head, body);
  $("tools").append(wrap);
  return body;
}
function field(root, title, type, values = []) {
  const label = el("label", title),
    input = el(type === "select" ? "select" : "input");
  if (type === "select")
    for (const [value, name] of values) input.add(new Option(name, value));
  else input.type = type;
  label.append(input);
  root.append(label);
  return input;
}
function note(root, message) {
  root.append(el("p", message));
}
function output(root) {
  const out = el("div");
  out.setAttribute("aria-live", "polite");
  root.append(out);
  return out;
}
let selected,
  updating = false,
  redraw = [];
const pending = parent[Symbol.for("bm7-console-rc3")] ||= new Map();
let pollEntity, serial = 0;
function radioBusy() {
  return presence(ha()?.states?.[pollEntity], ha()?.connected !== false).busy;
}
function gates() {
  for (const panel of document.querySelectorAll("[data-area]")) {
    const key = selected + "/" + panel.dataset.area;
    const job = pending.get(key);
    if (job && job.until < Date.now()) pending.delete(key);
    const blocked = pending.has(key) || (panel.dataset.area === "Tracker reads" && radioBusy());
    for (const e of panel.querySelectorAll("input,select,button")) e.disabled = (blocked && !e.classList.contains("test-back")) || e.dataset.profileBlocked === "true";
  }
  $("refresh").disabled = updating;
}
function button(root, label, action) {
  const b = el("button", label);
  b.onclick = async () => {
    const id = selected, panel = b.closest("[data-area]"), area = panel.dataset.area;
    const key = id + "/" + area;
    if (document.querySelector(".confirm") || !id || pending.has(key) || updating || (area === "Tracker reads" && radioBusy())) return;
    const job = {until: Date.now() + 70000}, token = ++serial;
    pending.set(key, job);
    const current = () => window.frameElement !== null && id === selected && panel.isConnected && pending.get(key) === job && Date.now() < job.until;
    const message = el("small", "Waiting for Home Assistant…", "job");
    panel.querySelector(".job")?.remove();
    b.after(message);
    const start = Date.now();
    const timer = setInterval(() => {
      if (Date.now() >= job.until) {
        clearInterval(timer);
        if (pending.get(key) === job) pending.delete(key);
        message.textContent = "Request expired. Check saved status before retrying.";
        gates();
        return;
      }
      message.textContent = "Waiting · " + Math.round((Date.now()-start)/1000) + " s";
    }, 1000);
    gates();
    status("Checking " + label.toLowerCase() + "…");
    try {
      const result = await action(async (name, data) => {
        if (!current()) throw Error("View changed.");
        job.until = Date.now() + (name === "tracker_setup" ? (data.action === "apply" ? 1130000 : 90000) : name === "read_tracker" ? (data?.synchronize ? 1130000 : 155000) : 50000);
        const response = await request(ha(), id, name, data, current);
        if (!current()) throw Error("View changed.");
        return response;
      });
      if (token === serial && panel.isConnected) status(result || "Updated from Home Assistant.");
      message.remove();
    } catch (e) {
      message.textContent = (e.message || "Request failed.") + " Check saved status before retrying.";
      message.classList.add("error");
      if (token === serial && panel.isConnected) status(message.textContent, true);
    } finally {
      clearInterval(timer);
      if (pending.get(key) === job) pending.delete(key);
      gates();
    }
  };
  root.append(b);
  return b;
}
function link(root, text, path) {
  const a = el("a", text);
  a.href = path;
  root.append(a);
  return a;
}
function trendPanel(sensors) {
  const area = el("section", null, "trends");
  const end = Math.floor(Date.now() / 900000) * 900000;
  const heading = el("header");
  heading.append(
    el("h2", "Last 24 hours"),
    el("small", "HA recorder · 15 min averages"),
  );
  const charts = el("div", null, "charts");
  area.append(heading, charts);
  $("cards").append(area);
  const series = [
    ["voltage", "Voltage", "V"],
    ["percentage", "Charge", "%"],
    [
      "temperature",
      "Temperature",
      ha().states[sensors.get("temperature")]?.attributes.unit_of_measurement,
    ],
  ];
  const ids = series.map(([key]) => sensors.get(key)).filter(Boolean);
  const units = series[2][2];
  const options = ["°C", "°F"].includes(units)
    ? { units: { temperature: units } }
    : {};
  const foot = el("small", "Loading recorded values…");
  area.append(foot);
  if (!ids.length) {
    foot.textContent = "No recorder sensors available.";
    return;
  }
  bounded(ha().callWS({
      type: "recorder/statistics_during_period",
      start_time: new Date(end - 86400000).toISOString(),
      end_time: new Date(end).toISOString(),
      period: "5minute",
      types: ["mean"],
      statistic_ids: ids,
      ...options,
    }))
    .then((data) => {
      if (!area.isConnected) return;
      for (const [key, title, unit] of series) {
        const panel = el("article", null, "trend " + key);
        const values = quarterHours(data[sensors.get(key)] || [], end);
        const valid = values.filter(Number.isFinite);
        const name = el("h3", title);
        const sensor = sensors.get(key);
        if (sensor) {
          const more = el("button", title);
          more.setAttribute("aria-label", title + " sensor details");
          more.onclick = () =>
            parent.document
              .querySelector("home-assistant")
              ?.dispatchEvent(
                new parent.CustomEvent("hass-more-info", {
                  detail: { entityId: sensor },
                  bubbles: true,
                  composed: true,
                }),
              );
          name.replaceChildren(more);
        }
        panel.append(name);
        if (!valid.length || !unit) {
          note(panel, "No complete intervals");
          charts.append(panel);
          continue;
        }
        const low = Math.min(...valid),
          high = Math.max(...valid);
        const fmt = (n) => Number(n.toFixed(key === "voltage" ? 2 : 1));
        const label =
          (low === high ? fmt(low) : fmt(low) + " – " + fmt(high)) + " " + unit;
        panel.append(el("b", label));
        const graph = svg(288, 74);
        graph.setAttribute("preserveAspectRatio", "none");
        for (const [i, n] of values.entries()) {
          if (n === null) continue;
          const height =
            high === low ? 36 : 10 + (60 * (n - low)) / (high - low);
          const bar = document.createElementNS(graph.namespaceURI, "rect");
          for (const [k, v] of Object.entries({
            x: i * 3,
            y: 74 - height,
            width: 2.5,
            height,
            rx: 1,
            fill: "currentColor",
          }))
            bar.setAttribute(k, v);
          const tooltip = document.createElementNS(graph.namespaceURI, "title");
          tooltip.textContent =
            stamp(end - (96 - i) * 900000) + " · " + fmt(n) + " " + unit;
          bar.append(tooltip);
          graph.append(bar);
        }
        panel.append(graph);
        charts.append(panel);
      }
      foot.textContent =
        "Range of recorded averages through " +
        stamp(end) +
        ". Gaps are left blank.";
    })
    .catch(() => {
      charts.replaceChildren();
      foot.textContent =
        "Recorder history unavailable. Stored tracker events are separate.";
    });
}

function diagnosticRows(body, state, ok, fmt, poll) {
  body.replaceChildren();
  const data = poll?.attributes || {};
  const signal = fmt("rssi");
  const scanner = state("bluetooth_scanner")?.state;
  const clean =
    typeof scanner === "string"
      ? scanner.replace(/\(?\s*(?:[a-f0-9]{2}[:-]?){6}\s*\)?/gi, "").trim()
      : null;
  if (data.last_failure_at) {
    row(body, "Last poll failure", stamp(data.last_failure_at));
    row(body, "Failure stage", display(data.last_failure_stage));
    row(body, "Reason", data.last_failure_reason);
    for (const e of Array.isArray(data.poll_errors) ? data.poll_errors : []) {
      if (e.scanner && data.poll_errors.length > 1)
        row(body, "Scanner rank " + e.scanner + " · " + display(e.stage), e.error);
    }
  }
  if (data.recovered_at) row(body, "Last recovery", stamp(data.recovered_at));
  row(body, "Last signal", signal);
  row(body, "Scanner", ok ? clean : null);
  row(
    body,
    "Firmware candidate",
    state("experimental_firmware_version_candidate")?.state,
  );
  row(body, "Last poll attempt", stamp(data.last_attempt));
  row(
    body,
    "Poll duration",
    Number.isFinite(data.last_duration_seconds)
      ? data.last_duration_seconds + " s"
      : null,
  );
  row(body, "Successful polls", data.successful_polls);
  row(body, "Failed polls", data.failed_polls);
  row(body, "Consecutive failures", data.consecutive_failures);
  row(
    body,
    "Success rate",
    Number.isFinite(data.success_rate) ? data.success_rate + "%" : null,
  );
  note(
    body,
    "Poll totals include earlier sessions. A successful poll does not imply a continuous Bluetooth connection.",
  );
}

function profilePanel(sensors) {
  const panel = section(
    "gear",
    "Battery settings and alarms",
    "Local profile, calibration and notifications",
  );
  const values = el("div");
  panel.append(values);
  redraw.push(() => {
    values.replaceChildren();
    row(
      values,
      "Saved profile",
      ha().states[sensors.get("experimental_saved_app_profile_label")]?.state,
    );
    row(
      values,
      "Application",
      ha().states[sensors.get("experimental_saved_app_application_label")]
        ?.state,
    );
  });
  note(
    panel,
    "Choose the gear beside this tracker, then Battery settings. Local changes do not program the tracker.",
  );
  link(
    panel,
    "Open BM7 settings",
    "/config/integrations/integration/bm7",
  ).target = "_top";
}

function card({ name, path }, sensors) {
  const box = el("article"),
    heading = el("header"),
    badge = el("span", null, "badge");
  if (detail) {
    const title = el("div"),
      bike = svg(72, 48);
    title.append(
      el("small", "MICASA"),
      el("h2", name),
      el("span", "Antigravity Battery Tracker Plus"),
    );
    shape(bike, "path", {
      d: "M3 31a10 10 0 1 0 20 0 10 10 0 1 0-20 0M49 31a10 10 0 1 0 20 0 10 10 0 1 0-20 0M13 31L31 29L40 17M59 31L46 6H39M47 9L58 13V17H51M7 11L21 13L26 17Q36 6 47 14L40 29L34 33H27L20 19L6 15Z",
      stroke: "currentColor",
      "stroke-width": 3.8,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      fill: "none",
    });
    heading.append(title, bike);
  } else heading.append(el("h2", name), badge);
  const body = el("div"),
    nav = el("nav");
  let diagnostic;
  if (detail) {
    $("cards").append(heading);
    const overview = el("header");
    overview.append(el("h3", "Battery overview"), badge);
    box.append(overview, body);
    $("toolbar").replaceChildren(nav, $("refresh"));
  } else box.append(heading, body, nav);
  $("cards").append(box);
  const route = detail ? viewPath : path;
  if (route) {
    const a = link(
      nav,
      detail ? "‹  All trackers" : "Tracker details  ›",
      route,
    );
    a.target = "_top";
    a.addEventListener("click", (e) => navigate(e, route));
  }
  if (!detail) {
    const settings = link(
      nav,
      "Settings",
      "/config/integrations/integration/bm7",
    );
    settings.target = "_top";
  }
  redraw.push(() => {
    const state = (k) => ha().states[sensors.get(k)];
    const poll = state("poll_outcome");
    const summary = pollSummary(poll, ha().connected !== false);
    const ok = summary.reporting;
    const fmt = (k) =>
      ok && known(state(k)?.state)
        ? state(k).state + " " + (state(k).attributes.unit_of_measurement || "")
        : "—";
    const soc = Number(state("percentage")?.state);
    const valid =
      ok && known(state("percentage")?.state) && soc >= 0 && soc <= 100;
    badge.textContent = summary.status;
    badge.dataset.status = summary.status;
    const hero = el("div", null, "hero"),
      gauge = el("div", null, "gauge"),
      ring = svg(110, 110);
    shape(ring, "circle", { cx: 55, cy: 55, r: 47 });
    if (valid && soc > 0)
      shape(ring, "circle", {
        cx: 55,
        cy: 55,
        r: 47,
        pathLength: 100,
        "stroke-dasharray": soc + " 100",
      });
    gauge.append(ring, el("b", valid ? Math.round(soc) + "%" : "—"));
    gauge.setAttribute("aria-label", "State of charge");
    const readings = el("div", null, "readings");
    readings.append(
      el("small", "Voltage"),
      document.createTextNode(fmt("voltage")),
      el("small", "Temperature"),
      document.createTextNode(fmt("temperature")),
    );
    hero.append(gauge, readings);
    const info = presence(poll, ha().connected !== false), a = poll?.attributes || {};
    const live = el("div", null, "link-state");
    if (summary.status !== info.link) row(live, "Bluetooth", info.link);
    if (!a.ble_state && ha().connected !== false)
      note(live, "Live link status needs the RC3 integration.");
    if (summary.status !== "Reporting") row(live, "Telemetry", ok ? "Reporting" : info.label);
    if (summary.ageText) row(live, ok ? "Reading age" : "Last known reading", summary.ageText);
    if (summary.reason) note(live, summary.reason + ". Waiting for scheduled recovery.");
    if (info.busy) row(live, "Operation", display(a.operation) + " · " + info.elapsed + " s");
    if (info.recent) row(live, "Nearby signal", a.advertisement_rssi + " dBm" +
      (a.advertisement_rssi <= -85 ? " · weak" : ""));
    else if (known(state("rssi")?.state))
      row(live, "Last poll signal", state("rssi").state + " dBm" + (Number(state("rssi").state) <= -85 ? " · weak" : ""));
    if (!a.restored && a.next_poll_seconds && a.last_attempt && !info.busy && ha().connected !== false) {
      const remaining = Math.ceil(a.next_poll_seconds - (Date.now() - Date.parse(a.last_attempt))/1000);
      row(live, "Next poll · estimate", remaining > 0 ? remaining + " s" : "Due");
    }
    live.dataset.level = info.link === "Connected" || (info.label === "Available" && !info.busy) ? "good" :
      info.label === "Unreachable" ? "bad" : "waiting";
    body.replaceChildren(live, hero);
    const label = ok ? state("state")?.state : null;
    row(body, "Reported status", label?.toLowerCase() === "ok" ? "OK" : label);

    row(
      body,
      "Last successful reading",
      stamp(
        poll?.attributes.last_success || state("last_successful_poll")?.state,
      ),
    );
    if (detail) diagnosticRows(diagnostic, state, ok, fmt, poll);
  });
  if (detail) {
    trendPanel(sensors);
    $("tools").append(el("h3", "History and test results", "group-title"));
    calendar();
    events();
    $("tools").append(el("h3", "Tracker and Bluetooth", "group-title"));
    profilePanel(sensors);
    diagnostic = section(
      "radio",
      "Communication history",
      "Signal, firmware and polling statistics",
    );
    $("tools").append(el("h3", "Advanced controls", "group-title"));
    inbox();
    controls();
  }
}
function plot(root, points, unit) {
  const good = points.filter((p) => Number.isFinite(p.value));
  if (!good.length) {
    note(root, "No eligible samples in this period.");
    return;
  }
  const values = good.map((p) => p.value),
    min = Math.min(...values),
    max = Math.max(...values);
  const start = Date.parse(good.at(-1).timestamp),
    end = Date.parse(good[0].timestamp);
  const graph = svg(300, 100);
  graph.classList.add("plot");
  let last;
  for (const point of points) {
    if (!Number.isFinite(point.value)) {
      last = null;
      continue;
    }
    const t = Date.parse(point.timestamp);
    const x = 10 + (280 * (t - start)) / (end - start || 1),
      y = max === min ? 50 : 90 - (80 * (point.value - min)) / (max - min);
    if (last && last.t - t === 120000)
      shape(graph, "line", {
        x1: last.x,
        y1: last.y,
        x2: x,
        y2: y,
        stroke: "currentColor",
        "stroke-width": 1.7,
      });
    shape(graph, "circle", { cx: x, cy: y, r: 1.65, fill: "currentColor" });
    last = { t, x, y };
  }
  root.append(graph);
  row(root, "Shown range", min + " – " + max + " " + unit);
  note(
    root,
    stamp(start) + " – " + stamp(end) + " · " + good.length + " samples",
  );
}
function calendar() {
  const body = section(
    "bars",
    "Battery history",
    "Day view, voltage, charge and temperature",
  );
  const day = field(body, "Day in Home Assistant time", "date");
  const tz = ha().config.time_zone;
  day.value = new Intl.DateTimeFormat("sv-SE", { timeZone: tz }).format(
    new Date(),
  );
  const series = field(body, "Measurement", "select", [
    ["voltage", "Voltage"],
    ["soc", "State of charge"],
    ["temperature", "Temperature"],
  ]);
  const load = async (call, before) => {
    if (!day.value) throw Error("Choose a day.");
    const args = {
      day: day.value,
      month: day.value.slice(0, 7),
      series: series.value,
    };
    if (before) args.before = before;
    const result = await call("history_calendar", args);
    const summary = result.days.find((r) => r.date === day.value);
    out.replaceChildren();
    row(
      out,
      "Eligible / held",
      summary.eligible_count + " / " + summary.excluded_count,
    );
    row(out, "Low voltage observed", flag(summary.low_voltage_candidate));
    row(
      out,
      "High temperature observed",
      flag(summary.high_temperature_candidate),
    );
    row(out, "Voltage threshold reached", flag(summary.apk_battery_vol_status));
    plot(
      out,
      result.points,
      { temperature: "°C", voltage: "V", soc: "%" }[series.value],
    );
    note(
      out,
      "Candidate timestamps · " +
        result.timezone +
        ". Daily flags depend on available samples and historical profile evidence.",
    );
    if (result.next_before)
      button(out, "Older samples", (c) => load(c, result.next_before));
  };
  button(body, "Show day", (c) => load(c));
  const out = output(body);
  day.onchange = series.onchange = () => out.replaceChildren();
}
function crankPlot(root, decoded, profile) {
  root.replaceChildren();
  const samples = decoded?.curve_samples_raw;
  const good = v => Number.isInteger(v) && v > 0 && v < 4095;
  const values = Array.isArray(samples) ? samples.filter(good) : [];
  if (values.length < 2) return note(root, "Insufficient stored samples.");
  const low = Math.min(...values), high = Math.max(...values);
  const volts = profile?.nominal_voltage;
  const canTime = [12,24].includes(volts) && Array.isArray(decoded.apk_curve_voltage_candidate_v);
  const mode = canTime ? field(root, "Curve view", "select", [
    ["app","App time scale"], ["raw","Original sample order"],
  ]) : null;
  const target = output(root);
  const draw = () => {
    target.replaceChildren();
    const timed = mode?.value === "app";
    // The Android getter removes one further zero from the stored copy.
    const points = timed ? [...decoded.apk_curve_voltage_candidate_v] : samples.map(v => good(v) ? v/100 : null);
    if (timed && points.includes(0)) points.splice(points.indexOf(0), 1);
    const floor = timed ? (volts === 24 ? 8 : 0) : Math.max(0, Math.floor(low/100)-1);
    const step = timed ? (volts === 24 ? 4 : 3) : Math.max(1, Math.ceil((high/100-floor)/6));
    const chart = svg(336, 186);
    chart.classList.add("plot","crank-chart");
    chart.removeAttribute("aria-hidden");
    chart.setAttribute("role","img");
    chart.setAttribute("aria-label", timed ? "Cranking voltage on the Android 0 to 6 second display scale" : "Cranking voltage by original sample position");
    const label = (x,y,text,anchor) => {
      shape(chart,"text",{x,y,"text-anchor":anchor,fill:"currentColor","font-size":12});
      chart.lastChild.textContent = text;
    };
    for (let n=0;n<=6;n++) {
      const y=155-n*23, x=43+n*46;
      shape(chart,"line",{x1:43,x2:319,y1:y,y2:y,stroke:"currentColor",opacity:.2});
      shape(chart,"line",{x1:x,x2:x,y1:17,y2:155,stroke:"currentColor",opacity:.2});
      label(36,y+4,(floor+step*n)+" V","end");
      if (timed) label(x,175,n+"s","middle");
    }
    if (!timed) label(181,175,"Sample order","middle");
    let path="", join=false, clipped=false;
    const valid = v => Number.isFinite(v) && v > 0 && v < 40.95;
    points.forEach((v,i) => {
      if (!valid(v)) {join=false;return;}
      const x=43+276*(timed ? Math.min(1,(i+1)/600) : i/(points.length-1));
      const y=155-23*Math.max(0,Math.min(6,(v-floor)/step));
      if (v<floor || v>floor+6*step || (timed && i>=600)) clipped=true;
      path+=(join?"L":"M")+x+" "+y+" ";
      if (!join && !valid(points[i+1])) shape(chart,"circle",{cx:x,cy:y,r:2,fill:"currentColor"});
      join=true;
    });
    shape(chart,"path",{d:path,stroke:"currentColor","stroke-width":2,fill:"none"});
    target.append(chart);
    row(target,"Voltage range",low/100+" – "+high/100+" V");
    note(target,timed ? "Android display spacing · 0.01 s per point. Physical timing unverified." : "Original positions · gaps left blank.");
    if (clipped) note(target,"Values beyond the axes are clipped. See original sample order.");
  };
  if (mode) mode.onchange=draw;
  draw();
}
function meter(root, title, value, unit, gauge) {

  const pane=el("div",null,"event-meter");
  root.append(pane);
  pane.dataset.tone = unit === "mV" ? "orange" : title.startsWith("High-speed") ? "green" : "blue";
  if (!Number.isFinite(value)) {
    row(pane, title, "—");
    pane.append(el("div", null, "meter-track"));
    return;
  }
  row(pane,title,value+" "+unit);
  if (!Number.isFinite(gauge?.percent)) {
    if (unit === "V" && value >= 0) {
      const scale = Math.max(18, Math.ceil(value/18)*18);
      const bar = el("div",null,"voltage-scale");
      const mark = el("span");
      mark.style.width = value/scale*100+"%";
      bar.append(mark);
      pane.append(bar,el("small","0–"+scale+" V · Measurement only"));
    }
    return;
  }
  pane.dataset.band=gauge.band;
  const track=el("div",null,"meter-track");
  track.setAttribute("aria-hidden","true");
  const fill=el("div",null,"meter-fill");
  fill.style.width=Math.max(0,Math.min(100,gauge.percent))+"%";
  track.append(fill);
  const bounds=gauge.limits_v;
  if (bounds) track.append(el("span",null,"meter-range"));
  pane.append(track);
  const band={normal:"Normal",high:"High",low:"Low"}[gauge.band] || "Unknown";
  pane.append(el("small",band+(bounds ? " · Standard range "+bounds[0]+" to below "+bounds[1]+" V" : " · App ripple scale")));
}
function eventCard(root,record,type,revision) {
  const card=el("section",null,"event-card");
  root.append(card);
  const crank=type==="cranking";
  const d=record.decoded_summary;
  card.append(el("small","Received "+stamp(record.received_at)));
  if (record.source === "guided_notification") note(card, "Guided charging test · Final response received during the ripple step. The time shown is when Home Assistant received it.");
  if (record.source === "passive_notification") note(card, "Received during a Bluetooth connection. Test time and completion are unverified.");
  if (record.source === "imported_response") note(card, "Imported final response. The date shown is the receipt time.");
  const verdict={voltage_ok:"OK",voltage_low:"low",voltage_high:"high"}[record.status_label_candidate];
  const headline=el("h3",(crank?"Cranking":"Charging")+(verdict?" voltage "+verdict:" result"));
  headline.dataset.verdict=verdict || "unknown";
  card.append(headline);
  if (record.conflicting_event_candidate) note(card,"Conflicting results · order unknown");
  const report=output(card);
  let waveform, drawCurve;
  function paint(display) {
    report.replaceChildren();
    const profile=display?.profile, g=display?.gauges || {};
    if (profile) report.append(el("small",(profile.source==="capture"?"Saved profile":"One-time comparison")+" · "+profile.nominal_voltage+" V "+(profile.battery_type===1?"Lead-acid":"LiFePO4")));
    if (crank) {
      row(report,"Cranking time",Number.isFinite(d.duration_ms)?d.duration_ms+" ms":null);
      report.lastChild.classList.add("crank-time");
      meter(report,"Cranking voltage",d.voltage_v,"V",g.voltage_v);
      if (Number.isFinite(d.curve_min_v)) row(report,"Curve minimum",d.curve_min_v+" V");
      if (record.device_timestamp_candidate_utc) row(report,"Device time candidate",stamp(record.device_timestamp_candidate_utc));
      if (record.id && d.curve_raw_sample_count>1) {
        const target=el("div");
        drawCurve = () => {
          if (waveform === undefined) target.textContent = "Loading waveform…";
          else if (!waveform) target.textContent = "Waveform unavailable. Reopen the result to retry.";
          else crankPlot(target, waveform, profile);
        };
        drawCurve();
        report.append(target);
      } else note(report,"No stored waveform.");
    } else {
      meter(report,"Idle charging voltage",d.no_load_v,"V",g.no_load_v);
      meter(report,"High-speed charging voltage",d.load_v,"V",g.load_v);
      meter(report,"Diode ripple voltage",d.ripple_mv,"mV",g.ripple_mv);
    }
    if (!profile) note(report,"Voltage ranges need a supported test-time profile.");
  }
  paint(record.display);
  if (!record.profile_context && record.id && record.display) {
    const review=el("div",null,"event-review");
    const toggle=el("button","Compare with historical profile");
    toggle.onclick=()=>{review.hidden=!review.hidden;};
    review.hidden=true;
    card.append(toggle,review);
    note(review,"Use only a known 12 V or 24 V vehicle profile at test time. This comparison is temporary.");
    const setting=field(review,"Test-time profile","select",[
      ["","Choose profile"],["12-2","12 V LiFePO4"],["12-1","12 V lead-acid"],["24-2","24 V LiFePO4"],["24-1","24 V lead-acid"],
    ]);
    const proof=field(review,"Profile evidence","text");
    proof.maxLength=512;
    button(review,"Compare ranges",async send=>{
      if (!setting.value || !proof.value.trim()) throw Error("Choose a profile and enter its source.");
      const [nominal_voltage,battery_type]=setting.value.split("-").map(Number);
      const detail=await send("test_history",{kind:type,record_id:record.id,nominal_voltage,battery_type,profile_source:proof.value.trim(),...(revision?{revision}:{})});
      if (detail.record?.id!==record.id || detail.record.display?.profile?.source!=="comparison") throw Error("Comparison unavailable.");
      paint(detail.record.display);
      review.hidden=true;
    });
  }
  return drawCurve && (data => { waveform = data; drawCurve(); });
}
function emptyTest(root, crank) {
  const card = el("section", null, "event-card");
  root.append(card);
  card.append(el("h3", "No saved result"));
  note(card, "Home Assistant has no saved " + (crank ? "cranking" : "charging") +
    " result for this tracker.");
  if (crank) {
    row(card, "Cranking time", "—");
    meter(card, "Cranking voltage", null, "V");
    card.append(el("div", "No saved waveform", "empty-wave"));
  } else {
    note(card, "Start a guided test to collect a new response. Tests saved only on your phone are unavailable here.");
    for (const title of ["Idle charging voltage", "High-speed charging voltage", "Diode ripple voltage"])
      meter(card, title, null, title.startsWith("Diode") ? "mV" : "V");
  }
}

function addCharging(pane, results, current, id, reload) {
  const flow = chargingPreview();
  const stages = [
    ["Idle charging voltage", "Idle with electrical loads on"],
    ["High-speed charging voltage", "Electrical loads off · 2,500–3,000 RPM"],
    ["Diode ripple voltage", "Idle with electrical loads off"],
  ];
  const open = el("button", "Preview charging steps");
  const start = el("button", "Start testing", "primary");
  start.dataset.profileBlocked = String(ha().states[pollEntity]?.attributes?.crank_profile === "ineligible");
  const panel = el("section", null, "event-card charge-preview");
  panel.hidden = true;
  const status = output(panel);
  const action = el("button");
  const cancel = el("button", "Close preview");
  const feedback = el("small");
  panel.append(action, cancel);
  pane.append(start, open, feedback, panel);
  let timer, token, live, sending, generation = 0;
  function release(key) {
    if (key) request(ha(), id, "charging_test", {action:"stop", token:key}).catch(() => {});
  }
  function close() {
    generation++;
    clearInterval(timer);
    flow.cancel();
    release(token);
    token = null;
    sending = false;
    panel.hidden = true;
    results.hidden = open.hidden = start.hidden = false;
    if (current()) (live ? start : open).focus();
  }
  function paint() {
    const {step, remaining} = flow.snapshot();
    const stage = stages[step - 1];
    status.replaceChildren(el("small", live ? "Guided test · " + (token ? "Tracker session" : "Connecting…") : "Offline preview · No tracker commands"));
    action.hidden = !stage || remaining !== null || sending;
    if (!stage) {
      status.append(el("h3", live ? "Waiting for the final response…" : "Preview finished"));
      if (!live) note(status, "No test ran. Saved results are unchanged.");
      cancel.focus();
      return;
    }
    status.append(el("h3", step + " of 3 · " + stage[0]));
    note(status, stage[1]);
    if (!live) note(status, "Leave the bike off. This preview only demonstrates the countdown.");
    if (remaining !== null) status.append(el("strong", remaining + " s"));
    else if (!sending) {
      action.textContent = (live ? "Test step " : "Preview step ") + step;
      action.focus();
    }
  }
  async function begin(real) {
    if (!current() || !panel.hidden || document.querySelector(".confirm")) return;
    if (real && !await confirmed("Connect for a supervised charging test? Follow the motorcycle manual. Keep the bike stationary in a ventilated area. Each Test button sends one command.")) return;
    if (!current() || !panel.hidden) return;
    const ticket = ++generation;
    live = real;
    sending = real;
    cancel.textContent = real ? "Stop test" : "Close preview";
    feedback.textContent = "";
    results.hidden = open.hidden = start.hidden = true;
    panel.hidden = false;
    paint();
    if (!real) return;
    try {
      const ready = await request(ha(), id, "charging_test", {action:"connect"}, () => current() && ticket === generation);
      if (ticket !== generation || !current()) return release(ready.token);
      if (!ready.token || ready.next_stage !== 1) throw Error("Tracker unavailable");
      token = ready.token;
      sending = false;
      paint();
    } catch (e) {
      if (ticket !== generation) return;
      close();
      feedback.textContent = e.message || "Unable to connect.";
    }
  }
  open.onclick = () => begin(false);
  start.onclick = () => begin(true);
  action.onclick = async () => {
    if (!current() || action.hidden || panel.hidden || sending) return;
    const ticket = generation, step = flow.snapshot().step;
    sending = live;
    flow.tap();
    paint();
    timer = setInterval(() => {
      if (!current()) return close();
      if (flow.tick().remaining === 0) clearInterval(timer);
      paint();
    }, 1000);
    if (!live) return;
    try {
      const result = await request(ha(), id, "charging_test", {action:"step_" + step, token}, () => current() && ticket === generation);
      if (ticket !== generation || !current()) return;
      if (step < 3) {
        if (result.next_stage !== step + 1) throw Error("Unexpected test stage");
        sending = false;
        paint();
        return;
      }
      token = null;
      close();
      feedback.textContent = result.state === "archived_candidate" ?
        "Final response saved. Check the readings below." :
        "No new result saved · " + display(result.state) + ". Earlier readings are unchanged.";
      await reload();
    } catch (e) {
      if (ticket !== generation) return;
      close();
      feedback.textContent = (e.message || "Test interrupted.") + " Check saved results before retrying.";
    }
  };
  cancel.onclick = close;
  const observer = new MutationObserver(() => {
    if (!pane.isConnected) dispose();
  });
  function dispose() {
    observer.disconnect();
    window.removeEventListener("pagehide", dispose);
    close();
  }
  observer.observe($("tools"), {childList:true});
  window.addEventListener("pagehide", dispose);
  return dispose;
}
function events() {
  const choices = el("div", null, "test-choices");
  $("tools").append(choices);
  const attempt = el("small");
  choices.after(attempt);
  redraw.push(() => {
    const a = ha().states[pollEntity]?.attributes;
    attempt.textContent = a?.crank_attempt
      ? (a.crank_scheduled ? "Scheduled crank request · " : "Last crank request · ") +
        stamp(a.crank_attempt) + " · " +
        crankSummary(a.crank_result, a.crank_frames, a.crank_header, a.crank_archive)
      : "";
  });
  for (const [kind, title, icon] of [
    ["cranking", "Cranking test", "M13 2 4 14h7l-1 8 10-13h-8Z"],
    ["charging_stage_3", "Charging test", paths.battery],
  ]) {
    const pick = el("button");
    pick.setAttribute("aria-label", title);
    const symbol = svg(24, 24);
    shape(symbol, "path", {d: icon, stroke:"currentColor", "stroke-width":1.8, fill:"none", "stroke-linejoin":"round"});
    pick.append(symbol, el("span", title));
    choices.append(pick);
    pick.onclick = () => {
      if (updating || !selected || document.querySelector(".confirm")) return;
      const id = selected, crank = kind === "cranking";
      const pane = el("section", null, "test-pane");
      pane.dataset.area = title;
      const back = el("button", "‹ Back to overview", "test-back");
      const heading = el("h2", title);
      const name = $("cards").querySelector("h2")?.textContent;
      const out = output(pane);
      pane.prepend(back, el("small", name), heading);
      if (crank) pane.append(attempt);
      $("tools").append(pane);
      back.focus();
      back.scrollIntoView({block:"start"});
      let disposePreview;
      back.onclick = () => {
        pane.remove();
        disposePreview?.();
        choices.after(attempt);
        pick.focus();
        pick.scrollIntoView({block:"center"});
      };
      const current = () => pane.isConnected && selected === id &&
        ha()?.user?.is_admin && window.frameElement !== null;
      let showSchedule;
      if (!crank) disposePreview = addCharging(pane, out, current, id, load);
      else {
        const sync = button(pane, "Sync cranking result", async call => {
          if (!await confirmed("Read history and the stored cranking result on one Bluetooth connection? Initial synchronization can take several minutes.")) return "Read cancelled.";
          const r = await call("read_tracker", {kind:"cranking", synchronize:true});
          if (current()) {
            await load();
            summary.textContent = crankSummary(r.error || r.invalid_frames ? "incomplete" : r.outcome, r.frames, r.header_seen, r.archive);
            if (r.live_return_error) summary.textContent += " · Return to live telemetry failed.";
          }
          return summary.textContent;
        });
        const summary = el("small");
        const state = el("small");
        pane.append(summary, state);
        const enable = button(pane, "Enable automatic sync", async call => {
          if (!await confirmed("Sync history and stored cranking every 15 minutes for this bike? This persists across restarts and keeps the latest 96 sync captures.")) return "No changes saved.";
          const result = await call("history_schedule", {enabled:true, automatic_sync:true, interval_seconds:900});
          showSchedule(result);
          return "Automatic sync enabled.";
        });
        enable.hidden = true;
        showSchedule = schedule => {
          if (!schedule) return;
          state.textContent = "Automatic cranking · " + crankSchedule(schedule);
          enable.hidden = !schedule.rolling_supported || schedule.running || schedule.crank_profile === "ineligible";
        };
        sync.classList.add("primary");
        sync.dataset.profileBlocked = String(ha().states[pollEntity]?.attributes?.crank_profile === "ineligible");
      }
      async function load(offset = 0, revision) {
        const pageView = el("div");
        out.replaceChildren(pageView);
        const active = () => current() && pageView.isConnected;
        const read = args => request(ha(), id, "test_history", {kind, ...args}, active);
        note(pageView, "Loading saved result…");
        try {
          const page = await read({offset, limit:1, ...(revision ? {revision} : {})});
          if (!active()) return;
          if (!Array.isArray(page.records) || (revision && revision !== page.revision))
            throw Error("Archive changed.");
          pageView.replaceChildren();
          showSchedule?.(page.schedule);
          if (!page.records.length) return emptyTest(pageView, crank);
          const record = page.records[0];
          pageView.append(el("small", offset ? "Earlier result · ordered by receipt" : "Latest saved result · by receipt"));
          const curve = eventCard(pageView, record, kind, page.revision);
          const nav = el("nav", null, "event-nav");
          const go = (label, index) => {
            const control = el("button", label);
            control.onclick = () => {
              back.focus();
              back.scrollIntoView({block:"start"});
              load(index, page.revision);
            };
            nav.append(control);
          };
          if (offset) go("Newer result", offset - 1);
          if (page.next_offset != null) go("Previous result", page.next_offset);
          pageView.append(nav);
          note(pageView, "Saved readings and app ranges are unverified. They do not certify battery health.");
          if (curve) {
            try {
              const detail = await read({record_id:record.id, revision:page.revision});
              if (!active()) return;
              if (detail.record?.id !== record.id) throw Error("Event changed.");
              curve(detail.record.decoded);
            } catch {
              if (active()) curve(null);
            }
          }
        } catch {
          if (!active()) return;
          pageView.replaceChildren();
          note(pageView, "Could not load this saved result. Check Home Assistant or reload the archive.");
          const retry = el("button", "Reload latest");
          retry.onclick = () => load();
          pageView.append(retry);
        }
      }
      load();
    };
  }
}
function confirmed(text) {
  // Native window.confirm may be suppressed in a sandboxed HA iframe.
  const root = el("div", null, "confirm"),
    nav = el("nav");
  root.setAttribute("role", "group");
  root.append(
    el("h3", $("cards").querySelector("h2").textContent),
    el("p", text),
    nav,
  );
  const cancel = el("button", "Cancel"),
    proceed = el("button", "Confirm");
  nav.append(cancel, proceed);
  $("tools").append(root);
  cancel.focus();
  root.scrollIntoView({ block: "nearest" });
  return new Promise((resolve) => {
    const expiry = setTimeout(() => done(false), 60000);
    const done = (value) => {
      clearTimeout(expiry);
      root.remove();
      resolve(value);
    };
    cancel.onclick = () => done(false);
    proceed.onclick = () => done(true);
    root.onkeydown = (e) => {
      if (e.key === "Escape") done(false);
    };
  });
}
function inbox() {
  const body = section(
    "inbox",
    "Pending history",
    "Preview before importing samples",
  );
  async function load(call) {
    const result = await call("pending_history");
    out.replaceChildren();
    row(
      out,
      "History schedule",
      result.schedule.running ? "Running" : "Stopped",
    );
    if (!result.pending.length) {
      note(out, "No pending captures.");
      return;
    }
    const pick = field(out, "Select a capture", "select", [
      ["", "Choose…"],
      ...result.pending.map((r, i) => [
        r.pending_id,
        (r.rolling ? "Scheduled · " : "") + (i + 1) + " · " + stamp(r.received_at) + " · " + display(r.outcome),
      ]),
    ]);
    const pane = output(out);
    pick.onchange = () => {
      pane.replaceChildren();
      const r = result.pending.find((it) => it.pending_id === pick.value);
      if (!r) return;
      row(pane, "Reported count", r.advertised_count);
      if (r.newest_candidate_utc) note(pane, "Estimated sample range · " + stamp(r.oldest_candidate_utc) + " – " + stamp(r.newest_candidate_utc) + ". Verify independently before import.");
      if (r.samples_only)
        note(
          pane,
          "Mixed capture. Anchor word " +
            r.anchor_word_index +
            ". Import samples only and retain event evidence.",
        );
      if (r.can_anchor) {
        const anchor = field(
          pane,
          "Newest sample time with UTC offset",
          "text",
        );
        anchor.placeholder = "YYYY-MM-DDTHH:MM:SS+00:00";
        const source = field(pane, "Independent timestamp source", "text");
        const volts = field(pane, "Historical profile (optional)", "select", [
          ["", "Unknown"],
          ["6", "6 V"],
          ["12", "12 V"],
          ["24", "24 V"],
        ]);
        const type = field(pane, "Battery type code", "select", [
          ["", "Unknown"],
          ["1", "1"],
          ["2", "2"],
        ]);
        const proof = field(pane, "Profile source", "text");
        button(pane, "Preview", async (send) => {
          preview.replaceChildren();
          const args = {
            pending_id: r.pending_id,
            anchor: anchor.value.trim(),
            reference_source: source.value.trim(),
          };
          if (!args.reference_source || !/(Z|[+-]\d\d:\d\d)$/.test(args.anchor))
            throw Error(
              "Supply a timestamp with offset and an independent source.",
            );
          if (volts.value || type.value || proof.value) {
            if (!volts.value || !type.value || !proof.value.trim())
              throw Error(
                "Complete the historical profile and source or leave all three blank.",
              );
            Object.assign(args, {
              nominal_voltage: +volts.value,
              battery_type: +type.value,
              profile_source: proof.value.trim(),
            });
          }
          const v = await send("review_history", {
            ...args,
            action: "preview",
          });
          row(preview, "New samples", v.inserted);
          row(preview, "Duplicates", v.duplicates);
          if (!v.accepted) {
            note(
              preview,
              "Held for review. Check timestamps and overlapping samples.",
            );
            return;
          }
          button(preview, "Import reviewed samples", async (submit) => {
            if (!(await confirmed("Save these samples to the local archive?")))
              return "Import cancelled.";
            preview.replaceChildren();
            const saved = await submit("review_history", {
              ...args,
              action: r.samples_only ? "import_samples" : "import",
            });
            await load(submit);
            return saved.persisted
              ? "Samples saved locally."
              : "Samples not saved. Review the capture.";
          });
        });
        const preview = output(pane);
        for (const input of [anchor, source, volts, type, proof])
          input.oninput = () => preview.replaceChildren();
      } else
        note(
          pane,
          r.samples_imported
            ? "Samples imported. Original evidence retained."
            : "Capture held for review.",
        );
      button(pane, "Discard selected capture", async (send) => {
        if (
          !(await confirmed(
            "Permanently discard the selected pending capture? This cannot be undone. Imported samples stay in the calendar.",
          ))
        )
          return "Discard cancelled.";
        await send("review_history", {
          pending_id: r.pending_id,
          action: "discard",
        });
        await load(send);
        return "Pending capture discarded.";
      });
    };
  }
  button(body, "Review inbox", load);
  const out = output(body);
}
function controls() {
  const radio = section(
    "radio",
    "Tracker reads",
    "Manual Bluetooth requests only",
  );
  const kind = field(radio, "Read", "select", [
    ["version", "Firmware version"],
    ["history", "Recent history · 10 records"],
    ["cranking", "Stored crank result"],
  ]);
  const reason = el("small");
  radio.append(reason);
  const requestButton = button(radio, "Request from tracker", async (call) => {
    const requested = kind.value;
    if (!(await confirmed(requested === "cranking" ? "Read history before the stored cranking result? This can take several minutes." : "Send this Bluetooth read request?")))
      return "Read cancelled.";
    receipt.replaceChildren();
    if (kind.value !== requested || requestButton.dataset.profileBlocked === "true")
      return "Read cancelled. Check the selected profile.";
    const r = await call("read_tracker", requested === "cranking" ? {kind:requested, synchronize:true} : {kind:requested});
    const crank = requested === "cranking";
    row(receipt, "Outcome", crank ? crankSummary(
      r.error || r.invalid_frames ? "incomplete" : r.outcome, r.frames, r.header_seen, r.archive
    ) : r.outcome);
    row(receipt, "Receipt", stamp(r.received_at));
    if (crank && !r.error && !r.invalid_frames && r.outcome === "no_data_candidate")
      note(receipt, "The tracker replied without a crank record. A phone may still show an earlier saved result. Existing HA records are unchanged.");
    if (!crank && r.archive) row(receipt, "Archive", r.archive);
    if (!crank && !r.error && !r.invalid_frames && r.outcome === "no_data_candidate")
      note(receipt, "No records in this response.");
    if (r.error || r.invalid_frames)
      note(receipt, "Incomplete response. Review device diagnostics.");
    if (r.pending_id)
      note(receipt, "Open Pending history to review the capture.");
  });
  const receipt = output(radio);
  const checkProfile = () => {
    const profile = ha().states[pollEntity]?.attributes?.crank_profile;
    const crank = kind.value === "cranking";
    requestButton.dataset.profileBlocked = String(crank && profile === "ineligible");
    reason.textContent = !crank ? "" : profile === "ineligible"
      ? "Crank reads are unavailable for 6 V or energy storage. Saved events remain available."
      : profile !== "eligible" ? "Crank profile eligibility unknown." : "";
  };
  redraw.push(checkProfile);
  kind.onchange = () => { receipt.replaceChildren(); checkProfile(); gates(); };
  const body = section(
    "gear",
    "History schedule",
    "Check status or change automatic reads",
  );
  const update = (data) => {
    out.replaceChildren();
    row(out, "Schedule", data.running ? "Running" : "Stopped");
    if (data.running) row(out, "Interval", data.interval_seconds + " s");
    row(out, "Automatic crank reads", crankSchedule(data));
    if (typeof data.crank_alerts_enabled === "boolean")
      row(out, "Abnormal crank alerts", data.crank_alerts_enabled ? "On" : "Off");
    if (data.last_result) row(out, "Last history outcome", data.last_result);
    if (data.last_history_plan) {
      const plan = data.last_history_plan;
      row(out, "Follow-up history request", plan.requested_count + " records" + (plan.limited_by_cap ? " · limited" : ""));
    }
    if (data.last_live_return) row(out, "Live reading after cranking", data.last_live_return === "measurement_received" ? "Received" : "Unavailable · " + display(data.last_live_return));
    if (data.last_passive_charge) row(out, "Last charging response", display(data.last_passive_charge));
    if (data.last_scheduled_crank) row(out, "Schedule outcome", data.last_scheduled_crank);
    const last = data.latest_scheduled_attempt;
    if (last) row(out, "Scheduled read · " + stamp(last.crank_attempt),
      crankSummary(last.crank_result, last.crank_frames, last.crank_header, last.crank_archive));
    if (data.rolling_supported) {
      row(out, "Scheduled captures", data.rolling_count + " / " + data.rolling_limit);
      if (data.running) row(out, "Storage", data.rolling ? "Rolling · oldest scheduled capture expires first" : "Manual inbox");
      if (data.manual_inbox_full) note(out, "Manual inbox full. Automatic sync uses separate storage.");
      note(out, "Automatic sync reads history, then checks for stored cranking results on supported profiles. Alerts are optional. Calendar dates still require review.");
    } else {
      note(out, "Enable scheduled reads in Notifications and SOC alarms and start the history schedule. Abnormal alerts are optional.");
    }
    const mode = data.rolling_supported && !data.running
      ? field(out, "Schedule mode", "select", [
          ["sync", "Automatic sync · history and cranking"],
          ["manual", "Manual inbox · keep existing crank setting"],
        ]) : null;
    const interval = field(out, "Interval in seconds · 900–86400", "number");
    interval.min = 900;
    interval.max = 86400;
    interval.value = data.interval_seconds || 900;
    button(
      out,
      data.running ? "Stop schedule" : "Start schedule",
      async (call) => {
        const enabled = !data.running;
        const sync = mode?.value === "sync";
        if (enabled && (!interval.value || !interval.checkValidity()))
          throw Error("Check the interval.");
        if (
          !(await confirmed(
            enabled
              ? sync
                ? "Enable recurring history and stored crank reads across restarts? Only the newest 96 automatic captures are kept. Existing manual captures and saved tests stay intact."
                : "Enable recurring Bluetooth reads across restarts?"
              : "Stop recurring reads?",
          ))
        )
          return "No change.";
        const current = (await call("pending_history")).schedule;
        if (
          current.running !== data.running ||
          current.interval_seconds !== data.interval_seconds ||
          current.crank_enabled !== data.crank_enabled || current.rolling_supported !== data.rolling_supported
        ) {
          update(current);
          return "Schedule changed. Review its current state.";
        }
        update(
          await call(
            "history_schedule",
            enabled
              ? { enabled, interval_seconds: +interval.value, ...(sync ? {automatic_sync:true} : {}) }
              : { enabled },
          ),
        );
      },
    );
  };
  button(body, "Check schedule", async (call) =>
    update((await call("pending_history")).schedule),
  );
  const out = output(body);
  const charge = section(
    "battery",
    "Import charging result",
    "Use an existing final response only",
  );
  note(
    charge,
    "Verify the source tracker independently. Importing a record cannot establish that a physical test completed.",
  );
  const frame = field(charge, "Encrypted final frame · 32 hex digits", "text");
  const when = field(charge, "Original receipt time with UTC offset", "text");
  button(charge, "Import local result", async (call) => {
    if (
      !/^[a-f\d]{32}$/i.test(frame.value) ||
      !/(Z|[+-]\d\d:\d\d)$/.test(when.value)
    )
      throw Error("Check the frame and receipt time.");
    if (!(await confirmed("Archive this supplied charging result locally?")))
      return "Import cancelled.";
    const r = await call("import_charge", {
      encrypted_frame: frame.value,
      received_at: when.value,
    });
    frame.value = when.value = "";
    return "Import outcome · " + display(r.outcome);
  });
  const setup = section("gear", "Tracker setup", "One-time changes to this tracker");
  note(setup, "Profile review stays in Home Assistant. Setting the clock is a separate device change. Neither action enables scheduled reads.");
  const choice = field(setup, "Device change", "select", [
    ["profile", "Review profile and authorization"], ["clock", "Set clock only"],
  ]);
  button(setup, "Review tracker setup", async (call) => {
    const mode = choice.value;
    const review = await call("tracker_setup", {action:"review", mode});
    const p = review.profile;
    if (review.mode !== mode || (mode === "profile" && !p)) throw Error("Review unavailable.");
    setupOutput.replaceChildren();
    if (p && review.can_apply !== true) {
      const obs = review.observations || {};
      row(setupOutput, "Saved profile", p.nominal_voltage + " V · " + p.profile_label + " · " + p.application_label);
      row(setupOutput, "Cached version flag", obs.cached_version_byte_5 || "unknown");
      if (obs.last_session) {
        row(setupOutput, "Last session", obs.last_session.finished_at);
        row(setupOutput, "Session version flag", obs.last_session.version_byte_5);
        row(setupOutput, "Authorization response", obs.last_session.authorization_status_seen);
      }
      note(setupOutput, "These flags do not establish authorization. Use the official app for device setup.");
      note(setupOutput, "Profile preview only. No supported vendor authorization. Tracker unchanged.");
      return "Profile review finished.";
    }
    if (review.can_apply !== true || !review.token) throw Error("Setup unavailable.");
    if (p && review.observations?.provider_available !== true) throw Error("Authorization unavailable.");
    const detail = p ? " This sends the tracker address to the vendor for authorization. Apply " + p.nominal_voltage + " V · " + p.profile_label +
      " · " + p.application_label + (p.custom_curve_payload_branch ?
      " · curve in volts " + p.effective_curve_v.join(", ") : "") +
      " if authorized, then request history and cranking? This may change battery percentage readings." : "";
    if (!await confirmed("Set the tracker clock from HA?" + detail +
      " Changes may persist and cannot be verified automatically." +
      (review.last_attempt ? " Previous attempt · " + display(review.last_attempt) : "")))
      return "Setup cancelled.";
    if (choice.value !== mode) throw Error("Selection changed.");
    const result = await call("tracker_setup", {action:"apply", mode, token:review.token});
    const message = ({
      clock_sent_unverified: "Clock sent. Tracker time unverified.",
      authorization_unavailable: "Vendor check unavailable. Profile withheld. The clock may have changed.",
      authorization_lost: "Authorization interrupted. Check the tracker before retrying.",
      authorization_missing: "Clock sent. No authorization reply. Profile withheld.",
      authorization_denied: "Clock sent. Authorization refused. Profile withheld.",
      profile_response_sync_finished: "Profile response received. Settings unverified. Cranking · " + display(result.crank_outcome),
    })[result.outcome] || "Setup incomplete · " + display(result.outcome) + ". Check the tracker before retrying.";
    setupOutput.textContent = message;
    return message;
  });
  const setupOutput = output(setup);
}
function render() {
  const hass = ha();
  if (!hass?.user?.is_admin) {
    $("cards").replaceChildren();
    $("tools").replaceChildren();
    if (detail) $("toolbar").replaceChildren($("refresh"));
    redraw = [];
    status("Open this panel inside Home Assistant as an administrator.", true);
    return;
  }
  document.documentElement.style.colorScheme = hass.themes?.darkMode
    ? "dark"
    : "light";
  const css = parent.getComputedStyle(
    parent.document.querySelector("home-assistant"),
  );
  for (const [key, src] of Object.entries({
    card: "card-background-color",
    text: "primary-text-color",
    muted: "secondary-text-color",
  })) {
    const color = css.getPropertyValue("--" + src).trim();
    if (color) document.documentElement.style.setProperty("--" + key, color);
  }
  redraw.forEach((fn) => fn());
  gates();
}
async function boot() {
  if (updating) return;
  document.querySelectorAll(".confirm nav button:first-child").forEach(b => b.click());
  serial++;
  pollEntity = null;
  updating = true;
  gates();
  redraw = [];
  selected = null;
  $("cards").replaceChildren();
  $("tools").replaceChildren();
  if (detail) $("toolbar").replaceChildren($("refresh"));
  try {
    for (let i = 0; i < 80 && !ha()?.user; i++)
      await new Promise((resolve) => setTimeout(resolve, 100));
    const hass = ha();
    if (!hass?.user?.is_admin)
      throw Error("An administrator session is required.");
    if (hass.connected === false) throw Error("Home Assistant is offline.");
    const rows = await bounded(hass.callWS({ type: "config/entity_registry/list" }));
    const groups = groupSensors(rows);
    const devices = await bounded(hass.callWS({ type: "config/device_registry/list" }))
      .catch(() => []);
    const anchor = query.get("entity");
    for (const [id, sensors] of groups) {
      if ((detail || anchor) && ![...sensors.values()].includes(anchor))
        continue;
      try {
        await loaded(hass, id);
        const deviceId = rows.find(
          (row) =>
            row.entity_id === sensors.get("poll_outcome") &&
            row.config_entry_id === id,
        )?.device_id;
        const info = identity(
          sensors,
          hass.states,
          devices.filter((d) => deviceId && d.id === deviceId),
        );
        if (
          detail &&
          parent.location.pathname.startsWith(
            "/testing-ground-2/battery-motorcycle-",
          ) &&
          info.path !== parent.location.pathname
        )
          throw Error("Tracker view mismatch.");
        card(info, sensors);
        if (detail) {selected = id; pollEntity = sensors.get("poll_outcome");}
      } catch {
        note(
          $("cards"),
          "Tracker not loaded. Check the integration and refresh.",
        );
      }
    }
    if (!redraw.length)
      throw Error("No matching loaded tracker. Check the entity and refresh.");
    status(
      detail
        ? ""
        : "Last reported values · select a tracker to review its history",
    );
    render();
  } catch (e) {
    status(e.message || "Unable to connect.", true);
  } finally {
    updating = false;
    gates();
  }
}
$("refresh").onclick = boot;
new ResizeObserver(() => {
  const f = window.frameElement;
  if (!f) return;
  const height =
    Math.ceil(
      document.querySelector("main").getBoundingClientRect().height + 4,
    ) + "px";
  f.style.height = height;
  if (f.parentElement?.getRootNode()?.host?.localName === "hui-iframe-card") {
    f.parentElement.style.paddingTop = "0px";
    f.parentElement.style.height = height;
  }
}).observe(document.querySelector("main"));
setInterval(render, 2000); // Only cached HA states. No polling or BLE.
boot();
