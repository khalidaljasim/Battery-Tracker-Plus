# Phase 4 · Accounting and unresolved edges

This checkpoint closes the index reconciliation for Android 1.4.4 build 29.
It does not establish semantic coverage for every candidate. The counts below come from targeted queries against the existing
private files directory. The combined check passed with `python -B audit/phase4_accounting.py "$SOURCE"`. No extraction, scanning, networking or native execution.
Offsets are hexadecimal code items and instruction PCs in classes.dex unless marked D2.

## Action paths

[Event pages](EVENT_PAGES.md) separates opening an old record from acquiring
one. The upload identity trace follows the positive result through
replacement, retry and callback. An app result can persist locally. Display
does not demonstrate that the tracker still has a copy. Android acknowledgement
changes the phone database. Neither destructive download nor indefinite
retention is established. Preserve EVENT-04 and test each tracker separately.
The 20 partial [vendor contracts](PHASE_3.md) remain partial. No new binding
from the dynamic edges below to a particular contract was established.

## P4-INDEX · Reproducible partitions

Join full_dex_index.classes by DEX and descriptor with methods.tsv, including
classes with no methods. Join executable methods to method_evidence by DEX
and method ID and compare owner, name, code offset and scope. The 12,468
classes comprise 163 named, 251 obfuscated linked, 64 other linked, 2,731
obfuscated unattributed and 9,259 other unattributed before expansion.
Of 478 initial candidates 12 lack executable bodies. The two saved reference
passes add 11 and 13 classes, giving 490 with evidence.

* 72,835 definitions include 4,233 without code. Named classes have 40
  without bodies including 37 interface operations and BaseActivity.j and
  MvpActivity.p/q. Declarations remain contracts, never executed bodies.
* Of 68,602 executable methods, 6,376 linked records comprise 1,394 named,
  1,904 obfuscated, 2,978 other namespace and 100 additional references.
  The other 62,226 remain unattributed. The UI exceptions below demonstrate
  why this boundary cannot serve as an exclusion list.
* Both D2 named bodies belong to Glide setup. 96b50 initializes Object.
  96b68 installs h71, sets 30-second connection/write/read timeouts
  (45–52) and wires the adapter (59–5c). D2 8b168 forwards the request,
  copies headers and wraps a present response body (00–47). First DEX
  27ac98 registers the stream loader and clears cache. Do not use these
  image transport timeouts as a BLE recovery specification.

## P4-DYNAMIC · Linked indirect calls

Join platform_call_sites by DEX, item, owner and method. Of 2,048 sites,
279 invoke methods or construct objects reflectively, excluding array allocation.
30 linked sites were checked against the instructions. The other 249 remain
addressable by the same anti-join. Runtime receiver identity remains open.

| Item and PC | Observed operation and boundary |
|---|---|
| 410c0c:34, 18e5fc:424, 18c34c:518/524 | Window translucency and orientation, activity recreation and stop. The recreation selector differs from upload replay in the same dispatcher. |
| 1b37e0:7c/9b, 39eb24:11, 3b4bfc:33c | Inner/static holder, fragment and layout manager construction |
| 220d48:4d/77/e4/137/14d/164, 267d64:f0, 2b0ba8:1e9 | Apply view properties, read float property, animate values |
| 2ac318:f1, 21b75c:210, 2c86a0:239, 5da0b8:31, 39f1bc:3e | Window fitting, resource package, theme rebase, display size, permission rationale |
| 1a0acc:97, 21af14:2b, 1ed1d8:22, 227590:e | Backend factory, sk0 dependency creation, handler and main looper |
| 3eea20:2a, 57f080:1e, 57f0e0:20, 222f6c:9 | Mobile data enabled query, two custom logging calls and Glide module construction/type check |
| D2 7d2a0:a | i40 dispatches the subscriber method held via ln1.b and hn1.a with subscriber and event |

The MsgEvent signature join extends [recovery](RECOVERY_PATHS.md) beyond
15 onMsgEvent bodies to seven onMsgEvents bodies, o4.onMessageEvent
(193840:5 checks 38 and :d refreshes adapter) and e4 construction
(192444 stores fields). This does not establish a new event 13 consumer.
Keep dispatch predicates separate from registration and successful delivery.

## P4-UI · Resources and splits

Join resource_inventory to ui_disposition by ID, type and name. Of 6,093 IDs,
201 layouts and 537 strings enter the UI table. 425 workflow entries include
283 with direct sites and 142 without. 258 platform/SDK labels and 55 generic
labels are provisional. The other 5,355 IDs span 17 types including 13 arrays,
seven XML and two raw resources. Indirection through XML, styles and computed
IDs remains possible. Nine package inventories cover base, ARM64 and seven
density splits with two DEX, six libraries and nine assets including region
data, font, baseline files, barcode models, suffix data and settings.

The direct-site anti-join yields 151 sites in 80 methods, including 131
platform-labelled, 13 generic and seven workflow references. Retain the
source site tuples for follow-up. A generic example is 234a94:279–280
setting text. The workflow paths are:

* 287650:221–242 reports missing input or opens the Alarm dialog, wiring
  qg1 and FindCarSetClock. 195ec4:b disallows cancellation. 195d4c:8–c
  inflates search_alarm_alarm, installs d5/f5 pages and adapter, disables
  swipe and sets confirmation. 195808 supplies presets and 195a5c duration
  wheels. 195c28:44–52 passes hours × 3600 + minutes × 60 to 2865c4.
  See U05 in [configuration](CONFIGURATION_REFERENCE.md). This duration
  does not define an SOC alarm threshold.
* 3ce8b0:7 inflates wheel layout. 3c67b4:19, 1fb188:5, 1fa93c:aa,
  1fb204:80 and 3c5f78:10 cover image preview permission and save feedback.
  These UI effects alone do not establish event import or BLE acquisition.

## P4-NATIVE · Corrected denominator

[Binding evidence](NATIVE_BINDINGS.md) covers 37 declarations in eight
wrappers with 27 exported and ten registered mappings. The saved declaration
inventory also includes ordinal 6066, Google Tasks NativeOnCompleteListener
method 38623. 4fa56c:2–5 registers a listener with a long handle. 4fa590
obtains a successful result or checks cancellation and reads the exception
message on failure (0–1a). It passes the handle, success and cancellation
flags, result or null and optional message to nativeOnComplete at 2e.
No matching export or established registration in the six libraries.
A managed call does not prove the callback was installed at runtime.

Across nine wrappers 36 of 38 declarations have managed caller evidence.
AVIF resultToString and versionString callers remain unresolved. Keep the
three unmatched Barhopper exports, native internals, runtime registrations
and dynamically supplied code open. No tracker behavior follows from these
counts. Phase 5 should evaluate HA value per evidenced path, retaining
unattributed and ambiguous items for FINAL.

## P4-ACK · Record identity and delayed callbacks

Crank 40ca88 and charge 40c2c0 serialize at d, bind mac, test_time, blob
and isupload at 22–4c and replace at 6c. The return value is discarded.
Each table has a unique (mac,test_time) pair. Crank uses packet seconds
and charge phone seconds. A second payload at that key replaces the first.
1c3978 selectors 0/1 set the captured bean's uploaded flag (be/a3) and
write that bean at c4/a9 without comparing the current row. A late success
can therefore restore an older payload or persist a previously failed save.
18e5fc replay reads via 40c924 and 40c17c. Preserve pending ownership per
tracker. Do not translate a phone database acknowledgement into a tracker
delete instruction. HA receipt time alone cannot establish test identity.

See [upload identity](UPLOAD_IDENTITY.md) for the extended trace and synthetic SQLite replay.

## P9-UI · Remaining direct resource operands outside the linked methods

The [offline check](ui_boundary_probe.py) joins the existing UI table to
linked method offsets, then checks the constant and receiving register at
each remaining site in classes.dex. It covers 13 generic and 131 previously
platform-labelled sites across 73 methods. With the seven workflow sites in
P4-UI, 151/151 such operands have a checked use. This denominator covers only
the direct UI references outside the linked set, not all Android resources.

| Sites | Observed operation and effect |
|---:|---|
| 71 + 1 | getString or getText resolves a label, template or accessibility text. The value can still be formatted or stored. |
| 43 + 7 | Inflate a view or use a default resource in a styled lookup. The latter can be overridden at runtime. |
| 6 | Store a resource ID in a field. Includes two menu layouts in 2cd000, preview layout in 233b8c/235528, navigation fallback 2a02f0 and badge description 1ae2f4. |
| 5 | Return a resource ID. Two navigation item layouts and three end-icon descriptions. |
| 5 + 1 | Set widget text directly or configure the spinner dropdown layout. |
| 3 | 505ee0 passes labels to 504cb4, which looks up matching accessibility actions by label and can add an action. |
| 2 | Pass menu item layouts to 254178. Field f supplies the inflater in 254064:5–7. |

Examples with an additional downstream check:

* The preview layout field reaches 3c62b8:5–e for view inflation and
  installation. Its indicator uses the current index plus one and list
  size, formatted at 1f8 and set at 1fc. 233f98:4d–74 updates the same
  indicator. 3c5648:405–410 changes button text and visibility.
  These presentation operations do not prove remote image submission.
* The icon ID getters at 1d6a68, 1ff3d8 and 26be58 return their constants.
  Their base contract Lj30.c at 2031c0:95–a3 feeds a nonzero resource
  through getText and Li30.f, which compares and sets content descriptions
  at 20318c. 51cba4, 5300b4 and 1b5c38 store role descriptions in node
  extras. 53795c:3e–55 selects a counter template and sets the description.

Preserve native HA labels, accessibility and controls. No additional HA
operation follows from these uses. Keep containing methods, indirect resource
references and runtime UI behavior separately reviewable. No class or library
has been excluded by label.
