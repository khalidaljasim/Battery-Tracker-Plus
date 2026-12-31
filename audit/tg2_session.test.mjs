import test from "node:test";
import assert from "node:assert/strict";
import {
  groupSensors, chargingPreview,
  crankSummary,
  crankSchedule,
  request,
  contracts,
} from "../www/bm7-console/session.mjs";

test("bind renamed sensors only to their own BM7 entry", () => {
  const rows = ["a", "b"].map((id) => ({
    platform: "bm7",
    entity_id: "sensor.custom_" + id,
    unique_id: "bm7_last_successful_poll_" + id,
    config_entry_id: id,
  }));
  const groups = groupSensors([...rows, { ...rows[0], platform: "other" }]);
  assert.equal(groups.get("a").get("last_successful_poll"), "sensor.custom_a");
  assert.equal(groups.get("b").get("last_successful_poll"), "sensor.custom_b");
  assert.throws(() => groupSensors([...rows, rows[1]]));
});

test("fail closed before dispatch", async () => {
  let sent = 0;
  const hass = {
    user: { is_admin: true },
    connected: true,
    async callWS(q) {
      if (q.type === "config_entries/get_single")
        return {
          config_entry: { entry_id: "a", domain: "bm7", state: "loaded" },
        };
      if (q.type === "get_services")
        return {
          bm7: {
            pending_history: {
              response: { optional: true },
              fields: { entry_id: {} },
            },
          },
        };
      sent++;
    },
  };
  for (const [service, args] of [
    ["experimental_capture", {}],
    ["read_tracker", { kind: "charging_stage_1" }],
    ["read_tracker", { kind: "version", entry_id: "b" }],
    ["pending_history", {}],
    ["review_history", { action: "import", enable: true }],
  ])
    await assert.rejects(request(hass, "a", service, args));
  await assert.rejects(request(hass, "b", "pending_history"), /unavailable/);
  await assert.rejects(
    request({ ...hass, connected: false }, "a", "pending_history"),
    /offline/,
  );
  await assert.rejects(
    request({ ...hass, user: {} }, "a", "pending_history"),
    /Administrator/,
  );
  assert.equal(sent, 0);
  for (const data of [{action:"apply",mode:"clock"}, {action:"review",mode:"profile",token:"bad"}, {action:"review",mode:"unlock"}])
    await assert.rejects(request(hass, "a", "tracker_setup", data), /Invalid tracker setup/);
  assert.equal(Object.keys(contracts).length, 9);
});

test("TG2 names and routes never depend on address titles or registry order", async () => {
  const { identity, viewPath } = await import("../www/bm7-console/session.mjs");
  for (const [slug, name, route] of [
    ["ducati_panigale_v4_speciale", "Ducati Panigale V4 Speciale", "ducati"],
    ["honda_cbr600rr", "Honda CBR600RR", "honda"],
  ]) {
    const sensors = new Map([
      ["poll_outcome", "sensor." + slug + "_poll_outcome"],
    ]);
    assert.deepEqual(identity(sensors, {}, []), {
      name,
      path: "/testing-ground-2/battery-motorcycle-" + route,
    });
  }
  const sensors = new Map([["poll_outcome", "sensor.custom"]]);
  const states = {
    "sensor.custom": {
      attributes: { friendly_name: "Sport bike Poll outcome" },
    },
  };
  assert.equal(identity(sensors, states, []).name, "Sport bike");
  assert.equal(
    identity(sensors, states, [{ name_by_user: "Tourer" }]).name,
    "Tourer",
  );
  assert.equal(
    identity(sensors, {}, [{ name: "BM7 AA:BB:CC:DD:EE:FF" }]).name,
    "Battery tracker",
  );
  assert.equal(
    identity(sensors, {}, [{ name: "BM7 AABBCCDDEEFF" }]).path,
    null,
  );
  assert.equal(viewPath, "/testing-ground-2/battery-tracker-plus");
});

test("24-hour charts require three valid five-minute means per interval", async () => {
  const { quarterHours } = await import("../www/bm7-console/session.mjs");
  const end = 86400000;
  const samples = [0, 1, 2, 3, 5, 6, 7, 8].map((i) => ({
    start: i * 300000,
    mean: i,
  }));
  samples[7].mean = null;
  const values = quarterHours(samples, end);
  assert.equal(values.length, 96);
  assert.deepEqual(values.slice(0, 3), [1, null, null]);
  assert.equal(values.at(-1), null);
  assert.equal(quarterHours([...samples, samples[0]], end)[0], null);
});

import {bounded, presence} from "../www/bm7-console/session.mjs";

test("presence separates link, passive evidence and freshness", () => {
  const now = Date.now(), stamp = new Date(now).toISOString();
  const poll = {state:"success",attributes:{last_success:stamp,ble_state:"idle", advertisement_at:stamp}};
  assert.equal(presence(poll,true,now).link, "Disconnected · idle");
  assert.equal(presence(poll,true,now).label,"Available");
  assert.equal(presence(poll,true,now+610000).label,"Stale reading");
  assert.equal(presence(poll,true,now+610000).recent,false);
  Object.assign(poll.attributes,{ble_state:"connected",operation:"history",operation_started:stamp});
  assert.equal(presence(poll,true,now).link,"Connected");
  assert.equal(presence(poll,false,now).link,"Unknown");
  assert.equal(presence(poll,true,now+190000).link,"Unknown");
  poll.attributes.restored=true;
  assert.equal(presence(poll,true,now).link,"Unknown");
});

test("a stalled RPC expires and a stale view cannot dispatch", async () => {
  await assert.rejects(bounded(new Promise(()=>{}),10), /timed out/);
  const hass = {user:{is_admin:true}, callWS:async q=>{
    if(q.type==="config_entries/get_single")return {config_entry:{domain:"bm7",entry_id:"a",state:"loaded"}};
    if(q.type==="get_services")return {bm7:{read_tracker:{response:{optional:false},fields:{entry_id:{},kind:{}}}}};
    assert.fail("unexpected dispatch");
  }};
  await assert.rejects(request(hass,"a","read_tracker",{kind:"version"},()=>false),/View changed/);
});

test("crank receipt separates link, response, archive and legacy state", () => {
  assert.match(crankSummary("timeout", 0, false), /No reply/);
  assert.match(crankSummary("timeout", 1, true), /Partial response/);
  assert.match(crankSummary("remote_disconnect", 0, false), /link lost/);
  assert.match(crankSummary("no_data_candidate", 1, true, "not_positive_candidate"), /FF.*1 frame.*No new event/);
  assert.match(crankSummary("end_marker_candidate", 2, true, "duplicate"), /Already saved/);
  assert.match(crankSummary("not_positive_candidate"), /reason unavailable/);
  assert.match(crankSummary("end_marker_candidate", 2, true, "save_failed"), /Save failed/);
});

import {pollSummary} from "../www/bm7-console/session.mjs";

test("recovery labels and stale reading suppression are independent per entry", () => {
  const now = Date.now(), stamp = new Date(now).toISOString();
  const a = {state:"failed",attributes:{ble_state:"idle",last_success:stamp,last_failure_stage:"subscribe"}};
  const b = {state:"success",attributes:{ble_state:"idle",last_success:stamp}};
  const get = p => pollSummary(p,true,now);
  assert.equal(get(a).status,"Unavailable");
  assert.match(get(a).reason,/subscribe/);
  assert.equal(get(a).reporting,false);
  Object.assign(a.attributes,{operation:"poll",operation_started:stamp,ble_state:"connecting"});
  assert.equal(get(a).status,"Retrying");
  a.attributes.ble_state = "connected";
  assert.equal(get(a).status,"Connected");
  assert.equal(get(a).reporting,false);
  assert.equal(get(b).status,"Reporting");
  assert.equal(pollSummary(b,true,now+610000).status,"Last known");
  assert.equal(pollSummary(b,true,now+610000).reporting,false);
  assert.equal(pollSummary(a,false,now).status,"HA offline");
});

test("scheduled reads distinguish alerts, stopped and blocked schedules", () => {
  const data = {running:true, crank_enabled:true, crank_ready:true, crank_alerts_enabled:false};
  assert.match(crankSchedule(data), /Ready/);
  assert.match(crankSchedule({...data,running:false}), /stopped/);
  assert.match(crankSchedule({...data,history_inbox_full:true}), /pending history/);
  assert.match(crankSchedule({...data,crank_profile:"ineligible"}), /Unavailable/);
  assert.equal(crankSchedule({...data,crank_enabled:false,crank_alerts_enabled:true}), "Off");
  assert.equal(crankSchedule({}), "Unknown");
});

test("charging preview waits for each tap, counts 6 to 0 and never creates a result", () => {
  const flow = chargingPreview();
  const other = chargingPreview();
  for (let step = 1; step <= 3; step++) {
    assert.deepEqual(flow.tick(), {step, remaining:null});
    assert.equal(flow.tap().remaining, 6);
    assert.equal(flow.tick().remaining, 5);
    assert.equal(flow.tap().remaining, 5);
    assert.deepEqual(Array.from({length:5}, () => flow.tick().remaining), [4,3,2,1,0]);
    assert.deepEqual(other.snapshot(), {step:1, remaining:null});
  }
  assert.deepEqual(flow.tap(), {step:4, remaining:null});
  flow.cancel();
  flow.tap();
  flow.tick();
  flow.cancel();
  assert.deepEqual(flow.tick(), {step:1, remaining:null});
});
