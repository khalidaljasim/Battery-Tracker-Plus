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
