# 3.0.11b3 - Experimental direct Modbus Start

- Add an experimental, opt-in **Direct Modbus Start** option for Local Modbus TCP (#16). Enable it in the integration options. Start verifies the enrolled serial and sends one FC6 write of 10060=2, skipping the preceding 10060=1. Telemetry still confirms the outcome. The default sequence and explicit Stop are unchanged.
- Includes the preceding beta fixes for native TCP Stop confirmation after disconnect and cloud write recovery after R0305 (#41).
- Modbus hardware comparison is pending. Local tests verify command order, serial mismatch handling and no replay after a lost acknowledgement.

---

# 3.0.11b2 - TCP Stop and cloud setting recovery

- Native TCP: Preserve a confirmed Stop if the wallbox disconnects immediately after reporting idle or finished with zero power and current. If the connection drops before confirmation, the charging state remains unverified.
- Cloud (#41): After an uncertain setting write such as R0305, allow a new explicit write once 60 seconds have elapsed and a fresh configuration read returns a valid charging mode. The original command is never replayed. A missing or invalid charging mode stays unknown and is logged once per continuous occurrence.
- Validation: 564 native TCP and cloud write-guard tests passed on HP840, including both Stop disconnect scenarios over loopback. HCA G2 verification of recovery after R0305 is pending.

---

# 3.0.11b1 - Cloud setting recovery

- Recover from an uncertain cloud setting such as R0305. After 60 seconds from the end of the request, a fresh configuration read with a valid charging mode allows a new explicit write. The original command is never replayed.
- Keep the charging mode unknown when the cloud omits it and log one warning per continuous occurrence.
- HP840 validation: 1,941 tests and a Home Assistant cloud-settings smoke check passed. HCA G2 hardware confirmation is pending (#41).

---

# 3.0.10 - Cloud status timeout recovery

- Recover cloud Start and charging-mode changes when the legacy status read times out. The integration uses the validated SEMS+ observation path, with device identity and freshness checks, before sending a command.
- The legacy status route is skipped for five minutes after the timeout. Recovery only retries reads.
- GregoryDC confirmed that cloud Start and changing the charging mode work on the reported wallbox. See #36.

---

# 3.0.9 - Native TCP status frame compatibility

- Accept 239-byte and 247-byte status frames (commands 104 and 2104) while preserving serial and checksum validation.
- Confirmed by the reporter on a GW11K-HCA with Wi-Fi firmware 3.00.16 (#38).

---

# 3.0.8 — Cloud reliability and Fast power limits

## Fixes

- Validate legacy cloud Fast-mode power against the device's available power range instead of substituting 4.2 kW when a higher limit is valid. Unknown or invalid limits produce an error without sending a substitute.
- Treat a repeated `C0602` rejection after session renewal as temporarily unavailable, with a shared 30-second login cooldown, rather than immediately requesting credentials. Explicit login rejection still requests reauthentication.
- Load the optional MQTT dependency outside the Home Assistant event loop to avoid blocking imports.
- Document installation with Home Assistant Marketplace and earlier HACS versions.

## Validation and limitations

A GW22K-HCA-20 owner confirmed that selecting Fast preserved a 12.2 kW setting in the cloud; charging with a connected vehicle was not tested. The reported reauthentication issue has not yet been reproduced with sufficient logs to confirm its cause or that this release resolves every case.

---

# 3.0.8b1 — Cloud session recovery

## Cloud session recovery

- When the cloud detail endpoint rejects a newly renewed session with `C0602`, treat the session as temporarily unavailable instead of requesting credentials immediately. Clear the rejected session and share a 30-second login cooldown.
- Existing handling of explicit login rejection remains unchanged. Read recovery never replays a device command.

## Validation and limitations

Focused API, cloud observation and fallback tests passed (444 tests). This addresses a verified code path; the cause of the reported reauthentication dialog has not yet been captured and is not confirmed fixed.

Please test this prerelease. If Home Assistant requests reauthentication again, enable debug logging beforehand and share a redacted log covering the dialog and preceding minutes, along with integration diagnostics. Remove credentials, tokens and personal information before sharing.

---

# 3.0.7b2 — Cloud Stop telemetry recovery

## Fixes

- Avoid transient cloud telemetry outages after Stop when SEMS+ briefly reports
  unsupported equipment state `workStu=10` before standby (`8`), or equipment and
  session reports have not yet settled. Retry the complete observation at most
  twice, after 2 and 5 seconds, within the existing cancellation/deadline scope.
- Retry **reads only**: never replay Start, Stop or settings, invent a zero-power
  measurement, or assign an undocumented meaning to state 10. Persistent state
  errors still fail; identity, timestamp, authentication and HTTP failures do not
  enter this state-specific retry path.
- Includes the 3.0.7b1 SEMS telemetry compatibility, independent session counters,
  bounded B0001 reads and opt-in native TCP control recovery improvements.

## Validation

On our GW11 HCA and account, development Home Assistant cloud-only tests passed:
three Start/Stop cycles, a five-minute measured charging session, PV priority /
PV and battery / Fast changes, and configured 4.2 / 5 / 6 kW limits. Measured load
was approximately 4.2–4.3 / 4.3 / 5.6 kW; configured limits are ceilings, not exact
delivery targets. Automatic TCP fallback was disabled throughout these tests.

Two additional physical cycles with this fix captured `10 → 8` after both Stops.
Actual 2/5-second read backoffs recovered without unavailable coordinator samples
or integration ERROR logs. Software checks cover recovery, exhaustion, unrelated
failures, cancellation and deadlines.

## Please test

Enable beta versions in HACS, install **3.0.7b2**, then restart Home Assistant.
When safe, check cloud telemetry, Start/Stop, mode and power changes. If a failure
persists, attach integration diagnostics and a debug log covering one attempt,
with HA version, charger model/firmware and transport. Remove secrets before sharing.

These results validate our tested account/model, not every installation; issue
#30 remains open. Native Socket A TCP remains an alternative for compatible
original-HCA chargers. HCA G2 Modbus is a separate protocol with unresolved
current-setpoint/heartbeat limitations. No production installation is updated by
publishing this beta. Latest stable remains 3.0.6.

---

# 3.0.7b1 — SEMS compatibility and bounded cloud recovery

## Fixes and behavior

- Recover timestamped cloud observations when legacy v3 data no longer contains a
  device report time. Validate SEMS+ equipment identity/type, report time and
  station/session agreement; keep the existing stale/future/handover fences.
- Keep independent active-session measurements when the SEMS+ detail request fails.
  Session energy/duration use independent observations rather than configuration
  zero defaults. Missing configuration and measurements stay unknown; no old settings or HTTP
  receipt timestamps are promoted to fresh device data.
- Retry read-only detail `B0001` within the existing shared session and operation
  budget. Ordinary polling and commands with usable automatic native TCP fallback
  allow three attempts (2/5-second backoff). Commands without that recovery route
  allow four attempts (2/5/10-second backoff). Background tasks do not inherit the
  extra attempt; Stop, cancellation, client shutdown and deadlines remain effective.
- Extend opted-in native control preflight to power/mode and verified original-HCA
  minimum-power/Auto start operations. Recover configuration loss before any write;
  do not replay uncertain configuration writes after missing readback. Preserve
  the latest choice per control and prioritize Stop.
- Reconcile uncertain charging acknowledgements, including `B0001`. Verify real TCP
  state before any local Start/Stop; an already stopped charger needs no repeated
  Stop. Authentication rejection, invalid identity and invalid input cannot trigger
  transport takeover.
- Correct automatic phase-switching descriptions and EN/CS/DE/ES labels. Register
  10023 and cloud `phaseSwitch` enable automatic switching; they do not force one
  phase. Entity IDs, protocol values and device-specific ranges are preserved.

## Validation

Development checks include API retry/route composition, actual 2/5/10-second
backoff timing, interruption/deadline tests, background-task isolation and real
Home Assistant cloud/native setup, reload, unload and telemetry freshness checks.
Validation covers the complete unit suite, Ruff F checks and actual Home
Assistant smoke scenarios. Final results are recorded in the beta pull request.

On the physically tested original GW11 HCA, development HA completed three
Start/Stop cycles and repeated power increases/decreases. Stable actual load
changed approximately 4.1 ↔ 5.5 kW for requested 4.2 ↔ 6 kW. Every Stop confirmed
0 kW; no duplicate control Start or 11 kW jump occurred. Requested 5 kW repeatedly
produced about 4.1 kW, consistent with the owner's long-standing observations.
Requested ceilings are not assumed equal to measured consumption.

A full development-HA fault-injection check retained the real retry implementation
and actual device telemetry: three `B0001` responses preceded one TCP takeover and
one Start. In that run TCP became usable after about 36 seconds, and charging was
observed after about 57 seconds, including handover and EV ramp-up. These are
observations, not guaranteed latency. Successful second/third/fourth read attempts
were tested with controlled responses; live cloud control is not certified by them.

## Compatibility and known limitations

- This is a beta for testing the recent SEMS compatibility changes, especially #30.
  It does not repair the GoodWe backend or guarantee cloud Start/Stop availability.
- Native Socket A TCP on supported original-HCA models has been more reliable in
  our local tests and is recommended where compatible local control is available.
  Configure it explicitly; automatic fallback remains opt-in. Manual TCP stays
  selected across restart/reload, subject to the existing reconnect behavior.
- HCA G2 Modbus TCP is different. The #28 report describes external current-setpoint
  and heartbeat requirements; exact verified EMS registers are still missing.
  This beta does not implement that heartbeat or certify G2 Modbus/PV operation.
- Minimum HA remains 2026.9.2. Existing entity identities, custom names, normal
  polling options and saved charging preferences are preserved. No new persistent
  notifications are introduced.
- Enable beta versions in HACS, select **3.0.7b1**, update and restart HA. Check
  telemetry and, when safe with a connected car, Start/Stop and power changes.
  If the issue persists, provide model/firmware, transport, redacted debug logs
  and downloaded integration diagnostics. Remove credentials/tokens before sharing.

Thanks to the reporters in #30 and the earlier device/firmware investigations in
#28 and #21. Publishing this beta does not deploy it to an existing HA installation.

---

# 3.0.6 — Reliable cloud controls and verified TCP recovery

## Fixes

- Keep the Charging switch on during supervised native Starting while actual power and charging activity remain independently measured.
- Recover an uncertain cloud Start (`R0305`, `C0001` or an uncertain transport failure) through the configured original-HCA native TCP path when automatic fallback is enabled. Reconcile cloud telemetry first, then permit one local Start only after fresh idle, connected, fault-free telemetry with zero measured power/currents. Already observed charging prevents a second Start; newer Stop/settings, expiry, opt-out and failed verification fence recovery. A failed local Start is not retried.
- Correct the original-HCA idle connection mapping used by recovery: state `0` / connection `1`. Unknown connection codes and ended states cannot authorize Start.
- Remove automatic mode/power-setting replay after uncertain `R0305` responses. Preserve readback protection for compound edits; renew the session once only after a definite `C0602` authentication rejection.
- Allow Home Assistant to manage compatible shared `pymodbus` upgrades (`>=3.13.1`) instead of requiring an exact version.

## Validation

The beta passed all **1,788 unit tests**, Ruff F checks, Python 3.12/3.13 CI, all **17 isolated Home Assistant smoke scenarios**, HACS and hassfest validation.

A physical development-HA test on October 5 reproduced cloud Start `R0305`, recovered via native TCP and measured **4.2 kW**, then confirmed Stop at **0 kW**. Observed recovery took about 120 seconds; this is not a guaranteed latency.

On October 9, an isolated development-HA recheck successfully changed PV to Fast, started charging at **4.3 kW** and stopped it at **0 kW** using cloud commands without native fallback. An earlier Stop shortly after handover still returned `C0001`; these results do not establish that intermittent GoodWe failures are permanently resolved.

## Compatibility and known limitations

- Update through HACS and restart Home Assistant. Minimum Home Assistant remains **2026.9.2**. Existing entity identities, translations and normal polling options are unchanged; no new persistent notifications are introduced.
- Recovery requires a configured original-HCA native TCP path and automatic fallback enabled. Cloud-only and HCA G2 Modbus configurations do not gain that transport.
- HCA G2 FW6383 charging at 0 A in **all modes**, including Fast, with Modbus enabled even without HA connected remains unresolved (#28). Disabling Modbus reportedly restores charging. Original-HCA Socket A recovery is not a fix for that separate G2 behavior.
- No speculative v3/v4 command fallback or external EMS setpoint workaround is added. See [cloud command troubleshooting](https://github.com/prezervos/goodwe-wallbox-sems-home-assistant/blob/master/docs/CLOUD_COMMAND_TROUBLESHOOTING.md).
- Publishing this release does not automatically deploy it to the tested production installation.

Thanks to @jochenrudolph for the detailed G2 reports in #28 and to the existing contributors listed in the README.

---

# 3.0.6b2 — Cloud setting safety and verified TCP recovery

## Fixes

- Correct native TCP recovery after an uncertain cloud Start: original-HCA idle cable telemetry uses state `0` / connection `1`. The previous beta incorrectly required connection `2`, which could block recovery for a connected car.
- Require fresh idle state, zero measured power/currents and no fault before a recovery Start. Unknown connection codes and ended states cannot authorize it. Preserve newer Stop, bounded reconciliation and one local attempt.
- Remove automatic mode/power-setting replay after `R0305`. The old loop could send a setting four times despite an uncertain acknowledgement. Keep readback protection for compound settings; permit one session renewal only after a definite `C0602` authentication rejection.
- Strengthen recovery regressions using the actual `NativeStatus` charging/stopped predicates and additional unverified-state cases.

## Validation

All **1,788 unit tests** and Ruff F checks passed on HP840. A real development-HA test reproduced cloud Start `R0305`, then recovered through native TCP and measured **4.2 kW**. Test Stop and restored production telemetry confirmed **0 kW**. The observed end-to-end recovery took about **120 seconds**; this is not a guaranteed latency.

## Scope and known limitations

This beta includes the previous 3.0.6b1 supervised Starting display and verified recovery behavior. Recovery requires the configured original-HCA native TCP path and automatic fallback enabled; cloud-only and HCA G2 Modbus configurations do not gain that transport.

The GoodWe cloud failure itself is **not resolved**. Documented v3/v4 alternatives did not establish working Start/Stop in our tests; no speculative endpoint fallback is added. HCA G2 FW6383 PV charging stopping when Modbus is enabled, even with HA disconnected (#28), remains unresolved and needs firmware-specific GoodWe evidence. The verified original-HCA recovery must not be interpreted as a fix for that G2 behavior.

Entity identities and translations are unchanged. Install the beta through HACS and restart Home Assistant. The tested production installation has not been updated automatically by publishing this beta.

---

# 3.0.6b1 — Verified cloud Start recovery

## Fixes

- Recover an uncertain cloud Start (`R0305`, `C0001` or an explicitly uncertain transport error) when automatic native TCP fallback is enabled: reuse cloud readback for 15 seconds, then verify fresh TCP telemetry before considering a local Start.
- Never send a second Start if charging is already observed. A local Start requires confirmed idle, connected, fault-free state; unknown state or failed verification leaves the command failed.
- Preserve a newer Stop or setting choice during reconciliation and handover, the bounded request lifetime, manual TCP selection and authentication/configuration exclusions. A failed local Start is not retried.
- Keep the Charging switch on during supervised native Starting, while measured power and charging activity remain separate. Retain the existing 45-second ramp-up guard and protective Stop.

- Follow the current Home Assistant shared-dependency requirement: allow `pymodbus>=3.13.1` instead of an exact pin, avoiding conflicts with HA-managed upgrades. Validation used 3.13.1.

## Testing and scope

This beta targets combined cloud/native HCA control with automatic fallback enabled. Modbus and cloud-only configurations do not acquire a new transport. Existing entity IDs and names remain unchanged. No new persistent notifications or extra parallel cloud polling are introduced.

Regression tests cover route verification, delayed cloud confirmation, translated errors, newer Stop at each recovery stage, unknown/faulted/disconnected status, handover/read failure, expiry, unload, manual override and single local dispatch. Validation passed: 1,784 unit tests and all 17 real Home Assistant smoke scenarios using isolated simulated/loopback I/O. The changed delayed-confirmation regression was also rerun successfully. Live cloud failure cannot be deterministically reproduced; this beta needs field validation of that path.

---

# 3.0.5 — Device capabilities and clearer cloud diagnostics

## Cloud controls matched to device capabilities

- Restore the Fast charge power control for first-generation HCA wallboxes even when `Output_Power_Setting` is absent. Explicit API ranges take precedence; rated-power defaults are 1.4–7 kW for 7 kW models and 4.2–11/22 kW for 11/22 kW models.
- Apply the correct capability gates: output-power limit requires `Output_Power_Setting`, while import-current limit requires `Dynamic_Load_Control` when usable capabilities are available.
- Share capability rules between cloud-only and combined cloud/native TCP setups. First-generation mode settings no longer expose unsupported minimum/maximum session-energy targets, target SOC or completion time. Actual energy and elapsed-duration sensors remain available.
- Remove stale unsupported setting entities only when non-support is established and only within the matching config entry. Missing, empty or malformed capability lists do not trigger deletion. Primary controls and verified local TCP features remain intact.

## Clearer uncertain-command diagnostics

- Distinguish rejected cloud commands from uncertain acknowledgements such as `C0001` and `R0305` in logs and service-error fallback text. A command that may have applied is no longer described as definitively failed.
- Log the beginning and end of bounded readback for uncertain writes: requested state observed, verification expired, read failed, request superseded or verification cancelled. Observing a state does not prove which command caused it.
- Preserve translated UI messages, service-error propagation, command ordering and protection of newer Start/Stop requests. No additional polling, command replay or persistent notifications are introduced.

## Updating and compatibility

Install **3.0.5** through HACS and restart Home Assistant. Minimum Home Assistant version remains **2026.9.2**. No new configuration is required; Modbus protocol behavior and normal polling options are unchanged.

Unsupported setting entities can disappear on reload when device metadata proves they are not available. Unknown metadata alone never removes them. Retained entities keep their identities; registry tests also verify ID/custom-name restoration when a supported entity is recreated. Automation references to a removed unsupported control should be reviewed.

## Validation and limits

Regression coverage includes capability matrices across both cloud setup paths, actual Home Assistant entity registries, delayed `C0001`/`R0305` Start/Stop outcomes, readback expiry, cancellation and supersession. Release CI runs the full unit suite on Python 3.12/3.13 and 17 development-HA scenarios, plus HACS and hassfest validation.

GoodWe cloud response delays and uncertain acknowledgements can still occur. This release improves handling and diagnostics; it does not guarantee faster cloud execution or claim new physical compatibility with every model. Final automated tests use simulated device/API I/O and do not start charging or change production HA.

Thanks to @pedrodivisez for the generation-specific fixes and device validation in #25, and @GregoryDC for the logs and hardware testing in #21. See the README for the wider contributor credits.

# 3.0.4 — Reliable controls and audited state handling

This maintenance release brings the 3.0.4 beta fixes to stable and includes a complete independent audit of the integration, tests, configuration UI and translations.

## Control feedback and cloud recovery

- Read back accepted cloud and Modbus changes sooner instead of waiting for the next normal polling interval. Cloud checks use target offsets of 5/10/20/35/60 seconds; Modbus checks run every five seconds for up to one minute. Existing throttling, response latency and HA scheduling still apply. Normal polling settings are unchanged.
- Keep accepted Start/Stop intent visible while telemetry catches up, including preferred-mode restoration. An older failed Start cannot clear or replace a newer Stop.
- Treat missing acknowledgements and GoodWe C0001/R0305 control errors as uncertain outcomes. Show a translated service message and reconcile through bounded reads without replaying Start/Stop or issuing a second TCP command. This does not turn an error into a fabricated success.
- Recognize the HCA-20 vehicle connection code confirmed in issue #21. A connected vehicle or a Charging session at zero watts does not prove actual energy flow or completed charging.
- Retry an explicitly read-only cloud request once after peer-close/reset, within the shared request limits and remaining timeout. No new login or control replay is introduced.

## Audit fixes

- Prevent consecutive cloud mode, power and partial-setting writes from restoring stale companion settings. A prior compound write must be independently reported before another mode-setting edit can proceed. Definite rejection clears the guard; uncertain delivery retains it. Desired values never replace telemetry. Direct Start/Stop remain available; a Start requiring a preferred-mode write may need that confirmation first.
- Check first-generation minimum-power changes using fresh, identity-checked measured telemetry under the shared API lock. Configured power or last-session history cannot establish that charging is idle. Generation2 independent settings retain their separate behavior.
- Preserve unknown cloud modes and reject explicitly mismatched device identities. Missing mode data no longer silently selects Fast.
- Decode unavailable Modbus register values as unknown instead of large energy counters or invented status values. Preserve valid zero and legitimate counter values; correctly confirm EMS switch readback.
- Retain native endpoint ownership until its worker finishes, even through repeated cancellation, preventing overlapping endpoint restoration.
- Reject invalid, nonfinite and negative numeric observations. Unknown session states no longer fabricate zero power.

## UI and compatibility

- Clarify session-energy labels, complete German/Spanish native setup translations, and show transport-specific Modbus connection errors. English/Czech/German/Spanish translation keys and placeholders are aligned.
- Preserve entity IDs, saved preferences, custom names and normal polling options. A default session-energy name may become clearer when no custom name is set.
- Minimum Home Assistant version remains **2026.9.2**. Install through HACS and restart Home Assistant. Native TCP remains opt-in; no new setup migration is required.

## Validation and known limits

**1,716 unit tests and all 16 development-HA scenarios passed**, together with focused independent retests, Ruff F checks and whitespace checks. The independent reviewer closed all 13 audit findings and the additional edge cases discovered during repair. These final runs use simulated API/device I/O on Home Assistant 2026.9.2; they are not new physical validation of every model or firmware.

GoodWe response delays, firmware-specific Modbus charging interruptions, and cloud Auto start on the original HCA remain outside the guarantees of this release. Missing data stays unknown. The cloud compound-write guard is runtime-only: reload does not replay pending settings, and subsequent edits read configuration again. Existing corrupted historical statistics are not automatically repaired.

Thanks to @GregoryDC for detailed logs and hardware testing, and to the contributors credited in the README.

# 3.0.4b4 — Cloud connection state and recovery

## Fixed

- **Cloud vehicle connection (#21):** recognize the HCA-20 connection code observed in the reporter's logs during both active charging and zero-load suspension. Vehicle status now shows Connected instead of Unknown. Connection alone does not imply energy flow or completed charging.
- **Interrupted cloud reads:** retry a peer-closed/reset read once, only for explicitly read-only detail, session and telemetry requests, within the remaining timeout and shared rate limits. No new login or control replay is introduced.
- **Uncertain Start/Stop responses:** retain the cloud error code and show a translated message when acknowledgement is missing or GoodWe returns C0001. Bounded read-only reconciliation can subsequently confirm the reported state without resending the command or fabricating success.

Includes the control readback and switch-feedback fixes from b1–b3. Entity identities, saved preferences and normal polling settings are unchanged.

## Validation

All 1,566 unit tests and real Home Assistant audit regressions passed on HP840; lint and whitespace checks passed. These runs use simulated gateways and recorded observations. Physical HCA-20/Modbus confirmation remains with the reporter.

## Please test

Install **3.0.4b4** with prereleases enabled in HACS and restart Home Assistant (minimum **2026.9.2**).

1. In cloud mode, verify Vehicle status is Connected while the car draws power and while it remains plugged in at zero load.
2. Verify one Start and Stop when convenient. If an error appears, inspect actual state before retrying. Send the exact time, error and debug log plus integration diagnostics after approximately one minute of readback.
3. Recheck Modbus Start/Stop for regressions; this beta does not change its protocol mapping.

A Charging session at zero watts can mean the car has suspended energy intake. It is not proof of completed charging, and the beta deliberately preserves that distinction. It does not promise faster GoodWe responses or resolve every firmware-level Modbus interruption.

**3.0.3 remains the stable release** and rollback option. No production deployment accompanies this prerelease.

Thanks to @GregoryDC for the detailed logs and continued hardware testing.

# 3.0.4b3 — Consistent Start/Stop feedback

## Fixed

- **Charging switch feedback with a preferred mode:** cloud and Modbus Start/Stop now retain the accepted control intent while telemetry catches up, including when the saved charging-mode policy handles the command. That path previously bypassed the existing pending-command display and could briefly show Off after an accepted Start.
- **Latest request wins:** a delayed completion of an older policy Start cannot overwrite a newer Stop in the switch presentation.
- **Modbus cached state:** a cached pre-Start idle snapshot no longer immediately cancels newly acknowledged policy intent. Fresh terminal reports and the existing pending timeout still clear it.
- **Regression coverage:** delayed cloud sessions, Modbus handshake/terminal reports, expiry, rejected/uncertain commands and overlapping Start/Stop. Stabilize a Windows-sensitive deadline test while retaining real async cancellation.

The Charging switch represents control/session state; measured power and charging activity remain independently reported. No additional Start writes are sent and telemetry is not fabricated. Native TCP behavior, entity identities, saved preferences and normal polling settings are unchanged. Includes the readback and uncertain-setting fixes from b1/b2.

## Please test

Enable prereleases in HACS, install **3.0.4b3**, and restart Home Assistant (minimum **2026.9.2**).

1. With your usual preferred-mode settings, issue **Start once**, first using Modbus and then cloud. Check whether the Charging switch stays On through the initial handshake instead of briefly bouncing Off. Compare it with the actual power/station status; an accepted Start does not itself prove energy flow.
2. Verify **Stop**, including a short Start-to-Stop sequence when safe. A delayed Start response must not turn the switch back On after a newer Stop.
3. If Start displays an error but charging begins afterwards, capture debug logs from before the request through the next minute, with the exact error and timestamps. Check actual state before retrying; do not repeatedly click Start. Redact credentials/tokens before attaching logs.

## Known limits

This beta does **not** claim to fix GoodWe cloud response latency. The reported first cloud request took about 14 seconds for acknowledgement, and positive power first appeared about 39 seconds after the request. Logs do not establish the precise physical start time. The separate unlogged service-error-then-charging case remains unconfirmed.

Hardware confirmation is still requested, especially for Modbus. **3.0.3 remains the stable release** and rollback option. No production deployment accompanies this prerelease.

Thanks to @GregoryDC for the logs and hardware testing.

# 3.0.4b2 — Readback timing and uncertain cloud writes

This beta follows the hardware feedback for 3.0.4b1 in #21. It fixes a remaining readback delay and improves handling of contradictory cloud responses and uncertain setting writes.

## Fixed

- **Repeated readback cadence:** configure HA's shared refresh debouncer for five seconds instead of its default ten. Successive unresolved checks no longer acquire an extra ten-second delay. Network/response time still adds latency; normal configured polling intervals remain unchanged.
- **Cloud Start/Stop confirmation:** the SEMS+ coordinator uses its newly fetched charging-session status, consistent with the source used by the Charging switch. An unreliable detail response saying `available` cannot prematurely confirm Stop or prevent confirmation of an active session. Missing or ambiguous session data stays unconfirmed. Native TCP/v3 keeps its own state interpretation.
- **Uncertain cloud settings:** a setting request that times out remains a service error with a clearer translated message: the change may already have applied. Bounded read-only checks can subsequently record `confirmed_after_timeout` or `unconfirmed_after_timeout` in diagnostics. This does not resend the write, fabricate telemetry, or turn a timeout into an acknowledged success. Superseding commands, cancellation, authentication recovery and transport changes remain protected.
- **Timeout logs:** report actual elapsed set-mode response time rather than a hard-coded 90 seconds when a shorter operation budget applied.

## Validation

Regression coverage now exercises two successive unresolved checks through real HA timers/debouncing, contradictory SEMS+ detail/session reports, old in-flight reads, uncertain setting readback, cancellation and latest-command handling. A mutation check restored the old ten-second debounce and confirmed that the new second-read test detects it. No physical charging or production deployment was performed for beta2.

## Please test

Install **3.0.4b2** with prereleases enabled in HACS and restart Home Assistant. The minimum remains **2026.9.2**; entity identities, saved preferences and normal polling options are unchanged.

1. **Modbus:** issue Start once and record the delay until the Charging switch/station status reflect charging. If handshaking lasts through several checks, include the debug log so we can verify consecutive read intervals. Then verify Stop.
2. **Cloud:** verify Start and Stop again. If the detail API still says `available`, downloaded diagnostics should nevertheless show correct confirmation based on the current session report.
3. **Cloud power limit:** during a suitable session, change the limit once. If the cloud times out, check the reported limit before retrying. Send the timestamp, requested/reported limit, service message and diagnostics after readback completes (up to one minute after the request finishes). A timeout may still occur; this beta improves reconciliation and explains the uncertainty rather than promising faster GoodWe processing.

Please review attachments for private information before posting. Stable **3.0.3** remains available for rollback. This update does not claim to restore SEMS connectivity while Modbus owns the charger or resolve every firmware-level interruption.

Thanks to @GregoryDC for the logs and continued hardware testing.

# 3.0.4b1 — Faster control feedback (prerelease)

This prerelease shortens the delay before controls reflect independently reported wallbox state. It targets the delayed Modbus Start feedback reported in #21; hardware confirmation is still requested.

## Changes

- After an accepted Modbus control, read back every five seconds for up to one minute, stopping earlier when the requested state is confirmed or the device reports rejection.
- After an accepted cloud control, use progressively spaced readback at target offsets of 5, 10, 20, 35 and 60 seconds. Existing reads and in-flight requests are reused; response latency, request throttling and HA scheduling can delay these targets.
- Track only the latest request per setting. Start and Stop supersede each other. No control writes are replayed by this readback mechanism.
- Confirm configuration against the appropriate settings source, not measured charging watts or an optimistic UI state. Preserve unknown values when data is missing.
- Stop accelerated reads on read failure, transport change or unload. Normal polling and existing recovery remain in charge. Expiry creates no persistent notification and does not stop charging.
- Add credential-free confirmation outcomes to downloaded diagnostics. Native Socket A TCP retains its existing immediate reporting and short polling cadence.
- Audit and consolidate regression tests, strengthen stale-read and lifecycle coverage, and add real-HA timer/service checks.

## Validation

The full offline suite passed 1,510 tests. Final refinements passed 459 focused tests, including 30 confirmation cases. Six affected real-HA smoke runs passed in Home Assistant 2026.9.2, covering cloud/Modbus timers, latest-command handling, cloud and native controls, settings, handover and lifecycle. Hardware/API responses in these runs are simulated; no physical charging was performed for this change.

## Please test (#21)

1. Install **3.0.4b1** through HACS with prereleases enabled, then restart Home Assistant. Minimum HA version remains **2026.9.2**; existing entity IDs, preferences and normal polling settings are preserved.
2. In Modbus mode, keep your usual idle polling interval and issue Start once. Record when the switch and station status leave Handshaking and report charging. Do not repeatedly press Start; observe actual charging independently.
3. Check an explicit power-limit or charge-mode change and one Stop when appropriate. Compare the reported configuration with the requested setting; actual consumption need not equal the power limit. Do not change installation/current-protection settings for this test.
4. If possible, repeat through cloud. Report the transport, timing, requested/reported values and any charging interruption. Cloud latency may still exceed five seconds.
5. If feedback is still delayed or a change remains unconfirmed, download the integration diagnostics after the event and provide its timestamp and the relevant log excerpt. The new `write_confirmation` section records the outcome. Review diagnostic/log attachments for private information before posting.

This prerelease does not claim a general fix for firmware-level Modbus charging interruptions, restore SEMS cloud visibility while Modbus owns the charger, or prove every model's timing. You can return to stable **3.0.3** if needed.

Thanks to @GregoryDC for the detailed report and continued hardware testing.

# 3.0.3 — Cloud state, power controls and TCP reliability

This maintenance release fixes cloud status and authentication inconsistencies, restores Fast-mode selection from PV modes, and improves native TCP Stop verification. It includes the fixes previously tested in 3.0.3b1–b3.

## Fixed

- **Cloud authentication (#21):** timestamped telemetry now shares the existing SEMS+ web session instead of performing a separate Android login. Session renewal is bounded and a telemetry-only rejection does not repeatedly invalidate working controls.
- **Vehicle connection state (#21):** prefer the verified SEMS+ connection flag over contradictory “not plugged in” text. Preserve explicit completion reports; suspended sessions and zero power alone do not imply completion.
- **Fast mode from PV modes (#21):** cloud-only and Modbus users can save a valid power preference while in PV mode without sending a device write. Selecting Fast applies and verifies the saved limit. Invalid initial zero-limit reports no longer prevent setup.
- **Household import-current limits (#21):** use device-provided cloud ranges and the documented Modbus range instead of an assumed 32 A maximum. Preserve reported values such as 63 A without clamping or changing the installation setting on load.
- **Cloud reported power limit:** native-capable entries read the diagnostic limit from verified SEMS+ configuration rather than the V3 field that could retain an older value. Related attributes use the same source; missing or invalid readback stays unknown. TCP readback is unchanged.
- **Native TCP Stop:** actively verify stopped telemetry and handle a queued status-query timeout only when a newer valid report arrives on the same live connection. Closed or stale sessions cannot falsely confirm success.
- **Charging activity:** the optional cloud/native activity sensor reflects valid measured energy flow. Zero load is Off; missing, stale or contradictory data is unknown. Charging-session controls retain their separate safety checks.

## Diagnostics and documentation

- Add bounded Modbus connection/read/write tracing to downloaded diagnostics without extra polling or credentials.
- Add passive native fault-detail diagnostics with session isolation, unknown-bit reporting and explicit limits on firmware-label coverage.
- Expand regression coverage, physical validation notes and matching English, Czech, German and Spanish error translations.

## Upgrade

Requires **Home Assistant 2026.9.2 or newer**, unchanged from 3.0.2. Restart Home Assistant after updating. Existing entity identities, units and saved preferences are preserved. Native TCP and automatic fallback remain opt-in.

## Validation and known limits

Physical original-GW11K-HCA validation covered cable connection changes, cloud/native short charging sessions, live power increases/reductions and verified Stops. Cloud diagnostic limit readback was also checked without charging. Requested power is a ceiling, not an exact consumption target.

**The separately reported Modbus charging interruption is not claimed fixed.** The reporter's model/firmware and Australian cloud account still require confirmation. This update does not add speculative EMS takeover writes or automatic charging retries. Other-model native fault mappings, natural token expiry and continuous MQTT telemetry remain outside the verified scope.

Thanks to @GregoryDC for the detailed reports and beta validation in #21, and to all previous contributors.

# 3.0.2 — Login compatibility, Modbus fixes and TCP Auto start

This update fixes cloud login compatibility and Modbus setup, removes an unsolicited Modbus Stop, and completes verified Auto start control over native TCP for original HCA wallboxes. Existing entity identities, units and saved settings are preserved.

## Fixed

- **Cloud authentication (#21):** prefer the original SEMS+ web login, with one Common/CrossLogin alternate attempt for eligible endpoint/protocol failures, including an explicit success response without a usable token. Keep endpoint-specific request signatures and regional routing. Explicit credential rejection and throttling do not trigger repeated alternate logins; shared session, deadline and cooldown protections remain in place.
- **Modbus setup and reconfiguration (#21):** fix Home Assistant form serialization, normalize host input in the flow handler, and reject blank hosts before attempting a connection.
- **Unsolicited Modbus Stop (#16):** remove the timer that could send Stop after contradictory charging/vehicle-connection reports. Polling is read-only; explicit Start/Stop controls remain available. This does not claim to resolve every firmware-related interruption when a Modbus client connects.

## Completed: native TCP Auto start

- Read and change Auto start on verified original HCA hardware, including while charging. Preserve the existing Plug & Charge entity identity.
- Confirm changes by reading configuration back from the wallbox. Failed or uncertain writes never become a falsely confirmed On/Off state and are not blindly replayed.
- Reject enabling Auto start when a charging schedule is active; disabling and already-satisfied requests remain possible. Detect unexpected schedule changes during confirmation.
- Serialize configuration and cumulative-energy reads, reject stale/late responses, and respect superseding Stop requests before an Auto start write is sent. Cumulative-energy reads retain their idle-only restriction.
- Keep capability-based cloud support for other models. On the tested original HCA, Auto start is usable over native TCP and unavailable in cloud mode; accepted cloud API writes did not establish physical support.

## Diagnostics and translations

- Add credential-free login failure metadata (endpoint, response shape, HTTP/business result and token presence) without logging token values or credentials through these diagnostics.
- Include matching English, Czech, German and Spanish errors for Auto start verification and schedule conflicts.
- Document native TCP limitations, observed behavior and regression coverage.

## Upgrade and validation

Home Assistant **2026.9.2 or newer** is required, unchanged from 3.0.1. Restart Home Assistant after updating. Native TCP remains opt-in; no transport or Auto start setting is enabled automatically by this update.

Independent Astra review found no unresolved runtime blocker. Offline regression and real-HA validation results are recorded in [VALIDATION.md](https://github.com/prezervos/goodwe-wallbox-sems-home-assistant/blob/master/docs/VALIDATION.md). Physical Auto start validation covers the original GW11 HCA; other models/firmware are not implied. Authentication and regional reads were confirmed with the issue #21 reporter's Australian account; MQTT connection alone does not establish full telemetry coverage.

Thanks to [@GregoryDC](https://github.com/GregoryDC) for the diagnostic logs and Australian-account verification, and to all previous integration contributors.

# 3.0.1 — Cloud compatibility and reliable controls

Maintenance update to 3.0.0. Existing entity IDs, saved settings, units and native
TCP/cloud selection are preserved. No production deployment is implied by these
release-preparation files.

## Upgrade requirement

**Home Assistant 2026.9.2 or newer is required.** HACS now enforces the tested
minimum. Upgrade Home Assistant first if needed. The Modbus dependency is pinned
to `pymodbus==3.13.1`, matching the checked HA 2026.9.x constraints; MQTT remains
on `aiomqtt==2.5.1`. Earlier HA/dependency combinations are not supported by this
update. Restart Home Assistant after updating the integration.

## Fixed

- Use one Mozilla-format User-Agent for all GoodWe HTTP login, telemetry, control
  and MQTT configuration discovery requests ([#19](https://github.com/prezervos/goodwe-wallbox-sems-home-assistant/issues/19)).
  Version 3.0.0 already fixed the original SEMS+ fallback login; this update makes
  the header consistent on the other HTTP paths. It does not establish a fix for
  every intermittent disconnect or timeout. Token client identities are unchanged.
- Respect shared HTTP 429 cooldowns and HTTP 503 responses with Retry-After across
  cloud operations. Surface a translated retry-later error instead of hammering
  the service or replaying uncertain controls.
- Coalesce repeated Start requests without losing a new Start after Stop. Treat
  freshly confirmed charging in the requested mode/power as already fulfilled.
  Uncertain or mismatched charging reports retain their existing safeguards.
- Preserve the latest mode/power choice when an older Start preparation is
  superseded before delivery. Keep a newer explicit Stop after an earlier command
  fails, without replaying the failed command or another uncertain Start.
- Recheck brief contradictory native idle reports with bounded status reads.
  Only reads repeat; a persistent contradiction still refuses Start.
- Require independent CP and measured-power evidence before treating a Modbus
  wallbox as already charging; a stale charging status alone is insufficient.
- Restore the displayed setting after failed/cancelled writes without overwriting
  newer user choices or fresh reports. Pending mode selections no longer replace
  reported coordinator data. Overlapping mode/power writes are covered.
- Remove persistent notifications for routine deferred-control failures and
  fallback progress. Diagnostics/logs retain failure details. Protective alerts
  for failed safety stops remain enabled.
- Clarify refused-Start and rate-limit messages, with matching English, Czech,
  German and Spanish translations.

## Diagnostics and documentation

- Add credential-free login, session-recovery and MQTT subscription counters.
  These counters make no extra cloud requests and are not proof of event delivery.
- Explain how scheduled polling, MQTT hints, user commands and configuration
  refreshes affect HTTP traffic. HTTP polling remains necessary on hardware where
  only charging-event hints have been observed.
- Expand regression coverage for control ordering, rollback, request cooldowns,
  native idle reconciliation and MQTT/HTTP lifecycle races.

## Validation and limits

Validation passed on Home Assistant 2026.9.2 / Python 3.14.5 with pymodbus 3.13.1:
**1,079 unit/regression tests and 14 isolated real-HA smoke invocations**. Independent
Astra review found one additional cooldown-message gap, which was fixed and
rechecked with regression tests. No unresolved blocker remained in the reviewed
scope. See `docs/VALIDATION.md` for limits; these checks do not establish physical
behavior on every model or firmware. GitHub CI/HACS/hassfest for the proposed
release commit still need to run before publication.

This update adds no new native TCP mappings for extended settings and no portable
cloud/native Auto start implementation. Natural token expiry and continuous MQTT
telemetry coverage remain unverified. Existing hardware limitations still apply.

## Thanks

Thanks to [@pedrodivisez](https://github.com/pedrodivisez) for the independent
User-Agent reproduction and earlier wallbox work, and to all previous integration
contributors. The full historical credits remain in the README and 3.0.0 notes.

# 3.0.0 — Native TCP control and cloud reliability

## Features and behavior

- Optional native Socket A TCP control alongside cloud and the existing Modbus
  connection path. Native TCP and Modbus are different protocols and modes.
- Opt-in automatic cloud-outage fallback: three failed observations and at least
  90 seconds of failure before TCP takeover. Probe cloud reachability before a
  return trial; verify fresh device data within 60 seconds. Initial return attempt
  follows 30 minutes on fallback TCP, with bounded retry/backoff on failed trials.
  Frozen successful cloud reports have a separate freshness timeout; the 90-second
  debounce alone is not a guarantee of takeover within 90 seconds of every fault.
- Explicit TCP selection persists across reload/restart. Automatic fallback does
  not become a permanent manual TCP preference. Authentication failures request
  reauthentication instead of being treated as permission to switch transports.
- Visible transition states and latest-intent handling for core controls during
  handovers. Superseded undelivered Start requests are cancelled; already submitted
  device operations are drained and reconciled without blind replay.
- Durable requested charging power in native-enabled entries, independently of
  mode restoration. Legacy cloud-only/Modbus entries enable the shared saved
  mode/power policy through the restoration option. Enabling mode
  restoration captures the current reported mode on final configuration save.
  A new HA mode selection updates saved intent; external device reports do not
  overwrite it. The stored mode is enforced before HA Start, not immediately at
  boot. Reload and restart preserve saved intent.
- MQTT event hints share authentication/session handling. HTTP polling remains
  the source of verified observations unless a fresh telemetry stream qualifies
  a temporary extended polling interval. MQTT connection alone never qualifies.
- Clearer configuration navigation, translated errors/states and entity labels.
  Charging mode is a primary control. Requested, reported and measured power have
  distinct meanings; the reported limit is diagnostic.

## Correctness fixes

- Cancel cloud Start while it is waiting for the executor/shared HTTP lock when
  Stop, shutdown or newer mode intent supersedes it.
- Clean up unpublished native setup resources even if endpoint restoration fails
  or cleanup is repeatedly cancelled; retain the recovery journal.
- Reject stale TCP observations across transport handovers before HA publication.
- Release supervision after verified Fast completion; retain protection during
  EV/PV pauses and adopted cloud-originated PV sessions, including external PV reports.
- Disable automatic pymodbus write replay after lost acknowledgements. Verify the
  enrolled serial on the same connection before writing; reject missing or wrong
  device identity on observations and reject use of a closed client.
- Report rejected cloud/Modbus settings as translated HA service errors; clear
  optimistic values and reconcile state instead of returning false success.
- Preserve absent/invalid optional settings as unknown; do not invent Off or zero.
- Prefer current vehicle observations over stale last-session completion records.
  Preserve known model/firmware metadata and the cloud session-energy entity.
- Correct the native HA category contract test; expand real-HA/loopback regression
  coverage and complete English/Czech/German/Spanish translation-key coverage.

## Upgrade and compatibility notes

- Back up HA before upgrading. Current upstream baseline and this package both
  use sems_wallbox. Historical sems-wallbox installations are a separate migration;
  automatic migration from that historical domain is not claimed.
- Existing unique IDs were preserved for the reviewed baseline. The production
  migration verified 28 registry identities. Other registries, custom dashboards
  and consumers still need their own upgrade check.
- User-assigned entity names are not rewritten. Default translated labels,
  icons and categories can change; category changes can affect auto-generated
  dashboards and device/area service targeting.
- Power values use kW; energy uses kWh. Do not interpret unavailable/unknown as zero.
  Requested power is saved HA intent, not a live measurement or proof of device
  enforcement. Cloud power writes select Fast as upstream did; native writes
  preserve mode. Cloud/native requested-power controls use a box instead of a slider; the Modbus
  control remains a slider.
- Suspended EV/EVSE states do not imply charging completion. No universal
  charged-to-finished_charging alias is introduced. Audit state/attribute-based
  templates: combined telemetry only exposes attributes that were actually reported.
- Session energy uses the same entity identity and kWh unit through cloud and
  verified HCA native TCP. The device resets the native session counter after
  Stop. Physical handover and Recorder checks found no double counting in the
  tested session. Native cumulative energy remains separate and opt-in; neither
  lifetime energy nor an HA power integral substitutes for session energy.
- Unsupported extended settings remain unavailable on TCP. Minimum-power state
  is visible in all modes; native writes are validated only while idle, cloud
  PV-mode writes are validated, and the ineffective cloud Fast setter is guarded.
- SolarGo Auto start was physically demonstrated, but no portable verified
  cloud/native setter plus readback is established for the tested original HCA.
  Accepted cloud writes alone do not establish hardware support.
- Release 3.0.0 declared pymodbus>=3.0.0 and aiomqtt==2.5.1. Actual Modbus
  wire regression used pymodbus 3.15.0; the broad lower bound is not evidence that
  every allowed dependency version was tested.

## Validation and remaining limits

980 unit tests and 13 isolated real Home Assistant smoke scenarios passed on
HA 2026.9.2 / Python 3.14.5. See [validation](VALIDATION.md) for exact scope and
limitations. CI also runs Python 3.12/3.13 and HACS/hassfest checks.

Physical native evidence covers original GW11 HCA. Extended TCP settings, Auto start
API support, original-HCA load-management effect, natural token expiry/MQTT
reauthorization and other hardware remain unverified. Changes to minimum-power
settings require confirmed idle on the tested original HCA; an active-write bypass
is not implemented. Accepted API writes alone do not prove hardware support.

The integration version is 3.0.0. Automatic migration from the historical
sems-wallbox domain is not provided.

### Acknowledgements

Version 3.0 builds on substantial work from previous wallbox releases. Special
thanks to [@pedrodivisez](https://github.com/pedrodivisez) for charging controls,
Gen2/HCA SEMS+, Modbus, translations, documentation and tests, and to
[@frittefrax](https://github.com/frittefrax) for vehicle state, configuration,
manifest and CI improvements. Thanks to [@prezervos](https://github.com/prezervos)
for the wallbox adaptation, maintenance and this release's native TCP work, and
[@TimSoethout](https://github.com/TimSoethout) and the original
[SEMS integration contributors](https://github.com/TimSoethout/goodwe-sems-home-assistant/graphs/contributors)
for the inherited foundation. See the
[full contributor history](https://github.com/prezervos/goodwe-wallbox-sems-home-assistant/graphs/contributors)
and [README Credits](https://github.com/prezervos/goodwe-wallbox-sems-home-assistant#credits).
