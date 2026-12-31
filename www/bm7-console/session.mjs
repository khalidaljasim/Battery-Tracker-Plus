// Only the parent HA session owns credentials. No direct BLE or vendor transport.
export const contracts = {
  pending_history: [],
  history_calendar: ["month", "day", "series", "before"],
  test_history: ["kind", "record_id", "offset", "revision", "limit", "nominal_voltage", "battery_type", "profile_source"],
  review_history: [
    "pending_id",
    "action",
    "anchor",
    "reference_source",
    "nominal_voltage",
    "battery_type",
    "profile_source",
  ],
  history_schedule: ["enabled", "interval_seconds", "automatic_sync"],
  import_charge: ["encrypted_frame", "received_at"],
  read_tracker: ["kind", "synchronize"],
  tracker_setup: ["action", "mode", "token"],
  charging_test: ["action", "token"],
};

export function groupSensors(rows) {
  const groups = new Map();
  for (const r of rows) {
    if (
      r.platform !== "bm7" ||
      !r.config_entry_id ||
      !r.entity_id.startsWith("sensor.")
    )
      continue;
    const match = /^bm7_(.+)_([^_]+)$/.exec(r.unique_id);
    if (!match) continue;
    const id = r.config_entry_id;
    if (!groups.has(id)) groups.set(id, new Map());
    const sensors = groups.get(id);
    if (sensors.has(match[1]))
      throw Error("Duplicate tracker sensor. Check the entity registry.");
    sensors.set(match[1], r.entity_id);
  }
  return groups;
}

// Deadline only fences the browser response. HA owns cancellation and the BLE lock.
export async function bounded(promise, ms = 12000) {
  let timer;
  try {
    return await Promise.race([promise, new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error("HA response timed out. Check status before retrying.")), ms);
    })]);
  } finally {
    clearTimeout(timer);
  }
}

export function presence(poll, online, now = Date.now()) {
  const a = poll?.attributes || {};
  if (!online || !poll || a.restored || ["unknown", "unavailable"].includes(poll.state))
    return {link: "Unknown", label: online ? "Unknown" : "HA offline"};
  const age = (stamp) => (now - Date.parse(stamp)) / 1000;
  const elapsed = age(a.operation_started);
  const busy = Boolean(a.operation) && elapsed >= -5 && elapsed < ({history_sync:1105, charging:485}[a.operation] || 185);
  const link = a.operation && !busy ? "Unknown" : ({
    disconnected: "Connection lost", idle: "Disconnected · idle", connecting: "Connecting", connected: "Connected",
    disconnecting: "Disconnecting",
  })[a.ble_state] || "Unknown";
  const fresh = age(a.last_success) >= -5 && age(a.last_success) <= (a.poll_interval || 300) * 2;
  const recent = age(a.advertisement_at) >= -5 && age(a.advertisement_at) <= 90;
  const label = a.restored_poll ? "Awaiting first poll" : poll.state === "failed" && a.consecutive_failures >= 2 ? "Unreachable"
    : poll.state === "failed" ? "Poll failed"
    : poll.state === "success" ? (fresh ? "Available" : "Stale reading") : "Unknown";
  return {link, label, busy, recent, elapsed: Math.max(0, Math.floor(elapsed))};
}

export async function loaded(hass, id) {
  const { config_entry: entry } = await bounded(hass.callWS({
    type: "config_entries/get_single",
    entry_id: id,
  }));
  if (
    entry?.domain !== "bm7" ||
    entry.state !== "loaded" ||
    entry.entry_id !== id
  )
    throw Error("Tracker unavailable. Check the integration and refresh.");
  return entry;
}

export async function request(hass, id, service, data = {}, active = () => true) {
  if (hass?.connected === false) throw Error("Home Assistant is offline.");
  if (!hass?.user?.is_admin) throw Error("Administrator access required.");
  if (
    !Object.hasOwn(contracts, service) ||
    Object.keys(data).some((k) => !contracts[service].includes(k))
  )
    throw Error("Unsupported action or field.");
  if (
    service === "read_tracker" &&
    !["version", "history", "cranking"].includes(data.kind)
  )
    throw Error("Unsupported tracker read.");
  if (service === "tracker_setup" &&
      (!["clock", "profile"].includes(data.mode) || !["review", "apply"].includes(data.action) ||
       (data.action === "review" ? Object.hasOwn(data, "token") :
        typeof data.token !== "string" || !/^[0-9a-f]{32}$/.test(data.token))))
    throw Error("Invalid tracker setup request.");
  if (service === "charging_test" &&
      (!["connect", "step_1", "step_2", "step_3", "stop"].includes(data.action) ||
       (data.action === "connect" ? data.token != null : !/^[0-9a-f]{32}$/.test(data.token))))
    throw Error("Invalid charging action or session.");
  await loaded(hass, id);
  const schema = (await bounded(hass.callWS({ type: "get_services" }))).bm7?.[service];
  const body = { ...data, entry_id: id };
  if (
    schema?.response?.optional !== false ||
    Object.keys(body).some((k) => !schema.fields?.[k])
  )
    throw Error(
      "The loaded integration does not support this request. Check its version.",
    );
  if (!active()) throw Error("View changed. Request cancelled before dispatch.");
  const result = await bounded(hass.callWS({
    type: "call_service",
    domain: "bm7",
    service,
    service_data: body,
    return_response: true,
  }), service === "tracker_setup" && data.action === "apply" ? 1120000 : service === "charging_test" ? 85000 : service === "read_tracker" ? (data.synchronize ? 1120000 : 125000) : 20000);
  if (!result?.response || typeof result.response !== "object")
    throw Error("Missing HA response.");
  return result.response;
}

// Only the verified poll anchors have dedicated TG2 views. Names never target actions.
export const viewPath = "/testing-ground-2/battery-tracker-plus";
const targets = new Map([
  [
    "sensor.ducati_panigale_v4_speciale_poll_outcome",
    {
      name: "Ducati Panigale V4 Speciale",
      path: "/testing-ground-2/battery-motorcycle-ducati",
    },
  ],
  [
    "sensor.honda_cbr600rr_poll_outcome",
    {
      name: "Honda CBR600RR",
      path: "/testing-ground-2/battery-motorcycle-honda",
    },
  ],
]);
export function identity(sensors, states, devices) {
  const anchor = sensors.get("poll_outcome");
  const target = targets.get(anchor);
  const choices = [
    ...devices.map((d) => d.name_by_user),
    target?.name,
    ...devices.map((d) => d.name),
    states[anchor]?.attributes?.friendly_name?.replace(/\s+poll outcome$/i, ""),
  ];
  const safe = choices.find(
    (v) =>
      typeof v === "string" &&
      v.trim() &&
      !/^bm7\b/i.test(v.trim()) &&
      !/(?:[a-f\d]{2}[:\s_.-]?){6}/i.test(v),
  );
  return {
    name: safe?.trim() || "Battery tracker",
    path: target?.path ?? null,
  };
}

export function navigate(event, path) {
  if (
    !event.isTrusted ||
    event.defaultPrevented ||
    event.button !== 0 ||
    event.ctrlKey ||
    event.metaKey ||
    event.shiftKey ||
    event.altKey
  )
    return;
  if (path !== viewPath && ![...targets.values()].some((t) => t.path === path))
    return;
  // Match HA's navigate() convention in the signed-in, same-origin shell.
  parent.history.pushState(null, "", path);
  event.preventDefault();
  parent.dispatchEvent(
    new parent.CustomEvent("location-changed", { detail: { replace: false } }),
  );
}

// Only combine complete, contiguous sets of HA five-minute means. Gaps remain blank.
export function quarterHours(rows, end) {
  const start = end - 86400000;
  const samples = new Map();
  for (const { start: t, mean } of rows) {
    if (
      Number.isFinite(t) &&
      t >= start &&
      t < end &&
      (t - start) % 300000 === 0
    )
      samples.set(t, samples.has(t) ? null : mean);
  }
  return Array.from({ length: 96 }, (_, i) => {
    const t = start + 900000 * i;
    const v = [
      samples.get(t),
      samples.get(t + 300000),
      samples.get(t + 600000),
    ];
    return v.every(Number.isFinite) ? (v[0] + v[1] + v[2]) / 3 : null;
  });
}

export function crankSummary(result, frames, header, archive) {
  const outcome = {
    no_data_candidate: "No event in this response (FF)",
    timeout: header === true ? "Partial response timed out" :
      frames === 0 ? "No reply before timeout" : "Request timed out",
    remote_disconnect: "Bluetooth link lost",
    end_marker_candidate: "End marker received",
    incomplete: "Incomplete response",
    not_positive_candidate: "No event saved · reason unavailable",
    save_failed: "Save failed",
    cancelled: "Request cancelled",
  }[result] || String(result || "Unknown").replaceAll("_", " ");
  const storage = {
    archived_candidate: "Saved in HA",
    duplicate: "Already saved",
    archive_capacity: "Archive full",
    save_failed: "Save failed",
    not_positive_candidate: "No new event saved",
  }[archive];
  return [outcome, Number.isInteger(frames) ? frames + (frames === 1 ? " frame" : " frames") : null, storage]
    .filter(Boolean).join(" · ");
}

const failureLabels = {
  discovery: "Tracker not found by a connectable scanner",
  connect: "Bluetooth connection could not be established",
  services: "GATT service or write characteristic unavailable",
  subscribe: "Could not subscribe to tracker notifications",
  write: "Could not send the telemetry request",
  wait: "No live reply before timeout or disconnect",
  validation: "Notifications arrived without a valid live reading",
  unsubscribe: "Could not stop notifications",
  disconnect: "Bluetooth disconnect failed",
  processing: "Reading could not be processed",
};

export function pollSummary(poll, online, now = Date.now()) {
  const info = presence(poll, online, now);
  const a = poll?.attributes || {};
  const age = Math.floor((now - Date.parse(a.last_success)) / 1000);
  const ageText = !Number.isFinite(age) || age < -5 ? null :
    age < 60 ? "Just now" : age < 3600 ? Math.floor(age/60) + " min ago" :
    age < 86400 ? Math.floor(age/3600) + " h ago" : Math.floor(age/86400) + " d ago";
  const failed = online && !a.restored && !a.restored_poll && poll?.state === "failed";
  const retry = failed && info.busy && a.operation === "poll" && info.link === "Connecting";
  const reporting = info.label === "Available";
  const status = info.link === "Connected" ? "Connected" : retry ? "Retrying" :
    info.link === "Connecting" ? "Connecting" : !online ? "HA offline" :
    reporting ? "Reporting" : failed ? "Unavailable" : ageText ? "Last known" : info.label;
  const reason = failed && (failureLabels[a.last_failure_stage] || "Last poll failed");
  return {status, ageText, reason, reporting};
}

export function crankSchedule(data) {
  if (data.crank_profile === "ineligible") return "Unavailable for this battery profile";
  if (data.crank_enabled == null) return "Unknown";
  if (!data.crank_enabled) return "Off";
  if (!data.running) return "Paused · history schedule stopped";
  if (data.history_inbox_full) return "Paused · review pending history";
  return data.crank_ready ? "Ready after clean history" : "Waiting for tracker availability";
}

// Android 1.4.4 step observers emit 6 through 0. This local preview has
// no HA session, device command, result store or measurement callback.
export function chargingPreview() {
  let step = 1, remaining = null;
  const snapshot = () => ({ step, remaining });
  return {
    snapshot,
    tap() {
      if (step <= 3 && remaining === null) remaining = 6;
      return snapshot();
    },
    tick() {
      if (remaining !== null && --remaining === 0) {
        remaining = null;
        step++;
        return { step, remaining: 0 };
      }
      return snapshot();
    },
    cancel() {
      step = 1;
      remaining = null;
      return snapshot();
    },
  };
}
