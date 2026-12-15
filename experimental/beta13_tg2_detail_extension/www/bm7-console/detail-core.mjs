import {TrackerClient, validateFields, validateOperation, cleanCapture} from "./core.mjs";
export {cleanCapture};
export const ACTIONS = Object.freeze({
  summary: ["experimental_capture_summary", {}],
  profile: ["experimental_app_profile_status", {}],
  preferences: ["experimental_app_preferences_status", {}],
  catalog: ["experimental_app_configuration_catalog", {}],
  sync: ["experimental_history_schedule", {action: "status"}],
  coverage: ["experimental_history_coverage", {}],
  journeys: ["experimental_journey_summary", {}],
  offset: ["experimental_offset_review", {}],
  configuration: ["experimental_configuration_status", {}],
  parking: ["experimental_parking_timer", {action: "status", commit: false}],
  parking_preview: ["experimental_parking_timer", {action: "start", commit: false}],
  named: ["experimental_named_app_profile", {commit: false}],
  preferences_preview: ["experimental_app_preferences", {commit: false}],
  soc: ["experimental_edit_soc_point", {commit: false}],
  metadata: ["experimental_journey_metadata", {commit: false}],
  plan: ["experimental_plan_history", {cap: 10}],
  capture: ["experimental_read_capture", {candidate: false}],
  assessment: ["experimental_assessment_preview", {}],
  export: ["experimental_app_export", {limit: 100}],
});
export function permitted(op, parameters) {
  if (!ACTIONS[op]) throw Error("This operation is not available in the detail page");
  for (const key of ["entry_id", "commit", "action", "enable", "allow_active_test"])
    if (key in parameters) throw Error("The detail page does not accept " + key + " overrides");
  if (op === "export") validateOperation("export", parameters);
  if (op === "parking_preview" && (!Number.isInteger(parameters.minutes) || parameters.minutes < 10 || parameters.minutes > 1440))
    throw Error("Choose 10–1440 whole minutes");
}
export function curveCheck(values, volts, catalog) {
  const limits = catalog?.curve?.[String(volts)]?.limits_v;
  if (!limits || !Array.isArray(values) || values.length !== 11) throw Error("Enter all eleven SOC points");
  if (values.some(v => !Number.isFinite(v) || v < limits[0] || v > limits[1] || Math.abs(v * 100 - Math.round(v * 100)) > 1e-7))
    throw Error(`SOC values must use 0.01 V steps within ${limits[0]}–${limits[1]} V`);
  if (values.some((v, i) => i && values[i - 1] <= v)) throw Error("SOC voltages must strictly descend from 100% to 0%");
  return values;
}
export function profileCheck(p, catalog) {
  const selected = catalog?.profiles?.find(x => x.id === p.profile);
  if (!selected || !catalog.applications?.[p.nominal_voltage]?.some(x => String(x.id) === p.scene))
    throw Error("Choose a listed voltage, profile and compatible application");
  if (p.curve) {
    if (!selected.custom) throw Error("A custom SOC curve requires a custom profile");
    curveCheck(p.curve, p.nominal_voltage, catalog);
  }
}
export function freshness(poll, now = Date.now()) {
  const t = Date.parse(poll?.last_success), age = (now - t) / 60000;
  const stale = !Number.isFinite(age) || age < 0 || age > 10 || poll?.last_outcome !== "success";
  return {stale, age: Number.isFinite(age) && age >= 0 ? Math.floor(age) : null};
}
export class DetailClient extends TrackerClient {
  async call(op, parameters = {}) {
    permitted(op, parameters);
    if (this.lock.busy) throw Error("A request is still pending. No duplicate request was sent");
    this.lock.busy = true;
    let release;
    const work = (async () => {
      const {hass, row} = await this.context();
      this.schemas ||= (await hass.callWS({type: "get_services"})).bm7;
      const [service, fixed] = ACTIONS[op], schema = this.schemas?.[service];
      if (!schema || schema.response?.optional !== false) throw Error("Response-capable action metadata is unavailable");
      const service_data = {...parameters, ...fixed, entry_id: row.config_entry_id};
      validateFields(schema.fields || {}, service_data);
      const result = await hass.callWS({type: "call_service", domain: "bm7", service, service_data, return_response: true});
      if (!result || !Object.hasOwn(result, "response")) throw Error("Home Assistant returned no response data");
      if (result.response?.persisted_locally === true || result.response?.tracker_write_performed === true)
        throw Error("Unexpected mutation reported by a read/preview action. Stop using this control");
      return result.response;
    })();
    // Deadline is presentation-only: do not release/retry a still-running backend request.
    const timeout = new Promise((_, reject) => { release = setTimeout(() =>
      reject(Error("Response is still pending. Previously read data is retained; no retry or Bluetooth recovery was attempted")), 18000); });
    work.then(() => { this.lock.busy = false; clearTimeout(release); },
      () => { this.lock.busy = false; clearTimeout(release); });
    return Promise.race([work, timeout]);
  }
}
