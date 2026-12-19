"""Intercept every browser request. No HA or real tracker connection."""

import json
import sys
from pathlib import Path
from shutil import which

import yaml
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "www/bm7-console"
SCHEMAS = yaml.safe_load((ROOT / "custom_components/bm7/services.yaml").read_text())
HOST = """<meta charset="utf-8"><home-assistant></home-assistant>
<script>
window.calls=[];
const rows=[], states={};
for(const id of ["A","B"]){
  for(const [key,state] of Object.entries({poll_outcome:id==="A"?"success":"failed",voltage:"13.26",percentage:"78",temperature:"22",state:"battery_ok"})){
    const entity_id="sensor.renamed_"+id.toLowerCase()+"_"+key;
    rows.push({platform:"bm7",config_entry_id:id,unique_id:"bm7_"+key+"_"+id,entity_id});
    states[entity_id]={state,attributes:{last_success:"2025-01-05T09:01:00Z",unit_of_measurement:{voltage:"V",temperature:"°C"}[key]}};
  }
}
const schemas=SCHEMAS;
for(const s of Object.values(schemas))s.response={optional:false};
window.hass=document.querySelector("home-assistant").hass={
  connected:true, user:{is_admin:true},config:{time_zone:"UTC"}, states,
  async callWS(q){
    if(q.type==="config/entity_registry/list")return rows;
    if(q.type==="config_entries/get_single")return {config_entry:{domain:"bm7",state:"loaded",entry_id:q.entry_id,title:q.entry_id==="A"?"Track bike":"Road bike"}};
    if(q.type==="get_services")return {bm7:schemas};
    if(q.type!=="call_service" || q.domain!=="bm7" || !q.return_response)throw Error("Invalid request");
    calls.push(q);
    const data=q.service_data;
    switch(q.service){
      case "pending_history":return {response:{schedule:{running:false},pending:[{pending_id:"sample1",can_anchor:true,outcome:"eligible",received_at:"2025-01-01T09:00:00Z"}]}};
      case "history_calendar":return {response:{days:[{date:data.day,eligible_count:1,excluded_count:0,low_voltage_candidate:false}],points:[{value:12.6,timestamp:"2025-01-05T09:01:00Z"}],timezone:"UTC"}};
      case "test_history":return {response:{records:[{decoded_summary:{voltage_v:11.6,duration_ms:200},conflicting_event_candidate:true}],next_offset:null}};
      case "review_history":return {response:{accepted:true,inserted:1,duplicates:0,persisted:data.action==="import"}};
      case "read_tracker":return {response:{outcome:"no_data_candidate"}};
      case "history_schedule":return {response:{running:true,interval_seconds:900}};
      case "import_charge":return {response:{outcome:"duplicate"}};
      default:throw Error("Unexpected service");
    }
  }
}
</script>
<iframe style="width:100%;border:0" src="/index.html"></iframe>"""


def route(req):
    name = req.request.url.split("?")[0].removeprefix("https://ha.invalid/")
    if name == "host":
        req.fulfill(
            content_type="text/html", body=HOST.replace("SCHEMAS", json.dumps(SCHEMAS))
        )
    elif name in {
        "index.html",
        "detail.html",
        "battery.css",
        "battery.mjs",
        "session.mjs",
    }:
        req.fulfill(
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
    page.route("**/*", route)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("https://ha.invalid/host")
    f = page.frame_locator("iframe")
    f.get_by_text("Track bike").wait_for()
    cards = f.locator("article")
    assert cards.count() == 2 and "13.26" in cards.first.inner_text()
    assert "22 °C" in cards.first.inner_text()
    assert "13.26" not in cards.last.inner_text()
    assert not page.evaluate("calls.length")
    if len(sys.argv) > 1:
        page.screenshot(path=sys.argv[1])
    cards.first.get_by_text("Tracker details", exact=False).click()
    f.get_by_text("Battery history", exact=False).first.wait_for()
    assert not page.evaluate("calls.length")
    assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")

    def click(label):
        f.get_by_role("button", name=label, exact=True).click()

    def expand(index):
        f.locator("summary").nth(index).click()

    if len(sys.argv) > 1:
        page.screenshot(
            path=str(Path(sys.argv[1]).with_name("detail.png")), full_page=True
        )
    expand(0)
    click("Show day")
    f.get_by_text("12.6 – 12.6 V").wait_for()
    expand(1)
    click("Show events")
    f.get_by_text("11.6 V").wait_for()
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
    click("Request from tracker")
    click("Cancel")
    assert page.evaluate("calls.length") == n
    click("Request from tracker")
    click("Confirm")
    expand(4)
    click("Check schedule")
    assert page.evaluate("calls.at(-1).service") == "pending_history"
    click("Start schedule")
    click("Confirm")
    expand(5)
    f.get_by_label("Encrypted final").fill("0" * 32)
    f.get_by_label("Original receipt").fill("2025-01-01T08:30:00Z")
    click("Import local result")
    click("Confirm")
    calls = page.evaluate("calls")
    assert {c["service"] for c in calls} == set(SCHEMAS)
    assert all(c["service_data"]["entry_id"] == "A" for c in calls)
    assert [
        c["service_data"]["action"] for c in calls if c["service"] == "review_history"
    ] == ["preview", "preview", "import"]
    page.evaluate("schemas.pending_history.response.optional=true")
    click("Review inbox")
    assert page.evaluate("calls.length") == len(calls)
    page.set_viewport_size({"width": 980, "height": 800})
    page.evaluate("hass.themes={darkMode:true}")
    f.get_by_text("All trackers", exact=False).click()
    cards.last.get_by_text("Road bike").wait_for()
    assert cards.count() == 2
    assert f.locator("body").evaluate("e=>e.scrollWidth<=innerWidth")
    cards.last.get_by_text("Tracker details", exact=False).click()
    f.get_by_text("Battery history", exact=False).first.wait_for()
    assert "13.26" not in cards.first.inner_text()
    expand(0)
    click("Show day")
    assert page.evaluate("calls.at(-1).service_data.entry_id") == "B"
    page.evaluate("hass.user.is_admin=false")
    click("Refresh")
    assert not cards.count()
    assert not errors, errors
    browser.close()
    print("TG2 overview, detail and all seven simulated HA actions passed")
