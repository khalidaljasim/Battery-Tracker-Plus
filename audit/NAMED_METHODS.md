# P10 · Named application methods

The [queue](NAMED_METHODS.tsv) joins 1,394 saved P4 named records by DEX,
method ID and code item. Run named_methods_probe.py with the private files
root to replay. Keep this snapshot and update only the affected lines.
The 289 remaining ref entries are candidate offset citations in the pre-batch reports.
Check their context before granting semantic credit. A hex match alone can
be incidental. Of the 1,055 without such citations, 588 exact instruction
patterns and 70 targeted bodies were reviewed. 397 still need inspection.
50 former citations now have direct body review as well.
[Client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) adds the two startup bodies 407024 and 406f7c.
[Identity initialization](ACTION_PATHS.md#identity-evidence-for-the-connected-check) adds 4071b0. The 40a1b8 and 40a360 offsets now point to their existing VENDOR_WORKFLOWS.md citations. Both remain citation-only.
See [local event body accounting](EVENT_REVIEW.md#method-accounting-and-local-storage)
for 37 additions and [service and version checks](EVENT_FOLLOWUP.md) for 15 more. [History display](ADDRESS_RENDER.md) adds eight.

## Event routes

[DEX checks](event_routes_probe.py) and [reconciliation](EVENT_ROUTES.md).
41b27c constructs a fresh list i after activity initialization. 41b2a4 sets
the title, appends ql1, rl1 and sl1 in order, binds the adapter, sets page
limit three, disables swiping and stores the intent mac in h. No send here.
40bf9c and 40c744 reject empty addresses, select data or databean for
the MAC ordered by descending test_time, move once and deserialize.
No fallback to the second row on a caught decode error. The cursor closes
at 0060. 40c2c0 and 40ca88 ignore null beans, serialize the full object,
include MAC, both time fields, upload flag, type and battery voltage in
ContentValues and ignore the SQLite replacement return. Exceptions in the
caught path are logged. HA should retain explicit archive outcomes.
These are method-level findings within FINAL, not additional workflow tasks.

## Direct operations

The probe checks instruction lengths, operands and returns on pinned bytes.
244 instance and 14 static reads return the field unchanged. 241 writes
store the supplied argument. 22 more also invalidate the view. Two store
zero, four return immediately and 61 only call Object's constructor.
These bodies contain no calculation or protocol decision. Assign their
effects to callers, including class initialization and inherited behavior
where applicable. No standalone HA entities follow from these operations.

## Battery list and synchronization

* 4123b8 initializes type 1, two false device flags and supplied address.
  407518 compares exact application strings 1–8 with Motorcycle, Car, Van,
  Truck, Ship, EMGLight, StoredEnergy and Others respectively. Null and
  unmatched input fall back to Others. These are application categories,
  not chemistry detection. 412570 serializes a list to socVoltages.
* 40b96c reads the first type by address with fallback 1. 40ba64 reads
  deviceName or strips colons from the supplied address when no row matches.
  40b324 checks for any row. 40b88c requests seq 1 and replaces the local
  result per row, keeping the last visited match. 40b1ac deletes by address
  and reports success for a positive affected count. These local database
  operations do not authorize remote deletion or HA entry changes.
* 1ad4b0:04–2f reads the DAO list, removes seq below 1, applies 41268c to
  retained rows then emits. 1b89fc:17c/18d and 1bacec:c9/da call replace
  before this merge. Do not assume the merge was persisted by those writes.
  41268c skips missing show, sync or real data and rejects testTime strictly
  below syncTimestamp. Equality permits replacement. Accepted data sets
  voltage, temperature, SOC from power, status, chart JSON from buPointList
  and syncTimestamp from testTime. 412068 returns null for empty chart
  text, otherwise deserializes a list. 1bca1c:65 and 1bfa24:1f read it for
  map insertion. No new GATT success or vendor selection follows.
* 411dec checks firmwareType for emptiness, defaulting to A. Otherwise
  it indexes firmwareVersion at zero, with no local empty-version guard.
  No matching linked call found. Do not copy this inconsistency into HA.

## Event identity and time

412984, 412b8c, 4133c0 and 414274 delegate address display to 2afff4.
Empty and already colon-containing input pass through. Otherwise insert
separators after pairs except at the end. This does not validate identity.
4129a4 and 412bac pass testTimestamp to 2200c0, as do 413260 and 413668
with time. This yields yyyy-MM, insufficient to identify an event.
413688 uses 2201f0 for yyyy-MM-dd. 413280 uses 22019c and 2afa70,
choosing yyyy-MM-dd for Chinese and MMM dd/yyyy otherwise. These formatting
paths cannot establish device time, receipt time or timezone provenance.

## Display behavior

* 16 layout bodies including 41a218 and 41a894 contain 147 required
  descendant lookups. 21fc78 searches each child subtree. Each null
  branch resolves the resource name and calls 263004 to throw a null
  pointer exception. Success constructs the binding. Use native HA
  components and accessible missing-state messages. No acquisition here.
* 4269bc maps 1 and 2 to b and c, otherwise a. 425c38, 425c94, 425d1c
  and 425cd8 select cursor, border, fill and text by ordinal. 426c30
  keeps the old standard label on null. 4269f8 clamps and displays
  progress immediately. The animated 426a2c path uses 4268a4 to cancel
  message 1, advance three units capped at target and post after 25 ms.
  425bdc updates and invalidates on message 1. 4263c8:151–1c2 skips
  standard range annotation for nonpositive height. Preserve verdict
  inputs separately from visual progress. No need for HA timer traffic.
* VoltCurve 427d10 sets the count. Only 25 enables interaction and builds
  labels 0 through 24. Other inputs skip reinitialization. 427e0c labels
  slots HH:mm from start plus index times 60,000 ms. 427df4 only redraws.
  In 4271c0 enabled down is consumed, move creates or clears the selection
  before checking its size. 427238 returns the first present time among
  keys 0–3 or zero if all absent in an initialized array. These are view
  conventions. Do not use their interval or zero sentinel for acquisition.
