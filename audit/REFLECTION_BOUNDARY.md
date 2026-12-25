# P9-REFLECT · Android build 29

The 249 reflection sites outside the linked method set in [Phase 4](PHASE_4.md)
were joined by DEX, code item and instruction offset. 35 invoke constructors.
They cannot themselves be interface method calls. Constructor side effects
remain a separate question. The other 214 invoke Method.invoke in 139
methods. Only those already identified methods enter the control flow check.

Run `python -B audit/reflect_boundary_probe.py "$SOURCE" --pending` with
Androguard 4.1.3. Both DEX hashes must match. For each method the probe
follows branches, switches and protected regions. It keeps register facts
that agree on incoming edges and discards facts on unsupported instructions.
All protected instruction inputs are considered at a handler. No runtime
code executes. Counts describe the first applicable check at each call.

| Sites | Evidence and limit |
|---:|---|
| 96 | Class lookup has a literal member name different from all 37 ApiStores names. This still permits an indirect call inside the selected member. |
| 3 | Literal getVersion collides with api-13. See the SDK evidence below. |
| 17 | Null receiver. An instance operation requires a receiver. A static helper can still run. |
| 16 | View argument preserved through the call. 1dbd18 applies custom attributes, 23ef60 matches keys or uses a cached callback on the view. These sites cannot directly use the Retrofit dynamic proxy as receiver. |
| 1 | D2 1766d0:8 requires Object as declaring class. The service branch at 25–29 is separate. |
| 62 | Method operand from 49 distinct fields. 29907c:18–1c casts an Object field to Method before checking its return type. The remaining fields are typed Method. Trace writes before interpreting names. |
| 19 | Other sources. Context checks below reduce the next search. |

## api-13 · What the matching version calls do

At 5d1618:228 v7 holds getVersion. The three linked lookups use v1 for the
class and v12 for the parameter array. Returned values are cast to String.
Nonempty results populate SDK version fields in UMUtils.

| Class lookup input | getDeclaredMethod | invoke | Destination |
|---|---|---|---|
| 222 UMSMS | 231 | 237 | 243 VALUE_SMS_VERSION |
| 29d MobclickLink | 2aa | 2b0 | 2bc VALUE_LINK_VERSION |
| 2d8 UMRemoteConfig | 2e0 | 2eb | 2f7 VALUE_ABTEST_VERSION |

The missing path would select ApiStores method 25139 with a tracker serial
and consume the VersionNet response and errors. Preserve local firmware
evidence independently. No HA SDK reporting is justified. These three
matches do not imply that every dynamic lookup was resolved.

## Other sources

* 3d72b8 and 3efc4c fetch the statusbar service, look up a supplied
  method on StatusBarManager and invoke it at 15.
* 1a4ddc, 1a4d74, 1a4f5c and 1a5408 request text direction, horizontal
  scrolling, layout alignment and layout invalidation through 1a51e8.
  A cache miss selects a declared TextView method. 2ba05c, 2b8854 and
  2ba858 perform view lookup with a primitive float argument.
* 1a55d0 searches the context chain for a handler taking View.
  299238 looks up setExclusiveCheckable and 29c54c removeItemAt.
  453544 builds a getter from a field name on the response instance.
  1e117c builds a getMap-prefixed lookup. These are local call contexts,
  not proof of all possible downstream handlers.
* Five general forwarding sites remain at 3f3154:b,13 (return type
  selects wrapping), 4b0568:1, 58757c:11 and 5ad114:4. No matching
  owner and method call was found in the 6,376 linked records. Nonlinked
  callers and argument construction still require evidence.

Next check field writers by owner and helper inputs. Prioritize the
two BusInfo invocations and forwarding helpers. Avoid repeating the 214
site search. This probe checks direct operation selection only. It does
not exclude any library, establish dead code or demonstrate device behavior.

## P9-FIELDS · BusInfo and forwarding methods

The separate BusUtils registry is distinct from the event subscriber
dispatch in D2 7d2a0. The constructor creates the tag map at 3d7fc4:3–8
and calls 3d81d8 at 1f. That initializer is a single return. Registration
is possible through 3d88c8:d and 3d887c:11–19. At 3d8494:2–8 the tag
selects the list. An absent list returns by 2f. No concrete application
event tag for this route was recovered.

3d8208:0–d resolves missing BusInfo.method by class and member name with
zero or one declared parameter (3d7f0c:d–2c), stops if resolution fails
and caches a successful lookup. 3d82f0:51–75 supports inline, UI and pool
dispatch. 3d865c collects registered target instances by subclass name
or adds the supplied instance. 3d823c:2–30 iterates these receivers and
invokes the cached member with no arguments or one posted value. The two
exception arms at 31 and 36 print and exit. The inspected path does not
consume a subscription result. Keep the missing runtime registration and
target identity open. No HA event bridge follows.

At all five forwarding sites the Method, receiver and arguments come from
input registers. 3f30e4:0–20 resolves by argument types and exact or similar
method, passing the stored object to 3f3154. Its b arm wraps the receiver
for void and 13 wraps the return value. 4b0568:7 examines a thrown cause,
58757c:4–16 adjusts accessibility and prints failures, and 5ad114:0–4
guards the supplied method and receiver. The [probe](event_dispatch_probe.py)
checks the linked calls for these four owner/member pairs and BusUtils.
No match binds a vendor operation. Exact argument sources outside that
join remain open. Avoid another search of the same linked caller file.

## P9-FIELD-WRITERS

[Offline replay](field_writer_probe.py) joins the 62 field-fed invocations to
49 distinct DEX/owner/member keys. BusInfo was checked previously. Each of
the 48 remaining keys now has at least one observed store. This measures
writer discovery only. It does not prove exhaustive assignment or runtime
dispatch. Offsets below are DEX code items in hex.

* 2592e8 accepts three Methods. 1b16a0:7e feeds module, descriptor and name
  lookups used for stack metadata. SearchView 2d705c independently fills
  the same slots for before/after text changes and IME visibility. Do not
  propagate either set of targets across instances.
* 2a8f5c, 2a92dc and 2a98ec with 2a9864 construct font-family operations
  for adding, freezing and aborting. 245228, 25701c, 1fe4dc, 222278,
  1fcb64, 2b6d9c and 2c2c38 look up popup, selector, menu key, inset
  and scroll operations. PlayerView 3ad0d4:23e stores setImageOutput.
* 45b054 caches work accounting operations. 233200:23 caches getOAID.
  5a174c, 5adc00 and 5b7450 look up crash identity, internal initialization
  and SDK identity/version operations. 26d63c handles suppressed exceptions.
  DEX 2 152aac/1528bc and 1544f0 supply trust lookup and TLS socket methods.
* Gson 541598/541548, 541c80/541b58 and 548c78 handle access, allocation
  and record reflection. 54570c:8a selects a field-dependent accessor
  captured at 544dcc:4. No concrete endpoint follows from that selection.
* 1d64a8:64–be enumerates declared methods and inspects annotations before
  creating observer wrappers. 1d634c invokes by arity. 299238:58–5e
  resolves and registers a menu click method on the owner. Those two
  runtime inputs still need a concrete binding to establish app behavior.

No new HA dependency or API disposition follows from these stores.
