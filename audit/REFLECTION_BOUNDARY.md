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
