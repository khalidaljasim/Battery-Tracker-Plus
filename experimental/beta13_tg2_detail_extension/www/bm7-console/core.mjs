/* Battery Tracker Plus GUI transport. No token storage, BLE, imports or tracker writes. */
export const OPS = Object.freeze({
  summary: ["experimental_capture_summary", {}],
  sync: ["experimental_history_schedule", {action: "status"}],
  coverage: ["experimental_history_coverage", {}],
  archive: ["experimental_history_archive", {limit: 10}],
  journeys: ["experimental_journey_summary", {}],
  profile: ["experimental_app_profile_status", {}],
  preferences: ["experimental_app_preferences_status", {}],
  notifications: ["experimental_battery_notifications", {action: "status"}],
  alarms: ["experimental_soc_alarms", {action: "status"}],
  configuration: ["experimental_configuration_status", {}],
  catalog: ["experimental_app_configuration_catalog", {}],
  offset: ["experimental_offset_review", {}],
  cards: ["experimental_app_history_card", {}],
  plan: ["experimental_plan_history", {cap: 10}],
  capture: ["experimental_read_capture", {candidate: false}],
  assessment: ["experimental_assessment_preview", {}],
  export: ["experimental_app_export", {limit: 100}],
  parking: ["experimental_parking_timer", {}],
  metadata: ["experimental_journey_metadata", {}],
  soc: ["experimental_edit_soc_point", {}],
});

export function validateFields(fields, data) {
  for (const [key, spec] of Object.entries(fields)) {
    if (spec.required && !(key in data)) throw Error(`Required: ${key}`);
  }
  for (const [key, value] of Object.entries(data)) {
    const field = fields[key];
    if (!field) throw Error(`Unsupported parameter: ${key}`);
    const s = field.selector || {};
    if (s.text && typeof value !== "string") throw Error(`${key} must be text`);
    if (s.boolean && typeof value !== "boolean") throw Error(`${key} must be boolean`);
    if (s.number) {
      if (typeof value !== "number" || !Number.isFinite(value)) throw Error(`${key} must be a finite number`);
      if (s.number.min != null && value < s.number.min || s.number.max != null && value > s.number.max)
        throw Error(`${key} is outside its allowed range`);
      if ((s.number.step ?? 1) === 1 && !Number.isInteger(value)) throw Error(`${key} must be an integer`);
    }
    if (s.select) {
      const options = s.select.options.map(x => typeof x === "object" ? x.value : x);
      const values = s.select.multiple ? value : [value];
      if (!Array.isArray(values) || !values.length || values.some(x => !options.includes(x) && !options.includes(String(x))))
        throw Error(`Choose a listed ${key}`);
    }
  }
}

export function validateOperation(op, data) {
  if (!OPS[op]) throw Error("This operation is not exposed by the GUI");
  if ("entry_id" in data) throw Error("Entry IDs are resolved from the registry, never caller supplied");
  const fixedAction = OPS[op][1].action;
  if (fixedAction && "action" in data && data.action !== fixedAction) throw Error("Only the status branch is exposed here");
  if (op === "parking") {
    if (!["status", "start", "cancel"].includes(data.action)) throw Error("Invalid parking operation");
    if (data.action === "start" && (!Number.isInteger(data.minutes) || data.minutes < 10 || data.minutes > 1440))
      throw Error("Choose 10–1440 whole minutes");
    if (typeof data.commit !== "boolean") throw Error("Explicit local commit flag required");
  }
  if (["metadata", "soc"].includes(op) && typeof data.commit !== "boolean") throw Error("Explicit local commit flag required");
  if (op === "export") {
    if (!["history", "journeys"].includes(data.kind) || !["json", "csv"].includes(data.format)) throw Error("Invalid export type");
    for (const key of ["start_date", "end_date"]) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(data[key]) || new Date(data[key] + "T00:00:00Z").toISOString().slice(0, 10) !== data[key])
        throw Error("Choose valid calendar dates");
    }
    if (data.start_date > data.end_date) throw Error("End date precedes start date");
    if (!Number.isInteger(data.offset ?? 0) || (data.offset ?? 0) < 0) throw Error("Invalid export page");
    new Intl.DateTimeFormat("en", {timeZone: data.timezone});
  }
}

export function cleanCapture(summary, kind) {
  return ["response_candidate", "end_marker_candidate"].includes(summary?.[kind]?.outcome);
}

export class TrackerClient {
  constructor(getHass, entity, lock = {}) { this.getHass = getHass; this.entity = entity; this.lock = lock; this.schemas = null; }
  async context() {
    const hass = this.getHass();
    if (!hass?.user?.is_admin) throw Error("Sign in to Home Assistant as an administrator");
    if (hass.connected === false) throw Error("Home Assistant is disconnected");
    const row = await hass.callWS({type: "config/entity_registry/get", entity_id: this.entity});
    if (row.platform !== "bm7" || !row.config_entry_id) throw Error("The selected entity is not a registered BM7 tracker");
    const result = await hass.callWS({type: "config_entries/get_single", entry_id: row.config_entry_id});
    const entry = result.config_entry;
    if (entry?.domain !== "bm7" || entry.state !== "loaded") throw Error("This BM7 entry is not loaded");
    return {hass, row, entry};
  }
  async call(op, parameters = {}) {
    validateOperation(op, parameters);
    if (this.lock.busy) throw Error("Another tracker operation is pending; wait for its response");
    this.lock.busy = true;
    const writes = parameters.commit === true;
    let transmitted = false;
    try {
      if (writes && this.lock.uncertain) throw Error("A previous save outcome is uncertain. Refresh status before another save");
      const {hass, row} = await this.context();
      this.schemas ||= (await hass.callWS({type: "get_services"})).bm7;
      const [service, defaults] = OPS[op], schema = this.schemas?.[service];
      if (!schema || schema.response?.optional !== false) throw Error("The loaded action's response contract is unavailable");
      const data = {...defaults, ...parameters, entry_id: row.config_entry_id};
      validateFields(schema.fields || {}, data);
      transmitted = true;
      const result = await hass.callWS({type: "call_service", domain: "bm7", service,
        service_data: data, return_response: true});
      if (!result || !Object.hasOwn(result, "response")) throw Error("Home Assistant returned no response data");
      return result.response;
    } catch (error) {
      if (writes && transmitted) {
        this.lock.uncertain = true; // Never blindly retry an uncertain mutation.
        throw Error(`Local save outcome uncertain: ${error?.message || String(error)}. Refresh workspace before another save.`);
      }
      throw error;
    } finally { this.lock.busy = false; }
  }
}
