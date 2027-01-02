"""Intercept every browser request. No HA or real tracker connection."""

import json
import sys
from pathlib import Path
from shutil import which
from urllib.parse import parse_qs, urlsplit

import yaml
from build_pair import ASSETS, identity
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "www/bm7-console"
SCHEMAS = yaml.safe_load((ROOT / "custom_components/bm7/services.yaml").read_text())
BUILD = identity({n: (UI / n).read_bytes() for n in ASSETS})
seen = set()
HOST = """<meta charset="utf-8"><home-assistant></home-assistant>
<script>
window.addEventListener("hass-more-info",e=>window.more=e.detail.entityId);window.calls=[];window.stats=[];
const rows=[], states={};
for(const id of ["A","B"]){
  for(const [key,state] of Object.entries({poll_outcome:id==="A"?"success":"failed",voltage:"13.26",percentage:"78",temperature:"22",state:"battery_ok",bluetooth_scanner:"hci0 (AA:BB:CC:11:22:33)",rssi:"-86",experimental_firmware_version_candidate:"2.1"})){
    const model=id==="A"?"ducati_panigale_v4_speciale":"honda_cbr600rr";
    const entity_id="sensor."+model+"_"+key;
    rows.push({device_id:"device"+id,platform:"bm7",config_entry_id:id,unique_id:"bm7_"+key+"_"+id,entity_id});
    states[entity_id]={state,attributes:{ble_state:"idle",last_success:new Date().toISOString(),successful_polls:1183,failed_polls:226,consecutive_failures:0,last_duration_seconds:3.913,success_rate:84,unit_of_measurement:{voltage:"V",temperature:"°C",rssi:"dBm"}[key]}};
  }
}
const schemas=SCHEMAS;
for(const s of Object.values(schemas))s.response={optional:false};
window.hass=document.querySelector("home-assistant").hass={
  connected:true, user:{is_admin:true},config:{time_zone:"UTC"}, states,
  async callWS(q){
    if(q.type==="config/entity_registry/list")return rows;
    if(q.type==="config/device_registry/list")return [{id:"deviceB",name_by_user:"Honda CBR600RR"},{id:"deviceA",name_by_user:"Ducati Panigale V4 Speciale"}];
    if(q.type==="config_entries/get_single")return {config_entry:{domain:"bm7",state:"loaded",entry_id:q.entry_id,title:q.entry_id==="A"?"BM7 AA:BB:CC:00:00:01":"BM7 AABBCC000002"}};
    if(q.type==="recorder/statistics_during_period"){
       stats.push(q);
       if(q.statistic_ids.some(k=>k.includes("honda"))) throw Error("No data");
       return Object.fromEntries(q.statistic_ids.map((id,j)=>[id,Array.from({length:288},(_,i)=>({
       start:Date.parse(q.start_time)+i*300000,mean: i===60?null:[13.27,78,22][j]+[0.05,2,1][j]*(0.8*Math.sin(i/32)+0.08*Math.cos(i/2)+0.12*Math.sin(i/8))
       }))]));
    }
    if(q.type==="get_services")return {bm7:schemas};
    if(q.type!=="call_service" || q.domain!=="bm7" || !q.return_response)throw Error("Invalid request");
    calls.push(q);
    const data=q.service_data;
    switch(q.service){
      case "pending_history":return {response:{schedule:{rolling_supported:true,rolling_count:0,rolling_limit:96,running:false,crank_enabled:true,crank_alerts_enabled:false},pending:[{pending_id:"sample1",can_anchor:true,outcome:"eligible",received_at:"2025-01-01T09:00:00Z"}]}};
      case "history_calendar":return {response:{days:[{date:data.day,eligible_count:1,excluded_count:0,low_voltage_candidate:false}],points:[{value:12.6,timestamp:"2025-01-05T09:01:00Z"}],timezone:"UTC"}};
      case "test_history":
        if(window.delayArchive)return new Promise(resolve=>window.releaseArchive=resolve);
        if(window.emptyArchive)return {response:{records:[],next_offset:null}};
        if(data.offset===1 && data.revision==="r1")
          return {response:{revision:"r1",records:[{id:"older",decoded_summary:{voltage_v:10.73,duration_ms:710}}],next_offset:null}};
        if(data.kind==="charging_stage_3"){
          const ripple_mv={percent:6,band:"normal"};
          if(data.record_id)return {response:{record:{id:"charge",display:{profile:{source:"comparison",nominal_voltage:data.nominal_voltage,battery_type:data.battery_type},gauges:{ripple_mv,no_load_v:{band:"normal",percent:69,limits_v:[13,14.7]},load_v:{band:"normal",percent:65,limits_v:[13,14.7]}}}}}};
          return {response:{records:[{id:"charge",source:window.guided?"guided_notification":"passive_notification",status_label_candidate:"voltage_ok",display:{profile:null,gauges:{ripple_mv}},decoded_summary:{no_load_v:13.83,load_v:13.5,ripple_mv:3}}],next_offset:null}};
        }
        if(data.record_id)return {response:{record:{id:"saved",decoded:{curve_samples_raw:[1290,1073,0,1100,1230],apk_curve_voltage_candidate_v:[12.9,10.73,11,12.3]}}}};
        return {response:{schedule:{running:false,rolling_supported:true,crank_enabled:false},revision:"r1",records:[{id:"saved",display:{profile:{nominal_voltage:12,battery_type:2,source:"capture"},gauges:{voltage_v:{percent:69,limits_v:[8,16],band:"normal"}}},decoded_summary:{voltage_v:11.6,duration_ms:200,curve_raw_sample_count:5},conflicting_event_candidate:true}],next_offset:1}};
      case "review_history":return {response:{accepted:true,inserted:1,duplicates:0,persisted:data.action==="import"}};
      case "charging_test":if(data.action==="step_3")window.guided=true;return {response:{token:"a".repeat(32),next_stage:({connect:1,step_1:2,step_2:3})[data.action],state:data.action==="step_3"?"archived_candidate":"ready"}};
      case "read_tracker":return {response:{outcome:"no_data_candidate"}};
      case "history_schedule":return {response:{running:true,interval_seconds:900}};
      case "tracker_setup":return {response:data.action==="review"?{mode:data.mode,observations:{provider_available:!!window.vendor},can_apply:data.mode==="clock"||!!window.vendor,token:data.mode==="clock"||window.vendor?"a".repeat(32):null,profile:data.mode==="clock"?null:{nominal_voltage:12,profile_label:"Lithium",application_label:"MotorCycle"}}:{outcome:"clock_sent_unverified"}};
      case "import_charge":return {response:{outcome:"duplicate"}};
      default:throw Error("Unexpected service");
    }
  }
}
</script>
<iframe style="width:100%;border:0" sandbox="allow-same-origin allow-scripts allow-forms allow-top-navigation-by-user-activation"></iframe>
<script>
const workspace="/testing-ground-2/battery-tracker-plus";
history.replaceState(null,"",workspace);
function navigate(){
 const name=location.pathname.split("/").at(-1);
 const bike={"battery-motorcycle-ducati":"ducati_panigale_v4_speciale","battery-motorcycle-honda":"honda_cbr600rr"}[name];
 if(!bike && location.pathname!==workspace) throw Error("Invalid view");
 const old=document.querySelector("iframe"), frame=old.cloneNode(false);
 frame.src="/local/bm7-console-tg2-rc3/"+(bike?"detail.html?v=BUILD&entity=sensor."+bike+"_poll_outcome":"index.html?v=BUILD");
 old.replaceWith(frame);
}
addEventListener("location-changed",navigate);
addEventListener("popstate",navigate);
navigate();
</script>"""


def route(req):
    url = urlsplit(req.request.url)
    assert url.netloc == "ha.invalid"
    name = url.path.removeprefix("/local/bm7-console-tg2-rc3/").removeprefix("/")
    if name == "host":
        req.fulfill(
            content_type="text/html",
            body=HOST.replace("SCHEMAS", json.dumps(SCHEMAS)).replace("BUILD", BUILD),
        )
    elif name in {
        "index.html",
        "detail.html",
        "battery.css",
        "battery.mjs",
        "session.mjs",
    }:
        assert parse_qs(url.query)["v"] == [BUILD]
        seen.add(name)
        req.fulfill(
            headers={
                "Cache-Control": "public, max-age=2678400",
                "X-Frame-Options": "SAMEORIGIN",
            },
            path=UI / name,
            content_type="text/javascript"
            if name.endswith(".mjs")
            else ("text/css" if name.endswith(".css") else "text/html"),
        )
    else:
        req.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page(viewport={"width": 390, "height": 890})
    page.set_default_timeout(3000)
    page.set_default_navigation_timeout(20000)
    page.route("**/*", route)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("https://ha.invalid/host")
    f = page.frame_locator("iframe")
    f.get_by_text("Ducati Panigale V4 Speciale").wait_for()
    cards = f.locator("article")
    assert cards.count() == 2 and "13.26" in cards.first.inner_text()
    assert "22 °C" in cards.first.inner_text()
    assert "13.26" not in cards.last.inner_text()
    assert not page.evaluate("calls.length")
    for width in (320, 360, 390, 820, 1024):
        for dark in (True, False):
            page.set_viewport_size({"width": width, "height": 890})
            page.evaluate("value=>hass.themes={darkMode:value}", dark)
            f.get_by_text("Refresh", exact=True).click()
            f.get_by_text("Ducati Panigale V4 Speciale").wait_for()
            assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")
            assert f.locator(".badge").first.evaluate(
                "e=>parseFloat(getComputedStyle(e).fontSize)>=0.8*parseFloat(getComputedStyle(document.documentElement).fontSize)"
            )
            for badge in cards.locator(".badge").all():
                assert badge.evaluate("""e => {
                    const range = document.createRange();
                    range.selectNodeContents(e);
                    const box = e.getBoundingClientRect();
                    const card = e.closest('article').getBoundingClientRect();
                    return range.getClientRects().length === 1 &&
                        box.left >= card.left && box.right <= card.right;
                }"""), (width, badge.inner_text())
            assert "AA:BB" not in f.locator("body").inner_text()
    page.set_viewport_size({"width": 390, "height": 890})
    if len(sys.argv) > 1:
        page.screenshot(path=sys.argv[1])
    cards.first.get_by_text("Tracker details", exact=False).click()
    f.get_by_text("Battery history", exact=False).first.wait_for()
    assert not page.evaluate("calls.length")
    assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")

    assert page.url.endswith("/battery-motorcycle-ducati")
    assert seen == ASSETS
    assert f.locator("#cards > header h2").count() == 1
    assert f.locator(".gauge").count() == 1
    assert f.locator(".trend").count() == 3
    f.get_by_role("button", name="Voltage sensor details").click()
    assert page.evaluate("more") == "sensor.ducati_panigale_v4_speciale_voltage"
    assert f.locator(".trend.voltage rect").count() == 95
    assert f.locator("#cards").inner_text().count("13.26 V") == 1
    assert "Battery Tracker Plus" not in f.locator("#toolbar").inner_text()
    assert page.evaluate(
        "stats.length===1 && stats[0].statistic_ids.every(k=>k.includes('ducati'))"
    )
    assert f.locator("main").evaluate(
        "e=>parseFloat(getComputedStyle(e).paddingBottom)>=110"
    )
    f.locator("summary").nth(2).click()
    assert "hci0" in f.locator("body").inner_text()
    assert "AA:BB" not in f.locator("body").inner_text()
    assert "1183" in f.locator("body").inner_text()
    f.locator("summary").nth(2).click()
    for width in [340, 840]:
        page.set_viewport_size({"width": width, "height": 1100})
        assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")
        assert f.locator("main").evaluate(
            "e=>e.getBoundingClientRect().bottom-e.querySelector('details:last-child').getBoundingClientRect().bottom>110"
        )
        if width == 340 and len(sys.argv) > 1:
            page.screenshot(
                path=str(Path(sys.argv[1]).with_name("mobile.png")), full_page=True
            )
    page.evaluate("hass.themes={darkMode:true}")
    f.get_by_text("Refresh", exact=True).click()
    f.locator(".trend.voltage").wait_for()

    def click(label):
        f.get_by_role("button", name=label, exact=True).click()

    def expand(index):
        f.locator("summary").nth(index if index == 0 else index + 1).click()

    if len(sys.argv) > 1:
        page.screenshot(
            path=str(Path(sys.argv[1]).with_name("detail.png")), full_page=True
        )
    expand(0)
    click("Show day")
    f.get_by_text("12.6 – 12.6 V").wait_for()
    assert page.evaluate("calls.every(q=>q.service!=='test_history')")
    click("Cranking test")
    f.get_by_text("11.6 V").wait_for()
    f.get_by_text("10.73 – 12.9 V").wait_for()
    if len(sys.argv) > 1:
        f.locator(".test-pane").screenshot(path=str(Path(sys.argv[1]).with_name("crank.png")))
    assert f.locator(".crank-chart text").all_text_contents()[-1]=="6s"
    assert "18 V" in f.locator(".crank-chart text").all_text_contents()
    assert f.locator(".crank-chart path").get_attribute("d").startswith("M43.46 ")
    f.get_by_label("Curve view").select_option("raw")
    assert f.locator(".plot path").get_attribute("d").count("M") == 2
    click("Previous result")
    f.get_by_text("710 ms").wait_for()
    click("Newer result")
    f.locator(".crank-chart").wait_for()
    click("‹ Back to overview")
    page.evaluate("window.delayArchive=true")
    click("Cranking test")
    page.wait_for_function("!!window.releaseArchive")
    click("‹ Back to overview")
    page.evaluate("window.delayArchive=false")
    click("Charging test")
    page.evaluate("releaseArchive({response:{records:[]}})")
    f.get_by_text("Charging voltage OK").wait_for()
    f.get_by_text("Received during a Bluetooth connection.", exact=False).wait_for()
    assert f.locator(".meter-track").count()==1
    assert f.locator(".voltage-scale").count()==2
    before_preview = page.evaluate("calls.length")
    click("Preview charging steps")
    click("Preview step 1")
    click("Close preview")
    click("Preview charging steps")
    for stage in range(1, 4):
        f.get_by_role("button", name=f"Preview step {stage}").wait_for(timeout=10000)
        click(f"Preview step {stage}")
        f.get_by_text("6 s", exact=True).wait_for()
    f.get_by_text("Preview finished", exact=True).wait_for(timeout=10000)
    click("Close preview")
    assert page.evaluate("calls.length") == before_preview
    f.get_by_text("Charging voltage OK").wait_for()
    click("Compare with historical profile")
    f.get_by_label("Test-time profile").select_option("12-2")
    f.get_by_label("Profile evidence").fill("test fixture")
    click("Compare ranges")
    f.get_by_text("One-time comparison",exact=False).wait_for()
    assert f.locator(".meter-track").count()==3
    assert "13.83 V" in f.locator(".event-card:visible").inner_text()
    assert "13.5 V" in f.locator(".event-card:visible").inner_text()
    assert "3 mV" in f.locator(".event-card:visible").inner_text()
    if len(sys.argv) > 1:
        f.locator(".test-pane").screenshot(path=str(Path(sys.argv[1]).with_name("charge.png")))
    for width in (320,390,820):
        page.set_viewport_size({"width":width,"height":1100})
        assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")
    click("‹ Back to overview")
    page.evaluate("window.emptyArchive=true")
    for label, count in [("Cranking test",1),("Charging test",3)]:
        click(label)
        f.get_by_text("No saved result",exact=True).wait_for()
        assert f.locator(".meter-track").count()==count
        assert not f.locator(".meter-fill").count()
        assert f.locator(".empty-wave").count()==int(count==1)
        if count == 3:
            click("Preview charging steps")
            click("Preview step 1")
            assert not f.get_by_text("No saved result",exact=True).is_visible()
        else:
            assert not f.get_by_text("Preview charging steps").count()
        click("‹ Back to overview")
    page.evaluate("window.emptyArchive=false")
    assert page.evaluate("calls.every(q=>['history_calendar','test_history'].includes(q.service))")
    click("Charging test")
    click("Start testing")
    click("Confirm")
    f.get_by_role("button", name="Test step 1").wait_for()
    click("Stop test")
    page.wait_for_function("calls.at(-1).service_data.action === 'stop'")
    click("Start testing")
    click("Confirm")
    for step in range(1, 4):
        f.get_by_role("button", name=f"Test step {step}").wait_for(timeout=10000)
        click(f"Test step {step}")
        if step < 3:
            f.get_by_text("6 s", exact=True).wait_for()
    f.get_by_text("Final response saved.", exact=False).wait_for()
    f.get_by_text("Guided charging test · Final response", exact=False).wait_for()
    assert page.evaluate("calls.filter(q=>q.service==='charging_test').map(q=>q.service_data.action)") == [
        "connect", "stop", "connect", "step_1", "step_2", "step_3"]
    click("‹ Back to overview")
    click("Cranking test")
    click("Enable automatic sync")
    click("Confirm")
    click("Sync cranking result")
    click("Confirm")
    f.locator(".test-pane").get_by_text("No event in this response", exact=False).wait_for()
    assert page.evaluate("calls.find(q=>q.service==='read_tracker').service_data.synchronize")
    click("‹ Back to overview")
    expand(2)
    click("Review inbox")
    f.get_by_label("Select a capture").select_option("sample1")
    f.get_by_label("Newest sample").fill("2025-01-01T08:30:00Z")
    source = f.get_by_label("Independent timestamp")
    source.fill("test")
    click("Preview")
    source.fill("corrected")
    assert not f.get_by_text("Import reviewed samples").count()
    click("Preview")

    click("Import reviewed samples")
    click("Confirm")
    expand(3)
    n = page.evaluate("calls.length")
    poll = "sensor.ducati_panigale_v4_speciale_poll_outcome"
    page.evaluate("""id => Object.assign(hass.states[id].attributes,
        {crank_profile:"ineligible",crank_attempt:new Date().toISOString(),
         crank_result:"timeout",crank_frames:1,crank_header:true,crank_archive:"not_positive_candidate"})""",poll)
    reads = f.locator('details[data-area="Tracker reads"] select')
    reads.select_option("cranking")
    f.get_by_text("Crank reads are unavailable",exact=False).wait_for()
    f.get_by_text("Partial response timed out",exact=False).wait_for()
    assert f.get_by_text("Request from tracker", exact=True).is_disabled()
    assert f.get_by_text("Cranking test",exact=True).is_enabled()
    reads.select_option("version")
    assert f.get_by_text("Request from tracker",exact=True).is_enabled()
    page.evaluate("id => hass.states[id].attributes.crank_profile='eligible'",poll)
    assert page.evaluate("calls.length")==n
    click("Request from tracker")
    assert "Ducati Panigale V4 Speciale" in f.locator(".confirm").inner_text()
    assert "AA:BB" not in f.locator(".confirm").inner_text()
    click("Cancel")
    assert page.evaluate("calls.length") == n
    click("Request from tracker")
    click("Confirm")
    expand(4)
    click("Check schedule")
    f.get_by_text("Paused · history schedule stopped", exact=True).wait_for()
    f.get_by_text("Abnormal crank alerts", exact=True).wait_for()
    assert page.evaluate("calls.at(-1).service") == "pending_history"
    assert f.get_by_label("Schedule mode").input_value() == "sync"
    click("Start schedule")
    click("Confirm")
    expand(5)
    f.get_by_label("Encrypted final").fill("0" * 32)
    f.get_by_label("Original receipt").fill("2025-01-01T08:30:00Z")
    click("Import local result")
    click("Confirm")
    expand(6)
    f.get_by_label("Device change").select_option("profile")
    click("Review tracker setup")
    f.get_by_text("Profile preview only. No supported vendor authorization. Tracker unchanged.", exact=True).wait_for()
    assert not f.get_by_role("button", name="Confirm", exact=True).count()
    assert page.evaluate("calls.at(-1).service_data.action") == "review"
    page.evaluate("window.vendor=true")
    click("Review tracker setup")
    f.get_by_text("This sends the tracker address to the vendor", exact=False).first.wait_for()
    click("Cancel")
    assert page.evaluate("calls.at(-1).service_data.action") == "review"
    page.evaluate("window.vendor=false")
    f.get_by_label("Device change").select_option("clock")
    click("Review tracker setup")
    click("Cancel")
    assert page.evaluate("calls.at(-1).service_data.action") == "review"
    click("Review tracker setup")
    click("Confirm")
    f.get_by_text("Clock sent. Tracker time unverified.", exact=True).first.wait_for()
    assert page.evaluate("calls.at(-1).service_data.action") == "apply"
    calls = page.evaluate("calls")
    assert next(c for c in calls if c["service"] == "history_schedule")["service_data"]["automatic_sync"] is True
    assert {c["service"] for c in calls} == set(SCHEMAS)
    assert all(c["service_data"]["entry_id"] == "A" for c in calls)
    assert [
        c["service_data"]["action"] for c in calls if c["service"] == "review_history"
    ] == ["preview", "preview", "import"]
    # Hold a real click at the simulated HA boundary. No timed-out action
    # may freeze other sections, reconnect itself or redraw a new view.
    page.evaluate("""() => {
      const prior=hass.callWS.bind(hass);
      hass.callWS=q=>q.service==="read_tracker"?new Promise(r=>window.finishRead=r):prior(q);
    }""")
    click("Request from tracker")
    click("Confirm")
    page.wait_for_function("!!window.finishRead")
    assert f.get_by_text("Refresh", exact=True).is_enabled()
    assert f.get_by_text("Cranking test", exact=True).is_enabled()
    assert f.get_by_text("Request from tracker", exact=True).is_disabled()
    click("Refresh")
    expand(3)
    assert f.get_by_text("Request from tracker", exact=True).is_disabled()
    page.evaluate("finishRead({response:{outcome:'late'}})")
    f.get_by_text("Request from tracker", exact=True).click()
    click("Cancel")
    assert "late" not in f.locator("#status").inner_text()
    page.evaluate("""Object.assign(hass.states["sensor.ducati_panigale_v4_speciale_poll_outcome"].attributes,
        {operation:"cranking",operation_started:new Date().toISOString(),ble_state:"connected"})""")
    f.get_by_text("Connected", exact=True).wait_for()
    assert f.get_by_text("Request from tracker", exact=True).is_disabled()
    assert f.get_by_text("Cranking test", exact=True).is_enabled()
    page.evaluate("""Object.assign(hass.states["sensor.ducati_panigale_v4_speciale_poll_outcome"].attributes,
        {operation:null,ble_state:"idle"})""")
    f.get_by_text("Disconnected · idle", exact=True).wait_for()
    expand(2)
    # Simulate the lost service response with only the browser timeout accelerated.
    f.locator("body").evaluate("""() => {
      const original=window.setTimeout;
      window.setTimeout=(fn,ms,...args)=>original(fn,ms===125000?80:ms,...args);
    }""")
    click("Request from tracker")
    click("Confirm")
    f.locator(".job.error").filter(has_text="timed out").wait_for()
    assert f.get_by_text("Request from tracker", exact=True).is_enabled()
    page.evaluate("finishRead({response:{outcome:'discarded-late-result'}})")
    assert "discarded-late-result" not in f.locator("body").inner_text()
    page.evaluate("schemas.pending_history.response.optional=true")
    click("Review inbox")
    assert page.evaluate("calls.length") == len(calls)
    page.set_viewport_size({"width": 980, "height": 800})
    page.evaluate("hass.themes={darkMode:true}")
    f.get_by_text("All trackers", exact=False).click()
    cards.nth(1).get_by_text("Honda CBR600RR").wait_for()
    assert cards.count() == 2
    assert page.url.endswith("/battery-tracker-plus")
    assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")
    cards.last.get_by_text("Tracker details", exact=False).click()
    f.get_by_text("Battery history", exact=False).first.wait_for()
    assert "13.26" not in cards.first.inner_text()
    expand(0)
    click("Show day")
    assert page.evaluate("calls.at(-1).service_data.entry_id") == "B"
    assert page.url.endswith("/battery-motorcycle-honda")
    assert page.evaluate("stats.at(-1).statistic_ids.every(k=>k.includes('honda'))")
    assert "Recorder history unavailable" in f.locator("body").inner_text()
    page.evaluate("history.back()")
    cards.nth(1).get_by_text("Honda CBR600RR").wait_for()
    assert page.url.endswith("/battery-tracker-plus")
    page.evaluate("hass.user.is_admin=false")
    click("Refresh")
    assert not cards.count()
    assert not errors, errors
    browser.close()
    print("TG2 overview, detail and all nine simulated HA actions passed")
