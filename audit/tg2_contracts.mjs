// Compare the archived clients to a locally supplied redacted snapshot.
// No HA connection. Do not check the input file into source control.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {OPS} from "../experimental/beta13_tg2_detail_extension/www/bm7-console/core.mjs";
import {ACTIONS} from "../experimental/beta13_tg2_detail_extension/www/bm7-console/detail-core.mjs";

const contracts = JSON.parse(readFileSync(new URL("../experimental/beta13_tg2_detail_extension/www/bm7-console/contracts.json", import.meta.url)));
if (process.argv[2]) {
  const {tg2_dependencies: deps} = JSON.parse(readFileSync(process.argv[2]));
  assert.deepEqual(OPS, deps.core);
  assert.deepEqual(ACTIONS, {
    ...Object.fromEntries(deps.detail_reuses_core_operations.map(key => [key, deps.core[key]])),
    ...deps.detail_overrides_or_additions
  });
}
const used = new Set();
for (const [action, defaults] of [...Object.values(OPS), ...Object.values(ACTIONS)]) {
  used.add(action);
  const spec = contracts[action];
  assert.equal(spec.response.optional, false, action);
  assert.ok(spec.fields.entry_id.required, action);
  for (const name of Object.keys(defaults)) assert.ok(spec.fields[name], action);
}
assert.equal(used.size, 22);
assert.equal(Object.keys(contracts).length, 40);
console.log("TG2 dependencies", Object.keys(OPS).length, "core,", Object.keys(ACTIONS).length, "detail,", used.size, "distinct services");
