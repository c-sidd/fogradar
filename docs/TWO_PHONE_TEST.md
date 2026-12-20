# FogRadar two-phone test
Use the same signed standalone APK on both Android phones. This is a controlled prototype test; no driving or sudden-braking experiment is needed. Configure while parked, or test on foot in a safe open area away from traffic.

## Install
The phone release targets **ARM64** for the current-generation Android phones you described. Confirm the actual minimum Android version and ABI in `docs/ANDROID_APK.md`; older 32-bit phones need a separately selected build architecture.

1. On each phone, [download the signed APK from GitHub](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-0.1.5.apk), then open it from **Files → Downloads**. Alternatively, transfer `artifacts/android/FogRadar-0.1.5.apk` from this computer by USB. If Android asks, allow that file manager to install this APK. You can revoke that permission afterward.
2. Install **FogRadar**, not Expo Go. This release contains its JavaScript bundle and needs neither Metro, a USB cable, nor a shared Wi-Fi network while running. Both phones need working internet.
3. If Android reports a conflicting existing package/signature, remove an older FogRadar test installation first, then install this APK. In-memory session state is discarded; no saved journeys are expected. Keep the same local signing key for future in-place updates.
4. On each phone open [backend readiness](https://13.232.160.232/ready) in its browser. It should show `{"status":"ready"}` with no certificate warning. If trust fails, stop and report the error; do not bypass HTTPS.

The APK's checksum, signing-certificate fingerprint, supported Android/API versions and native verification results are recorded in [the APK record](ANDROID_APK.md). The APK is distributed as a GitHub release asset, outside Git history. Signing secrets remain private. Never share the `.deployment` directory or signing keystore.

## Session setup on both phones
- Enable Android location services and automatic date/time. Incorrect clocks can cause telemetry rejection.
- Open FogRadar. The signed release connects to the hosted AWS service automatically.
- Select car on phone A and truck on phone B so you can recognize the other participant. Choose 500 m on both.
- The signed release starts in live mode. If you're using a development build, leave **Isolated simulation session** off on both phones.
- Tap **Start session**. On the first run, grant **precise location** while using the app, then tap **Start session** again when FogRadar shows that location access is ready. The app waits for that tap before connecting or tracking. If you previously denied access, enable foreground precise access in Android Settings → Apps → FogRadar → Permissions.
- Keep both apps visible on the radar screen. The app keeps the screen awake only during an active session. Leaving the app deliberately ends tracking and requires a fresh session.

## GPS check with one phone

Start one live session outdoors and keep FogRadar on screen. The map or circular radar shows your phone at the center. Tap **Radar only** for the detailed **GPS fix**, **GPS uncertainty**, and **Radar update** readings. Walk a few metres on foot in a safe area if speed is initially unavailable. Once the GPS fix and speed are accepted, the live status should appear. Expect zero nearby participants with only one phone.

If the older v0.1.1 build shows **Session ended when the app left the foreground** during the permission prompt, give FogRadar precise location access in Android Settings first. Reopen FogRadar and start again with the app visible.

## Full-screen street map check

1. Start an Android live session. After a GPS fix and the street tiles load, the map should fill the screen behind the controls. Check for roads, the center marker and the dashed discovery boundary.
2. Walk a short distance on foot. The map should move to keep your GPS marker centered. If GPS reception briefly pauses, the map should hold its last position and resume following when a fresh fix arrives.
3. With a second live phone, check that its dot has a speed beside it in km/h. Have the second person stop, then walk briefly to see if the reading updates. The street map omits stale or uncertain peers. **Zoom in** helps separate very close markers and **Fit range** shows the configured radius.
4. Tap **Radar only** for detailed participant and GPS readings. Tap **Show streets** to return to the map during the same session. If the map tiles fail to load, the circular radar appears automatically. Street view loads OpenFreeMap tiles for the visible area.

## 1 — Discovery (required)
Place the phones 20–50 m apart in a safe open location with good sky visibility; do not infer GPS lanes or exact short-range spacing. Allow time for GPS to settle.

Expected on **both** phones:
- Live status, own speed in km/h when available, own GPS uncertainty and updated time.
- One nearby participant corresponding to the other phone, with its vehicle type, approximate distance, speed and age.
- A north-up radar: north is the top; it does not rotate with the phone. Peer direction is shown only when reported heading is available.

Unknown GPS speed is not fabricated as zero. If the screen waits for a valid position/speed, keep it open outdoors and, if safe, walk slowly a few metres on foot. Do not drive to force a fix. Approximate/poor GPS, indoor reception, battery restrictions or unavailable sensor speed can prevent sharing. Record the displayed message if it persists. An empty radar is not an empty-road claim.

## 2 — Update and range (required)
While one person holds each phone, move a short distance on foot in the safe area and confirm the approximate marker/distance changes on both. GPS drift is expected. Do not claim 1 m accuracy or time updates using unsynchronized phone clocks.

End both sessions. Start again with 1 km and confirm discovery still works. Crossing the actual 500 m boundary is optional; do not create an unsafe journey for it. The range is a discovery radius, not visual range or a lane.

## 3 — Network interruption (required)
Keep phone A foreground and connected. On phone B, turn off network connectivity using its system controls. Opening settings may background FogRadar, which intentionally ends its session.

Expected:
- B shows a lost/ended session or unavailable live updates; stale peer markers must not remain indefinitely as live data.
- A may remove B promptly if a clean disconnect reaches the server, otherwise B becomes stale/uncertain around 3 s and disappears after roughly 10 s of missing telemetry.
- Restore B's connectivity and reopen FogRadar. Start a **new session**; there is no silent session resumption. Both phones should rediscover each other.

If you need to test stale telemetry separately from clean background termination, use the labelled simulator `stale` scenario. Do not treat immediate cleanup on Android backgrounding as a stale-data failure.

## 4 — End/background/permission checks (required)
- Tap End session on B: B returns to setup and A removes its marker. Location sharing should stop.
- Restart B, then press Android Home or switch apps: the session ends. Returning must not silently resume GPS.
- Repeat using Android Back: it should end an active/starting session before leaving.
- With both sessions ended, deny location permission on B and try Start: it should explain that permission is needed, without claiming live awareness. Restore permission before retesting.

There may be a short network/cleanup delay on A; report persistent markers beyond the stale/expiry window. Do not rely solely on the OS's transient location icon to prove a subscription has stopped.

## 5 — Potential hazards (synthetic only)
Do not stage a stationary truck, collision path or hard braking with real vehicles. The project already has reproducible simulation scenarios:
```powershell
.venv\Scripts\python.exe apps/simulator/run.py --base-url https://13.232.160.232 --scenario all
```
These use a separate simulation namespace and fixed synthetic origins. Your real phones will not automatically occupy the simulator observer's virtual position, even with the simulation switch on. Use the simulator console/CLI for hazard evidence and the phones for actual GPS/network evidence. Do not conflate the two.

## Results to send back
For each phone, record only model, Android version and app version, plus:

| Check | Phone A | Phone B |
|---|---|---|
| APK installs and starts without Metro | | |
| HTTPS readiness trusted | | |
| Precise foreground permission granted | | |
| Finds the other participating phone | | |
| Approximate marker updates | | |
| 1 km session works | | |
| Network interruption handled | | |
| New session rediscovers peer | | |
| End/Home/Back stop the session | | |
| Denied permission explained | | |

Include the exact on-screen error and whether it occurred on Wi-Fi or mobile data. A screenshot can help, but hide private location/map details and never send session tokens, APK signing material or AWS credentials. Keep real location traces out of Git. Actual phone results are pending until you run these checks; automated synthetic tests do not count as a two-phone demonstration.

## Quick troubleshooting
- **Improving GPS / waiting for GPS:** enable Android Location and FogRadar's precise permission; in Android Location services enable Google Location Accuracy if available. Test outdoors away from buildings, keep FogRadar visible and allow 30–60 seconds for a cold fix. This is a troubleshooting interval, not a guaranteed fix time. Keep automatic date/time on. If it persists, record the displayed accuracy and message without sharing coordinates.
- **v0.1.5 GPS behavior:** a fresh first fix with reported uncertainty up to 1 km can load an approximate basemap with a grey phone marker. Participant dots remain hidden until observer accuracy is at most 50 m and the server reports available awareness. Subsequent poor fixes hold the last map center. The stricter 15 m hazard gate is unchanged. Missing GPS speed stays unknown; the app does not invent zero speed or snap your position to a road.
- **Cannot install:** check minimum Android version/ABI in the APK report, free space and old conflicting FogRadar signature. Use the same APK on both devices.
- **Connection error:** verify [AWS readiness](https://13.232.160.232/ready) in the browser, and check internet and automatic date/time. If the EC2 IP changes after stop/start, the APK must be rebuilt for the new trusted address.
- **Connected but no peer:** check both are live (simulation OFF), same range, within range, foreground and receiving valid fresh GPS/speed. An indoor GPS fix or approximate permission can be too uncertain.
- **Stale/grey:** data is old or inaccurate; wait for a fresh outdoor fix or restart a session after reconnection. Grey is not a claim of a detected road hazard.
- **No warning in a real-phone walk:** hazard heuristics have trajectory/speed/confirmation gates. Basic discovery is the phone test goal; use simulations for deterministic warnings.
