import test from "node:test";
import assert from "node:assert/strict";
import {
  groupSensors,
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
  assert.equal(Object.keys(contracts).length, 7);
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
