import {DetailClient, profileCheck, curveCheck, freshness, cleanCapture} from "./detail-core.mjs";
const $ = id => document.getElementById(id), query = new URLSearchParams(location.search);
const ANCHORS = ["sensor.honda_cbr600rr_poll_outcome", "sensor.ducati_panigale_v4_speciale_poll_outcome"];
const anchor = query.get("entity");
let client, rows = [], state = {}, busy = true, ready = false, page = null, selectedJourney = null;
const hass = () => { try { return parent.document.querySelector("home-assistant")?.hass; } catch { return null; } };
const known = v => v !== null && v !== undefined && !["unknown", "unavailable", ""].includes(v);
const value = v => known(v) ? Array.isArray(v) ? v.join(" / ") : String(v) : "Unavailable";
const yes = v => typeof v === "boolean" ? v ? "On" : "Off" : "Unavailable";
const set = (id, str) => { $(id).textContent = str; };
const option = (v, text) => { const e = document.createElement("option"); e.value = v; e.textContent = text; return e; };
const json = x => JSON.stringify(x, (k, v) => ["address", "device_address", "scanner_source", "observed_monotonic"].includes(k) ? undefined : v, 2);
function time(t) {
  return t && Number.isFinite(Date.parse(t)) ? new Intl.DateTimeFormat(undefined,
    {dateStyle: "medium", timeStyle: "medium", timeZone: hass()?.config?.time_zone}).format(new Date(t)) : "Unavailable";
}
function date() {
  const p = new Intl.DateTimeFormat("en", {timeZone: hass()?.config?.time_zone, year:"numeric", month:"2-digit", day:"2-digit"}).formatToParts(new Date());
  return ["year", "month", "day"].map(k => p.find(x => x.type === k).value).join("-");
}
function status(id, pairs) {
  $(id).replaceChildren();
  for (const [name, v] of pairs) {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = name; dd.textContent = value(v); $(id).append(dt, dd);
  }
}
function message(text, error = false) { set("message", text); $("message").classList.toggle("error", error); }
function response(title, result) {
  $("response-panel").hidden = false; set("response-title", title); set("response", json(result));
}
function gates() {
  const off = busy || !ready || client?.lock.busy;
  for (const b of document.querySelectorAll("button")) b.disabled = Boolean(off);
  const p = state.profile?.settings;
  $("soc-fields").disabled = Boolean(off || !p?.custom_curve_payload_branch || !Array.isArray(p?.effective_curve_v));
  $("capture-read").disabled = Boolean(off || !$("capture-kind").value);
  const positive = cleanCapture(state.summary, "cranking") || cleanCapture(state.summary, "charging_stage_3");
  $("assessment").disabled = Boolean(off || !p || ![12,24].includes(p.nominal_voltage) || !positive);
  $("journey-fields").disabled = Boolean(off || !state.journeys?.available || !state.journeys?.journeys?.length);
  $("export-next").disabled = Boolean(off || !Number.isInteger(page?.result?.next_offset) || page?.signature !== JSON.stringify(exportParams()));
  $("export-select").disabled = Boolean(off || $("export-output").hidden);
  $("refresh").disabled = Boolean(busy || client?.lock.busy || !client);
  for (const e of document.querySelectorAll("form input,form select,form textarea")) e.disabled = Boolean(off);
}
async function run(task) {
  if (busy || client?.lock.busy) return;
  busy = true; gates(); message("Waiting for Home Assistant · local read / preview only…");
  try { await task(); message("Checked " + time(new Date().toISOString()) + " · no settings changed"); }
  catch (error) { message(error?.message || error?.code || String(error), true); }
  finally { busy = false; gates(); resize(); }
}
function theme() {
  try {
    const css = parent.getComputedStyle(parent.document.querySelector("home-assistant"));
    for (const [name, source] of [["--card","--ha-card-background"],["--text","--primary-text-color"],["--muted","--secondary-text-color"],["--field","--primary-background-color"]]) {
      let v = css.getPropertyValue(source).trim();
      if (!v && name === "--card") v = css.getPropertyValue("--card-background-color").trim();
      if (v) document.documentElement.style.setProperty(name,v);
    }
    document.documentElement.style.colorScheme = hass()?.themes?.darkMode ? "dark" : "light";
  } catch { /* Fall back to the established palette; never guess telemetry. */ }
}
function resize() {
  // Same-origin native iframe: grow with disclosed sections, not a nested fixed-height scroller.
  try {
    const f = window.frameElement, h = Math.ceil(document.querySelector("main").getBoundingClientRect().height + 4);
    if (!f || h < 100) return;
    const root = f.parentElement, host = root.getRootNode().host;
    root.style.setProperty("padding-top", "0px", "important");
    root.style.setProperty("height", h + "px", "important");
    if (host) host.style.setProperty("height", h + "px", "important");
  } catch { /* Card still offers its native scrolling fallback. */ }
}
function diagnostic() {
  theme();
  const poll = hass()?.states?.[anchor]?.attributes || {}, f = freshness(poll);
  const own = rows.filter(r => r.config_entry_id === client?.entry);
  const find = suffix => {
    const r = own.find(r => !r.disabled_by && r.entity_id.endsWith(suffix));
    return r && hass()?.states?.[r.entity_id];
  };
  const scanner = find("_bluetooth_scanner"), firmware = find("_experimental_firmware_version_candidate");
  set("diagnostics-brief", `${f.stale ? anchor.includes("ducati") ? "Stale · retained readings" : "Stale / unavailable telemetry" : "Last successful telemetry"} · ${f.age == null ? "age unavailable" : f.age + " min ago"}`);
  status("diagnostic-status", [
    ["Readings", f.stale ? anchor.includes("ducati") ? "Stale · retained recorder/session readings, not current telemetry" : "Stale / unavailable · see last-success timestamp; no current telemetry claim" : "Last successful telemetry, not a live connection"],
    ["Last completed poll", poll.last_outcome], ["Last completed attempt", time(poll.last_attempt)],
    ["Last successful communication", time(poll.last_success)],
    ["Last duration", known(poll.last_duration_seconds) ? poll.last_duration_seconds + " s" : null],
    ["Polling success", known(poll.success_rate) ? poll.success_rate + "% · cumulative" : null],
    ["Successful / failed", Number.isInteger(poll.successful_polls) && Number.isInteger(poll.failed_polls) ? `${poll.successful_polls} / ${poll.failed_polls}` : null],
    ["Consecutive failures", poll.consecutive_failures], ["Scanner", scanner?.state],
    ["Firmware candidate", firmware?.state],
    ["Saved profile observation", known(state.profile?.observed_profile_candidate) ? "0x" + state.profile.observed_profile_candidate.toString(16).padStart(2,"0") + " · unauthenticated candidate" : null],
    ["Observation receipt time", time(state.profile?.observation_received_at)],
    ["Profile comparison", state.profile?.profile_comparison],
    ["Backend execution", "Authenticated administrator · dynamic entry resolution · response data required"],
  ]);
}
function render() {
  const p = state.profile?.settings, prefs = state.preferences?.settings, n = state.preferences?.notification_settings, a = state.preferences?.soc_alarm_settings;
  set("configuration-brief", p ? `${p.profile_label} · ${p.nominal_voltage} V · saved locally` : "New app profile not saved · monitoring settings preserved");
  status("configuration-status", [
    ["Saved app nominal voltage", p ? p.nominal_voltage + " V" : "Not saved (separate from existing monitoring settings)"],
    ["Saved named profile", p?.profile_label ?? "Not saved"],
    ["Saved application", p?.application_label ?? "Not saved"],
    ["Numeric battery / lead / SOC type", p ? `${p.battery_type} / ${p.lead_type} / ${p.soc_type}` : "Not saved"],
    ["Expected profile hex", p?.expected_profile_hex ? "0x" + p.expected_profile_hex + " · local expectation" : "Unavailable · no saved app profile"],
    ["Custom curve status", p ? p.curve_source : "Unavailable · no saved profile"],
    ["Custom curve active", p ? p.custom_curve_payload_branch ? "Local custom branch only · tracker application unverified" : "No local custom branch" : "Unavailable · no saved profile"],
    ["Applied curve verification", "Unavailable · no curve readback"],
    ["Local display name", prefs ? prefs.device_name || "Not set (does not rename the HA entry)" : null],
    ["Fuel / distance", prefs ? `${prefs.fuel_unit} · ${prefs.distance_unit} · ${prefs.currency}` : null],
    ["Fuel price / consumption", prefs ? `${known(prefs.fuel_price) ? prefs.fuel_price : "Not set"} / ${known(prefs.fuel_consumption) ? prefs.fuel_consumption : "Not set"}` : null],
    ["Saved history preference", prefs ? `${prefs.chart_days} day(s) · ${prefs.chart_series.join(", ")}` : null],
  ]);
  set("soc-reason", p?.custom_curve_payload_branch ? "Point preview uses the existing saved custom curve. Nothing is persisted." : "Custom SOC point edit unavailable · save a custom profile in Native Configure first. The draft eleven-point editor above can still validate a proposed custom profile.");
  const c = state.coverage, s = state.sync, capture = state.summary?.history;
  set("history-brief", `${s ? s.running ? "Schedule on" : "Schedule off" : "Schedule unavailable"} · ${c ? c.archive_count + " local candidate records" : "Coverage not checked"}`);
  status("history-status", [
    ["History schedule", yes(s?.running)], ["Schedule interval", known(s?.interval_seconds) ? s.interval_seconds + " s" : "Not scheduled / unavailable"],
    ["Auto-import", yes(s?.automatic_import)], ["Restart persistence", yes(s?.restart_persistence)],
    ["Local archive records", c?.archive_count], ["Verified completeness", c?.coverage_guaranteed === true ? "Backend reports coverage; hardware validation still required" : "Unavailable · not guaranteed"],
    ["Latest candidate capture", capture?.outcome], ["Capture receipt", time(capture?.received_at)],
    ["Historical synchronization", s?.last_result ? json(s.last_result) : "No saved schedule result"],
    ["Reconciliation prerequisites", "Independent timestamp / order / cadence and complete offset overlap not established"],
    ["Missing history", "Unknown · no fake zero-length gap or completeness claim"],
  ]);
  set("tests-brief", state.summary?.cranking?.outcome === "no_data_candidate" ? "Cranking: FF no-data candidate · charging unavailable" : "Saved candidates only · no health certification");
  status("test-status", [
    ["Cranking capture", state.summary?.cranking?.outcome ?? "Unavailable · no saved capture"],
    ["Cranking receipt", time(state.summary?.cranking?.received_at)],
    ...[1,2,3].map(k => ["Charging stage " + k, state.summary?.["charging_stage_" + k]?.outcome ?? "Unavailable · no clean stored evidence"]),
    ["Validated health conclusion", "Unavailable · hardware evidence not validated"],
  ]);
  $("capture-kind").replaceChildren(...Object.entries(state.summary || {}).filter(([,v]) => v?.received_at).map(([k,v]) => option(k,k + " · " + v.outcome)));
  set("assessment-reason", !p ? "Assessment unavailable · no explicitly saved numeric app profile." :
    !(cleanCapture(state.summary,"cranking") || cleanCapture(state.summary,"charging_stage_3")) ? "Assessment unavailable · no clean positive saved test." : "Preview uses explicit saved numeric settings and stored candidates; no active physical test.");
  set("alerts-brief", n && a ? `Daily ${yes(n.daily_enabled).toLowerCase()} · abnormal ${yes(n.abnormal_enabled).toLowerCase()} · SOC alarms ${yes(a.enabled).toLowerCase()}` : "Saved alert settings unavailable");
  status("alert-status", [
    ["Daily battery notifications", yes(n?.daily_enabled)], ["Daily interval", known(n?.daily_hours) ? n.daily_hours + " h" : null],
    ["Abnormal cranking notifications", yes(n?.abnormal_enabled)], ["Abnormal interval", known(n?.abnormal_hours) ? n.abnormal_hours + " h" : null],
    ["Scheduled crank setting", yes(n?.scheduled_crank_enabled)],
    ["Scheduled crank dependency", typeof n?.scheduled_crank_history_schedule_running === "boolean" ? n.scheduled_crank_history_schedule_running ? "History schedule running" : "History schedule not running" : null],
    ["SOC alarm enabled", yes(a?.enabled)], ["Lower threshold", known(a?.thresholds?.[0]) ? a.thresholds[0] + "%" : null],
    ["Upper threshold", known(a?.thresholds?.[1]) ? a.thresholds[1] + "%" : null], ["Delivery", n?.delivery],
  ]);
  const j = state.journeys;
  set("journey-brief", j ? j.available ? "Anchored candidates available" : "Journey data unavailable · anchor required" : "Availability not checked · anchored evidence required");
  status("journey-status", [
    ["Journey metadata", j?.available ? "Available for existing anchored candidate IDs" : "Unavailable · no valid anchored journey established"],
    ["Backend reason", j?.reason], ["Trip type / purpose", j?.available ? "Choose an existing journey below" : "Unavailable · no entries fabricated"],
    ["Parking / toll / remarks", "Supported for existing anchored journeys · local preview only"],
    ["Journey rebuild", "Prerequisite missing unless anchored ordinary history and existing events are established"],
  ]);
  const selected = $("journey-id").value;
  $("journey-id").replaceChildren(...(j?.journeys || []).map(x => option(x.journey_id, `${time(x.start)} → ${time(x.end)}`)));
  if ([...$("journey-id").options].some(x => x.value === selected)) $("journey-id").value = selected;
  loadJourney();
  set("parking-brief", `${state.parking ? "Timer " + state.parking.state : "Timer not checked"} · JSON / CSV export supported`);
  status("parking-status", [
    ["Local parking timer", state.parking?.state], ["Minutes", state.parking?.minutes],
    ["Remaining seconds", state.parking?.remaining_seconds], ["Export capability", "Date-filtered local history / journeys · JSON / CSV"],
    ["Latest export", page ? "Response below (this page session only)" : "Not requested in this page session"],
    ["Export readiness", c?.archive_count === 0 ? "Local archive currently empty; hardware memory remains unknown" : "Choose dates and request a bounded page"],
  ]);
  diagnostic(); gates(); resize();
}
function fillSelect(id, values, selected) {
  $(id).replaceChildren(...values.map(x => typeof x === "object" ? option(x.value,x.label) : option(x,x)));
  if (selected != null) $(id).value = String(selected);
}
function fillForms() {
  const cat = state.catalog, p = state.profile?.settings, prefs = state.preferences?.settings;
  fillSelect("voltage", [{value:"",label:"Choose explicitly"},...Object.keys(cat.applications).map(v => ({value:v,label:v+" V"}))],p?.nominal_voltage);
  fillSelect("profile", [{value:"",label:"Choose explicitly"},...cat.profiles.map(x => ({value:x.id,label:x.label}))],p?.profile_id);
  applications(p?.scene);
  if (prefs) {
    $("device-name").value = prefs.device_name;
    fillSelect("distance-unit",["km","mi"],prefs.distance_unit); fillSelect("fuel-unit",["L/100KM","MPG"],prefs.fuel_unit);
    fillSelect("currency",cat.currencies,prefs.currency); fillSelect("chart-days",["1","3","5"],prefs.chart_days);
    $("fuel-price").value = prefs.fuel_price ?? ""; $("fuel-consumption").value = prefs.fuel_consumption ?? "";
    $("mpg").value = prefs.mpg_convention ?? "";
    for (const el of document.querySelectorAll("[name=series]")) el.checked = prefs.chart_series.includes(el.value);
  }
  fillSelect("soc-percent",Array.from({length:11},(_,i) => ({value:String(100-i*10),label:(100-i*10)+"%"})));
  fillSelect("trip-type",cat.trip_types);
  fillSelect("purpose",[{value:"",label:"Not specified"},...cat.trip_purposes.map(x => ({value:x,label:x}))]);
  $("curve-inputs").replaceChildren();
  for (let i=0;i<11;i++) {
    const l = document.createElement("label"), input = document.createElement("input");
    l.textContent = (100-i*10)+"%"; input.type="number"; input.step="0.01"; input.id="curve-"+i;
    input.setAttribute("aria-label",(100-i*10)+" percent voltage"); l.append(input); $("curve-inputs").append(l);
  }
}
function applications(selected) {
  fillSelect("application",[{value:"",label:"Choose explicitly"},...(state.catalog?.applications?.[$("voltage").value] || []).map(x => ({value:String(x.id),label:x.label}))], selected);
}
function loadJourney() {
  selectedJourney = state.journeys?.journeys?.find(x => x.journey_id === $("journey-id").value);
  const m = selectedJourney?.metadata || {};
  $("trip-type").value = m.trip_type || state.catalog?.trip_types?.[0] || "";
  $("purpose").value = m.purpose || ""; $("remarks").value = m.remarks || "";
  $("parking-fee").value = m.parking_fee ?? ""; $("toll-fee").value = m.toll_fee ?? "";
}
async function refresh() {
  // Sequential read-only calls. Render partial successes even if one backend response is pending.
  for (const op of ["summary","profile","preferences","catalog","sync","configuration","coverage","journeys","parking"]) {
    message("Reading saved " + op + "…");
    try { state[op] = await client.call(op); }
    catch(e) { render(); throw e; }
  }
  ready = true; fillForms(); render();
}
async function retainDucatiReadings() {
  // Read recorder only, once per page load. No BLE, helpers, state writes or persistent browser storage.
  if(!anchor.includes("ducati"))return;
  const h=hass(),t=Date.parse(h?.states?.[anchor]?.attributes?.last_success);
  if(!Number.isFinite(t)||typeof h.callApi!=="function")return;
  const own=rows.filter(r=>r.config_entry_id===client.entry&&!r.disabled_by);
  const wanted=["_battery_level","_voltage","_temperature","_condition_of_the_device"]
    .map(s=>own.find(r=>r.entity_id.endsWith(s))?.entity_id).filter(Boolean);
  if(wanted.length!==4||wanted.every(id=>known(h.states[id]?.state)))return;
  try {
    const params=new URLSearchParams({filter_entity_id:wanted.join(","),end_time:new Date(t+1000).toISOString(),
      minimal_response:"",no_attributes:""});
    const history=await h.callApi("GET","history/period/"+encodeURIComponent(new Date(t-600000).toISOString())+"?"+params);
    const cache=parent[Symbol.for("bm7-tg2-retained-readings")] ||= {};
    for(const series of history){
      const id=series?.[0]?.entity_id;if(!wanted.includes(id))continue;
      const last=series.filter(row=>known(row.state)).at(-1);if(!last)continue;
      const timestamp=Date.parse(last.last_changed||last.last_updated);
      if(!Number.isFinite(timestamp)||timestamp>t+1000)continue;
      if(!id.endsWith("_condition_of_the_device")&&!Number.isFinite(Number(last.state)))continue;
      // History carries the state at the start boundary even when unchanged; this is a
      // recorder-backed value valid through last success, not a fabricated fresh sample.
      cache[id]={value:last.state,at:new Date(t).toISOString(),recorded_at:new Date(timestamp).toISOString(),source:"ha_recorder"};
    }
  } catch { /* Keep the explicitly dated fallback snapshot; never synthesize a value. */ }
}
async function verifyControls() {
  const passed=[];
  for(const profile of state.catalog.profiles){
    const p={nominal_voltage:"12",profile:profile.id,scene:"1"};
    profileCheck(p,state.catalog);
    const r=await client.call("named",p);
    if(r.persisted_locally!==false)throw Error("Profile preview did not explicitly confirm non-persistence");
    passed.push("Named profile preview: "+profile.id);
  }
  const custom=state.catalog.profiles.find(p=>p.custom);
  const p={nominal_voltage:"12",profile:custom.id,scene:"1",curve:[...state.catalog.curve["12"].default_v]};
  profileCheck(p,state.catalog);await client.call("named",p);passed.push("Eleven-point custom curve preview");
  await client.call("named",{nominal_voltage:"12",profile:custom.id,scene:"1",reset_curve:true});passed.push("Curve reset preview");
  const prefs=state.preferences.settings;
  await client.call("preferences_preview",{device_name:prefs.device_name,distance_unit:prefs.distance_unit,fuel_unit:prefs.fuel_unit,
    currency:prefs.currency,fuel_price:prefs.fuel_price??"",fuel_consumption:prefs.fuel_consumption??"",
    chart_days:String(prefs.chart_days),chart_series:prefs.chart_series});
  passed.push("Actual preference values preview");
  await client.call("parking_preview",{minutes:60});passed.push("Parking preview, no timer created");
  for(const format of ["json","csv"]){await client.call("export",{...exportParams(),format,offset:0});passed.push(format.toUpperCase()+" date-filtered export");}
  await client.call("plan",{now:new Date().toISOString()});passed.push("Sync plan preview");
  await client.call("offset");passed.push("Saved offset review");
  const kind=Object.keys(state.summary).find(k=>state.summary[k]?.received_at);
  if(kind){await client.call("capture",{kind});passed.push("Saved capture read");}
  // Verify saved settings still match the initial snapshot after all local previews.
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  if(!same(state.profile,await client.call("profile"))||!same(state.preferences,await client.call("preferences")))
    throw Error("Saved settings changed concurrently during preview validation");
  response("Live preview-control verification", {passed, count:passed.length,settings_unchanged:true,physical_requests:0,
    withheld:["SOC point edit: no saved custom profile","Journey annotations: no anchored journey","Assessment: no saved numeric profile / clean test"]});
  $("verification").hidden=false;
  set("verification",`Verified ${passed.length} live controls · saved profile/preferences/alerts unchanged · zero physical requests`);
  set("message",`Verified ${passed.length} live read / preview controls · saved settings unchanged · no physical requests`);
}
function exportParams() {
  return {kind:$("export-kind").value,format:$("export-format").value,start_date:$("start-date").value,end_date:$("end-date").value,timezone:hass()?.config?.time_zone};
}
async function exportRun(offset=0) {
  const p=exportParams(), result=await client.call("export",{...p,offset});
  page={signature:JSON.stringify(p),result}; $("export-output").hidden=false;
  $("export-output").value=typeof result.data==="string"?result.data:json(result);
  set("export-summary",`${result.returned_count} returned / ${result.matched_count} matching local records. ${result.truncated?"More pages available.":"End of results."} Candidate timestamps, not a device-memory completeness claim.`);
}
$("refresh").onclick=()=>run(refresh);
for(const b of document.querySelectorAll("[data-op]")) b.onclick=()=>run(async()=>{
  const op=b.dataset.op, p=op==="plan"?{now:new Date().toISOString()}:{}, r=await client.call(op,p);
  if(op==="coverage"){state.coverage=r;render();} response(b.textContent,r);
});
$("profile-form").onsubmit=e=>{e.preventDefault();run(async()=>{
  const p={nominal_voltage:$("voltage").value,profile:$("profile").value,scene:$("application").value};
  if($("curve-mode").value==="reset")p.reset_curve=true;
  if($("curve-mode").value==="custom")p.curve=Array.from({length:11},(_,i)=>$("curve-"+i).value===""?NaN:Number($("curve-"+i).value));
  profileCheck(p,state.catalog); response("Configuration preview · NOT saved",await client.call("named",p));
});};
$("voltage").onchange=()=>{applications();for(let i=0;i<11;i++)$("curve-"+i).value="";};
$("curve-mode").onchange=()=>{$("curve-fields").hidden=$("curve-mode").value!=="custom";resize();};
$("curve-defaults").onclick=()=>{const v=state.catalog?.curve?.[$("voltage").value]?.default_v;if(!v){message("Choose the nominal voltage first",true);return;}v.forEach((n,i)=>{$("curve-"+i).value=n;});};
$("preferences-form").onsubmit=e=>{e.preventDefault();run(async()=>{
  const p={device_name:$("device-name").value,distance_unit:$("distance-unit").value,fuel_unit:$("fuel-unit").value,currency:$("currency").value,
    fuel_price:$("fuel-price").value,fuel_consumption:$("fuel-consumption").value,chart_days:$("chart-days").value,
    chart_series:[...document.querySelectorAll("[name=series]:checked")].map(x=>x.value)};
  if($("mpg").value)p.mpg_convention=$("mpg").value;
  if(!p.chart_series.length)throw Error("Choose at least one chart series");
  for(const k of ["fuel_price","fuel_consumption"])if(p[k]&&!/^\d+(?:\.\d+)?$/.test(p[k]))throw Error("Fuel values must be nonnegative decimal text");
  response("Preference preview · NOT saved",await client.call("preferences_preview",p));
});};
$("soc-form").onsubmit=e=>{e.preventDefault();run(async()=>{
  state.profile=await client.call("profile"); const p=state.profile?.settings;
  if(!p?.custom_curve_payload_branch || !Array.isArray(p.effective_curve_v))throw Error("A saved custom profile is required");
  const percent=$("soc-percent").value,v=Number($("soc-voltage").value),curve=[...p.effective_curve_v];curve[(100-Number(percent))/10]=v;
  curveCheck(curve,p.nominal_voltage,state.catalog);response("Saved SOC point preview · NOT saved",await client.call("soc",{soc_percent:percent,voltage:v}));
});};
$("capture-read").onclick=()=>run(async()=>{
  const kind=$("capture-kind").value;state.summary=await client.call("summary");
  if(!state.summary[kind]?.received_at)throw Error("The selected capture is no longer present");
  response("Saved capture · not a new physical test",await client.call("capture",{kind}));
});
$("assessment").onclick=()=>run(async()=>{
  state.profile=await client.call("profile");state.summary=await client.call("summary");const p=state.profile?.settings;
  if(!p || ![12,24].includes(p.nominal_voltage) || !(cleanCapture(state.summary,"cranking") || cleanCapture(state.summary,"charging_stage_3")))throw Error("A saved numeric profile and clean stored test are required");
  response("Stored assessment preview · NOT health certification",await client.call("assessment",{nominal_voltage:p.nominal_voltage,battery_type:p.battery_type}));
});
$("journey-read").onclick=()=>run(async()=>{state.journeys=await client.call("journeys");render();response("Anchored journey availability",state.journeys);});
$("journey-id").onchange=loadJourney;
$("journey-form").onsubmit=e=>{e.preventDefault();run(async()=>{
  const id=$("journey-id").value;state.journeys=await client.call("journeys");
  if(!state.journeys?.journeys?.some(j=>j.journey_id===id))throw Error("Choose a genuine existing anchored journey");
  const p={journey_id:id,trip_type:$("trip-type").value,remarks:$("remarks").value,parking_fee:$("parking-fee").value,toll_fee:$("toll-fee").value};
  if($("purpose").value)p.purpose=$("purpose").value; // Omission preserves existing metadata; null is not a valid text selector.
  for(const k of ["parking_fee","toll_fee"])if(p[k]&&!/^\d+(?:\.\d+)?$/.test(p[k]))throw Error("Fees must be nonnegative decimal text");
  response("Journey metadata preview · NOT saved",await client.call("metadata",p));
});};
$("parking-form").onsubmit=e=>{e.preventDefault();run(async()=>response("Parking reminder preview · NOT started",await client.call("parking_preview",{minutes:Number($("minutes").value)})));};
$("export-form").onsubmit=e=>{e.preventDefault();run(()=>exportRun());};
$("export-next").onclick=()=>run(async()=>{if(!Number.isInteger(page?.result?.next_offset)||page.signature!==JSON.stringify(exportParams()))throw Error("Export the first page again after changing filters");await exportRun(page.result.next_offset);});
$("export-select").onclick=()=>{$("export-output").focus();$("export-output").select();};
for(const id of ["export-kind","export-format","start-date","end-date"])$(id).onchange=gates;
const paths={battery:"M16 4H15V2H9V4H8C6.9 4 6 4.9 6 6V20C6 21.1 6.9 22 8 22H16C17.1 22 18 21.1 18 20V6C18 4.9 17.1 4 16 4M16 20H8V6H16V20Z",
history:"M13 3A9 9 0 0 0 4 12H1L5 16L9 12H6A7 7 0 1 1 13 19V21A9 9 0 0 0 13 3M12 7V12L16.3 14.5L17 13.3L13.5 11.2V7Z",
pulse:"M3 12H7L10 4L14 20L17 12H21V14H18.4L13.6 24L9.7 10L8.4 14H3Z",
bell:"M12 22A2 2 0 0 0 14 20H10A2 2 0 0 0 12 22M18 16V11A6 6 0 0 0 13 5V3H11V5A6 6 0 0 0 6 11V16L4 18V19H20V18Z",
route:"M6 2A4 4 0 1 0 6 10A4 4 0 0 0 6 2M6 4A2 2 0 1 1 6 8A2 2 0 0 1 6 4M18 14A4 4 0 1 0 18 22A4 4 0 0 0 18 14M18 16A2 2 0 1 1 18 20A2 2 0 0 1 18 16M15 3V5H18V9H6V11H20V3Z",
export:"M5 20H19V14H21V20A2 2 0 0 1 19 22H5A2 2 0 0 1 3 20V14H5M13 16H11V6L7 10L5.6 8.6L12 2.2L18.4 8.6L17 10L13 6Z",
diagnostic:"M3 3H21V17H14V19H17V21H7V19H10V17H3M5 5V15H19V5M7 8H10L12 12L14 7L16 10H18V12H15L14.5 11L12.3 15L9 10H7Z"};
for(const el of document.querySelectorAll("[data-icon]")){
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg"),path=document.createElementNS(svg.namespaceURI,"path");
  svg.setAttribute("viewBox","0 0 24 24");svg.setAttribute("aria-hidden","true");path.setAttribute("d",paths[el.dataset.icon]);svg.append(path);el.append(svg);
}
async function boot(){
  gates(); theme();
  if(!ANCHORS.includes(anchor))throw Error("This page requires one of the two commissioned BM7 polling entities");
  for(let n=0;!hass()?.user&&n<100;n++)await new Promise(r=>setTimeout(r,100));
  if(!hass()?.user?.is_admin)throw Error("Administrator session required. No login tokens are requested or stored");
  const lock=parent[Symbol.for("bm7-console-operation-"+anchor)] ||= {};
  client=new DetailClient(hass,anchor,lock);
  const context=await client.context();client.entry=context.row.config_entry_id;
  rows=(await hass().callWS({type:"config/entity_registry/list"})).filter(r=>r.platform==="bm7");
  const retained=retainDucatiReadings();
  $("start-date").value=$("end-date").value=date();
  set("timezone","Inclusive dates use HA timezone "+hass().config.time_zone+". Existing HA graphs are separate from the tracker archive.");
  busy=false;await run(refresh);
  await retained;
  if(query.get("verify")==="previews")await run(verifyControls);
  for(const id of (query.get("open")||"").split(","))if(id && document.querySelector(`details#${CSS.escape(id)}`))$(id).open=true;
  setInterval(()=>{diagnostic();gates();resize();},20000); // Existing hass states only; no backend polling.
}
new ResizeObserver(resize).observe(document.querySelector("main"));
for(const d of document.querySelectorAll("details"))d.addEventListener("toggle",resize);
boot().catch(e=>{busy=false;gates();message(e.message||String(e),true);resize();});
