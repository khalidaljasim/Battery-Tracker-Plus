"""Isolated detail-page browser tests; no HA credentials, real tracker traffic or saves."""
import json,os,threading,unittest
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
fixture=json.loads((ROOT/"detail-fixture.json").read_text())
catalog=fixture["catalog"]
prefs={"settings":{"device_name":"","distance_unit":"km","fuel_unit":"L/100KM","currency":"USD","fuel_price":None,"fuel_consumption":None,"mpg_convention":None,"chart_days":1,"chart_series":["voltage","soc","temperature"]},
 "notification_settings":{"daily_enabled":False,"daily_hours":9,"abnormal_enabled":False,"abnormal_hours":3,"scheduled_crank_enabled":False,"delivery":"ha_event_only","scheduled_crank_history_schedule_running":False},
 "soc_alarm_settings":{"enabled":False,"thresholds":[60,80]}}
extra="""
const response=m=>{
 const s=m.service,a=m.service_data;
 if(s==="experimental_app_configuration_catalog")return CATALOG;
 if(s==="experimental_app_preferences_status")return PREFS;
 if(s==="experimental_app_profile_status")return {settings:window.positive?{nominal_voltage:12,battery_type:2,profile_label:"Custom fixture",profile_id:"lithium_custom_voltage",scene:1,custom_curve_payload_branch:true,effective_curve_v:[12.9,12.8,12.7,12.6,12.5,12.4,12.3,12.2,12.1,12,11.9]}:null};
 if(s==="experimental_named_app_profile"||s==="experimental_app_preferences"||s==="experimental_edit_soc_point")return {persisted_locally:false,tracker_write_performed:false,preview:a};
 return legacyResponse(m);
};
"""
mock=fixture["mock"].replace("const response=m=>","const legacyResponse=m=>")+extra
parent=("<!doctype html><style>home-assistant{--primary-text-color:#ededed;--secondary-text-color:#aaa;--ha-card-background:#202b33;--primary-background-color:#172027}</style><home-assistant></home-assistant><script>const SERVICES="+json.dumps(fixture["services"])+";const CATALOG="+json.dumps(catalog)+";const PREFS="+json.dumps(prefs)+";"+mock+
"""if(location.search.includes("stale")){states[h].attributes.last_outcome="failed";states[h].attributes.last_success="2026-12-15T00:00:00Z";}
if(location.search.includes("ducati")){
 const ha=document.querySelector("home-assistant").hass;
 const level="sensor.bm7_38_3b_26_b3_81_a0_battery_level";
 rows.push({entity_id:level,platform:"bm7",config_entry_id:"offline-fixture-1",disabled_by:null});states[level]={state:"unavailable",attributes:{}};
 states[d].attributes.last_success="2026-12-15T12:00:00Z";states[d].attributes.last_outcome="failed";
 ha.callApi=async(method,url)=>["battery_level","voltage","temperature","condition_of_the_device"].map((k,i)=>{
   const id="sensor.bm7_38_3b_26_b3_81_a0_"+k;return [{entity_id:id,state:["93","13.31","25.0","ok"][i],last_changed:"2026-12-15T11:59:59Z"}];
 });
 for(const row of rows.filter(r=>r.config_entry_id==="offline-fixture-1"&&r.entity_id!==d))states[row.entity_id].state="unavailable";
}
</script><div><iframe style="width:100%;height:1000px;border:0" src="/bm7-console/detail.html?entity=sensor.honda_cbr600rr_poll_outcome"></iframe></div>""")
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**k):super().__init__(*a,directory=os.environ.get("BM7_WWW_ROOT","/homeassistant/www"),**k)
 def do_GET(self):
  if self.path.startswith("/mock"):
   html=parent.replace('detail.html?entity=sensor.honda_cbr600rr_poll_outcome','detail.html?entity=sensor.honda_cbr600rr_poll_outcome&verify=previews') if "verify" in self.path else parent
   if "ducati" in self.path:html=html.replace('detail.html?entity=sensor.honda_cbr600rr_poll_outcome','detail.html?entity=sensor.ducati_panigale_v4_speciale_poll_outcome')
   self.send_response(200);self.send_header("Content-Type","text/html");self.end_headers();self.wfile.write(html.encode())
  else:super().do_GET()
 def log_message(self,*a):pass
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.server=ThreadingHTTPServer(("127.0.0.1",0),Handler);threading.Thread(target=c.server.serve_forever,daemon=True).start()
  c.pw=sync_playwright().start();c.browser=c.pw.chromium.launch(headless=True,args=["--no-sandbox"])
 @classmethod
 def tearDownClass(c):c.browser.close();c.pw.stop();c.server.shutdown()
 def setUp(self):
  self.p=self.browser.new_page(viewport={"width":1040,"height":1000});self.errors=[]
  self.p.on("pageerror",lambda e:self.errors.append(str(e)));self.p.goto(f"http://127.0.0.1:{self.server.server_port}/mock")
  self.f=self.p.frame_locator("iframe");self.done()
 def tearDown(self):self.assertEqual(self.errors,[]);self.p.close()
 def done(self):self.f.locator("#message").filter(has_text="Checked").wait_for()
 def open(self,id):self.f.locator("#"+id).evaluate("e=>e.open=true")
 def calls(self):return self.p.evaluate("window.calls.filter(x=>x.type==='call_service')")
 def profile(self):
  self.open("configuration");self.f.locator("#voltage").select_option("12");self.f.locator("#profile").select_option("lifepo4");self.f.locator("#application").select_option("1")
 def test_seven_sections_and_readonly_initialization(self):
  self.assertEqual(self.f.locator("details").count(),7);self.assertEqual(len(self.calls()),9)
  self.assertTrue(all(c["return_response"] for c in self.calls()));self.assertFalse(any(c["service_data"].get("commit") for c in self.calls()))
  self.assertEqual(self.f.locator("#message.error").count(),0)
 def test_real_settings_not_assumed_defaults(self):
  self.assertIn("3 h",self.f.locator("#alert-status").text_content());self.assertIn("Not saved",self.f.locator("#configuration-status").text_content())
 def test_profile_preview_and_application_compatibility(self):
  self.profile();self.f.locator("#profile-form button[type=submit]").click();self.done()
  self.assertEqual(self.calls()[-1]["service"],"experimental_named_app_profile");self.assertFalse(self.calls()[-1]["service_data"]["commit"])
  self.f.locator("#voltage").select_option("24");self.assertEqual(self.f.locator('#application option[value="1"]').count(),0)
 def test_custom_curve_all_eleven_points_preview(self):
  self.profile();self.f.locator("#profile").select_option("lithium_custom_voltage");self.f.locator("#curve-mode").select_option("custom");self.f.locator("#curve-defaults").click()
  self.f.locator("#profile-form button[type=submit]").click();self.done();self.assertEqual(len(self.calls()[-1]["service_data"]["curve"]),11)
 def test_invalid_curve_rejected_before_service(self):
  self.profile();self.f.locator("#profile").select_option("lithium_custom_voltage");self.f.locator("#curve-mode").select_option("custom");self.f.locator("#curve-defaults").click();self.f.locator("#curve-1").fill("14")
  before=len(self.calls());self.f.locator("#profile-form button[type=submit]").click();self.f.locator("#message.error").wait_for();self.assertEqual(before,len(self.calls()))
 def test_preference_preview_retains_actual_values(self):
  self.open("configuration");self.f.locator("#device-name").fill("Draft bike");self.f.locator("#preferences-form button").click();self.done()
  a=self.calls()[-1]["service_data"];self.assertEqual(a["device_name"],"Draft bike");self.assertEqual(a["currency"],"USD");self.assertFalse(a["commit"])
 def test_gates_absent_custom_profile_and_positive_test(self):
  self.assertTrue(self.f.locator("#soc-percent").is_disabled());self.assertTrue(self.f.locator("#assessment").is_disabled());self.assertTrue(self.f.locator("#journey-id").is_disabled())
 def test_saved_custom_soc_preview_mock_only(self):
  self.p.evaluate("window.positive=true");self.f.locator("#refresh").click();self.done();self.open("configuration");self.f.locator("#soc-voltage").fill("12.95");self.f.locator("#soc-form button").click();self.done()
  self.assertEqual(self.calls()[-1]["service"],"experimental_edit_soc_point");self.assertFalse(self.calls()[-1]["service_data"]["commit"])
 def test_journey_annotations_require_existing_id(self):
  self.p.evaluate("window.journeys=true");self.f.locator("#refresh").click();self.done();self.open("journey")
  self.f.locator("#remarks").fill("Draft only");self.f.locator("#journey-form button").click();self.done()
  self.assertEqual(self.calls()[-1]["service"],"experimental_journey_metadata");self.assertFalse(self.calls()[-1]["service_data"]["commit"])
 def test_parking_preview_has_no_live_timer(self):
  self.open("parking");self.f.locator("#parking-form button").click();self.done();self.assertEqual(self.p.evaluate("window.park.state"),"idle");self.assertFalse(self.calls()[-1]["service_data"]["commit"])
 def test_export_json_csv_and_paging(self):
  self.open("parking");self.p.evaluate("window.exportPages=true");self.f.locator("#export-form button").first.click();self.done();self.f.locator("#export-next").click();self.done()
  self.assertEqual(self.calls()[-1]["service_data"]["offset"],1);self.f.locator("#export-format").select_option("csv");self.f.locator("#export-form button").first.click();self.done()
  self.assertIn("timestamp",self.f.locator("#export-output").input_value())
 def test_staleness_and_parent_theme(self):
  self.p.goto(f"http://127.0.0.1:{self.server.server_port}/mock?stale");self.done()
  self.assertIn("Stale",self.f.locator("#diagnostics-brief").text_content())
  self.assertEqual(self.f.locator("html").evaluate("e=>getComputedStyle(e).getPropertyValue('--card').trim()"),"#202b33")
  self.p.goto(f"http://127.0.0.1:{self.server.server_port}/mock?ducati")
  self.done()
  retained=self.p.evaluate("window[Symbol.for('bm7-tg2-retained-readings')]")
  self.assertEqual(retained["sensor.bm7_38_3b_26_b3_81_a0_voltage"]["value"],"13.31")
  self.assertEqual(retained["sensor.bm7_38_3b_26_b3_81_a0_voltage"]["source"],"ha_recorder")
  self.assertEqual(self.p.evaluate("document.querySelector('home-assistant').hass.states['sensor.bm7_38_3b_26_b3_81_a0_voltage'].state"),"unavailable")
 def test_mobile_no_horizontal_overflow_and_autoheight(self):
  self.p.set_viewport_size({"width":390,"height":1000});self.open("configuration")
  self.assertTrue(self.f.locator("main").evaluate("e=>e.scrollWidth<=innerWidth+1"))
  self.assertGreater(self.p.locator("iframe").evaluate("e=>parseInt(e.parentElement.style.height)"),800)
 def test_nonadmin_no_actions(self):
  self.p.goto(f"http://127.0.0.1:{self.server.server_port}/mock?nonadmin");self.f.locator("#message.error").wait_for()
  self.assertEqual(self.calls(),[]);self.assertTrue(self.f.locator("#refresh").is_disabled())
 def test_duplicate_submissions_not_repeated(self):
  before=len(self.calls());self.f.locator("#refresh").evaluate("e=>{e.click();e.click()}");self.done();self.assertEqual(len(self.calls())-before,9)
 def test_full_preview_verification_without_mutations_or_boot_errors(self):
  self.p.goto(f"http://127.0.0.1:{self.server.server_port}/mock?verify")
  self.f.locator("#verification").filter(has_text="Verified 16 live controls").wait_for()
  self.assertEqual(self.f.locator("#message.error").count(),0)
  self.assertFalse(any(c["service_data"].get("commit") for c in self.calls()))
if __name__=="__main__":
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 (ROOT/"browser-results.json").write_text(json.dumps({"tests":r.testsRun,"failures":[[str(t),tb]for t,tb in r.failures],"errors":[[str(t),tb]for t,tb in r.errors]},indent=2));raise SystemExit(not r.wasSuccessful())
