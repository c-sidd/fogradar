# The problem and the MVP

Winter fog can shrink what a driver sees ahead. A slower or stopped vehicle may become visible only when the following vehicle is close. FogRadar explores whether **phones already travelling in participating vehicles** can share a timely, approximate picture of each other’s movement.

A phone alone cannot sense every vehicle through fog. FogRadar therefore shows only active participants. It never treats an empty map as an empty road. GPS is approximate, speed readings may be unavailable, and ordinary phone GPS cannot resolve traffic lanes. The project is an awareness prototype, with no certified collision prevention claim.

## The solution

A driver starts a temporary foreground session and chooses a 500 m or 1 km discovery range. The Android app sends fresh position, speed, heading and reported accuracy through a trusted WebSocket connection to the AWS backend. Nearby participating devices appear on a north-up street map as dots with their reported speeds. A circular radar provides another presentation of the same participant data.

When the phone reports poor accuracy or stops producing fresh fixes, the client marks awareness as uncertain and hides current participant positions. The backend expires old observations. Leaving the app or ending a session stops location sharing. The map is a visual context, not a navigation route or lane detector.

The backend also estimates stationary-vehicle, sudden-braking and potential-collision conditions from recent motion. These estimates have stricter accuracy and confirmation requirements than basic discovery. Seven isolated synthetic scenarios exercise that logic without staging unsafe driving.

## What we built for Winter Hacks

- Android-first Expo application with foreground GPS, temporary sessions, live map, speed labels and uncertainty states.
- FastAPI service with authenticated WebSocket telemetry, Redis GEO discovery, expiring state and hazard heuristics.
- One Ubuntu EC2 deployment with Caddy HTTPS/WSS, Docker Compose and private Redis.
- Reproducible simulator, signed ARM64 APK, automated tests, a two-phone demonstration recording and a narrated 2:27 demo.

The two supplied phone recordings show one stationary phone reading **0 km/h**, the other reading **4 km/h** at the inspected frame, and each phone displaying the other participant. These clips demonstrate visible discovery and speed labels. They do not establish precision, latency, reliability at highway speeds or real-world crash avoidance. The opening crash and prevention replay in the video are labelled illustrations.

## Design question

Can a small cooperative system provide a usable extra cue in fog while being honest about who it sees and how uncertain its readings are? The MVP demonstrates the full data path and the uncertainty handling. Next steps are broader controlled phone testing, measured latency and battery checks, and improvements informed by those results.
