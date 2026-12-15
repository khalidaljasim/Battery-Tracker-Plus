import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const root=process.env.BM7_CONSOLE_ROOT||"/homeassistant/www/bm7-console";
const {DetailClient, permitted, profileCheck, curveCheck, freshness, ACTIONS}=await import(root+"/detail-core.mjs");
const services=JSON.parse(await readFile(root+"/contracts.json","utf8"));
const catalog={profiles:[{id:"lifepo4",custom:false},{id:"lithium_custom_voltage",custom:true}],applications:{"6":[{id:1}],"12":[{id:1},{id:2}],"24":[{id:4}]},
 curve:{"12":{limits_v:[10,15]}}};
function fixture(){
 const calls=[];let id="fixture-entry-a";
 const hass={user:{is_admin:true},connected:true,callWS:async m=>{
  calls.push(m);if(m.type==="config/entity_registry/get")return {platform:"bm7",config_entry_id:id};
  if(m.type==="config_entries/get_single")return {config_entry:{domain:"bm7",state:"loaded"}};
  if(m.type==="get_services")return {bm7:services};return {response:{persisted_locally:false,tracker_write_performed:false}};
 }};
 return {calls,hass,client:new DetailClient(()=>hass,"sensor.anchor",{}),change:v=>{id=v;}};
}
test("all19mapped actions exist and require responses",()=>{assert.equal(Object.keys(ACTIONS).length,19);for(const [name]of Object.values(ACTIONS))assert.equal(services[name].response.optional,false);});
test("all caller mutation/entry/action overrides rejected",()=>{for(const key of ["commit","entry_id","enable","action","allow_active_test"])assert.throws(()=>permitted("named",{[key]:true}));});
test("unknown physical actions cannot be called",()=>{for(const op of ["capture_new","apply_saved_profile","observe_profile","configure_notifications","reconcile_offset"])assert.throws(()=>permitted(op,{}));});
test("profile compatible applications enforced",()=>{profileCheck({nominal_voltage:"12",profile:"lifepo4",scene:"1"},catalog);assert.throws(()=>profileCheck({nominal_voltage:"24",profile:"lifepo4",scene:"1"},catalog));});
test("custom profile required for curve",()=>{assert.throws(()=>profileCheck({nominal_voltage:"12",profile:"lifepo4",scene:"1",curve:[1]},catalog));});
test("eleven descending bounds/step validated",()=>{const c=Array.from({length:11},(_,i)=>12.9-i/10);curveCheck(c,12,catalog);for(const bad of [c.slice(1),c.map(()=>12),[15.001,...c.slice(1)],[-1,...c.slice(1)]])assert.throws(()=>curveCheck(bad,12,catalog));});
test("staleness not based on availability alone",()=>{const now=Date.now();assert.equal(freshness({last_success:new Date(now-1000).toISOString(),last_outcome:"success"},now).stale,false);assert.equal(freshness({last_success:new Date(now-1000).toISOString(),last_outcome:"failed"},now).stale,true);assert.equal(freshness({last_success:new Date(now-660000).toISOString(),last_outcome:"success"},now).stale,true);assert.equal(freshness({}).stale,true);});
test("entry dynamically resolved and response unwrapped",async()=>{const f=fixture();assert.equal((await f.client.call("profile")).persisted_locally,false);f.change("fixture-entry-b");await f.client.call("profile");assert.equal(f.calls.filter(x=>x.type==="call_service").at(-1).service_data.entry_id,"fixture-entry-b");});
test("profile preview forced commit false",async()=>{const f=fixture();await f.client.call("named",{nominal_voltage:"12",profile:"lifepo4",scene:"1"});const m=f.calls.at(-1);assert.equal(m.return_response,true);assert.equal(m.service_data.commit,false);});
test("nonadmin rejected before network",async()=>{const f=fixture();f.hass.user.is_admin=false;await assert.rejects(f.client.call("profile"),/administrator/);assert.equal(f.calls.length,0);});
test("duplicate pending calls cannot be transmitted",async()=>{const f=fixture();f.client.lock.busy=true;await assert.rejects(f.client.call("profile"),/pending/);assert.equal(f.calls.length,0);});
test("unexpected mutation fails loudly",async()=>{const f=fixture(),original=f.hass.callWS;f.hass.callWS=m=>m.type==="call_service"?Promise.resolve({response:{persisted_locally:true}}):original(m);await assert.rejects(f.client.call("profile"),/Unexpected mutation/);});
test("export dates and parking bounds validated",()=>{for(const minutes of [9,1441,60.1])assert.throws(()=>permitted("parking_preview",{minutes}));assert.throws(()=>permitted("export",{kind:"history",format:"json",start_date:"2026-02-30",end_date:"2026-12-15",timezone:"Asia/Riyadh"}));});
