# Standalone Android APK

This release targets the deployed hackathon backend at **https://13.232.160.232**, with WSS derived from the same origin. No Expo Go or Metro server is needed. The IP can change after EC2 stop/start; confirm deployment status before rebuilding or testing.

## v0.1.5 GPS quality update

[Download APK](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-0.1.5.apk) · [Release notes](https://github.com/c-sidd/fogradar/releases/tag/v0.1.5) · [Checksum](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/SHA256SUMS.txt)

The signed ARM64 release is `org.fogradar.mobile`, versionCode 6, minimum API 24 and target API 36. It can update the previous APK using the same certificate. It aligns discovery's GPS uncertainty limit to the deployed 50 m default, loads an approximate first-fix preview while GPS improves, and rejects cached/out-of-order readings. It does not increase GPS sensor precision. Participant pins remain suppressed while the observer is uncertain, and the stricter hazard accuracy requirement is unchanged.

The build succeeded in 15m43s. The 43,735,570-byte APK passed signing, ZIP alignment, manifest/permission, embedded AWS origin, native map library and updated GPS bundle checks. Signing certificate SHA-256: `0bfb8c223c0f8f39a26c6a7ab2c1f961f37c3fd8675f5f92b5c50ca7d3d3e212`. Typecheck/lint, 16 mobile tests, 50 Python tests and synthetic AWS discovery passed. Hardware retesting of this update remains pending; follow the [phone guide](TWO_PHONE_TEST.md#quick-troubleshooting).

```text
SHA-256  d43a72072f929dd6b9f40d4b70a864075dbc8a5d09fb1a26009739de2b11320e
```

## v0.1.4 full-screen radar

The Android map fills the screen, holds its last reliable position during GPS gaps and displays speed beside each fresh participant's dot. Setup uses the built-in AWS service. The release is signed for `org.fogradar.mobile`, versionCode 5, minimum Android API 24, and ARM64. It uses the same certificate as earlier builds. [APK download](https://github.com/c-sidd/fogradar/releases/download/v0.1.4/FogRadar-0.1.4.apk) · [Release notes](https://github.com/c-sidd/fogradar/releases/tag/v0.1.4) · [Checksum file](https://github.com/c-sidd/fogradar/releases/download/v0.1.4/SHA256SUMS.txt)

The 43,734,554-byte APK passed signing, ZIP alignment, manifest, ARM64 map library and bundle checks. The updated AWS service returned both synthetic speeds and the observer GPS reference. The new layout and GPS behavior still need a physical phone retest. [Full-screen test guide](TWO_PHONE_TEST.md#full-screen-street-map-check)

```text
SHA-256  717e9a0c44d5137af319e90876e6fff2c4b8925b7cb4dc604bb77431f63bc064
```

## v0.1.3 street radar update

The signed ARM64 release adds real streets and paths behind the live radar. Install it over the previous FogRadar APK. The package is `org.fogradar.mobile`, with versionCode 4 and minimum Android API 24. The signed file is 43,732,306 bytes, and its signing certificate matches the previous builds. [APK download](https://github.com/c-sidd/fogradar/releases/download/v0.1.3/FogRadar-0.1.3.apk) · [Release notes](https://github.com/c-sidd/fogradar/releases/tag/v0.1.3) · [Checksum file](https://github.com/c-sidd/fogradar/releases/download/v0.1.3/SHA256SUMS.txt)

The APK passed signature, alignment, permission, AWS endpoint and embedded bundle verification. Package inspection confirmed the ARM64 MapLibre library, OpenFreeMap style address, numbered peer pins and zoom controls.

```text
SHA-256  bfe37a1489824678eb37ad66bd84944eb770e015d96ef49c01271c4135942c9b
```

## v0.1.2 GPS startup update

Install the signed ARM64 APK over v0.1.1. The package is `org.fogradar.mobile`, with versionCode 3 and minimum Android API 24. It uses the same signing certificate as v0.1.1. On the first run, grant location permission and tap **Start session** again. The radar distinguishes the phone's **GPS fix** from the backend's **Radar update**. [APK download](https://github.com/c-sidd/fogradar/releases/download/v0.1.2/FogRadar-0.1.2.apk) · [Release notes](https://github.com/c-sidd/fogradar/releases/tag/v0.1.2) · [Checksum file](https://github.com/c-sidd/fogradar/releases/download/v0.1.2/SHA256SUMS.txt)

The APK is 31,700,119 bytes. Signature, ARM64 package, 16 KiB ZIP alignment, permissions, standalone bundle and AWS endpoint verification passed. The device permission and GPS retest is pending. Follow the [one-phone GPS check](TWO_PHONE_TEST.md#gps-check-with-one-phone).

```text
SHA-256  fca1f3cfcd5a1ea520f0a1794da67d0752f4cd3acfd48f11ce1e53e8a8cd8602
```

## Original v0.1.1 release — December 18, 2026

[Download FogRadar-0.1.1.apk](https://github.com/c-sidd/fogradar/releases/download/v0.1.1/FogRadar-0.1.1.apk). The APK was assembled locally and passed the package verification script. The final cached assembly completed in 5m21s (37 executed tasks, 751 up-to-date), following the initial full native build and toolchain fixes.

| Property | Actual result |
|---|---|
| Package / version | `org.fogradar.mobile` / `0.1.1`, versionCode `2` |
| Size | 31,699,219 bytes (30.23 MiB) |
| Architecture | `arm64-v8a` |
| Android APIs | Minimum 24; target 36; compiled against 37 |
| Backend | `https://13.232.160.232` / WSS; embedded in the standalone Hermes bundle |
| Signing | One FogRadar RSA-2048 signer; APK v2 signature verified |
| Flags | Non-debuggable; backup disabled; cleartext disabled |
| Permissions | Coarse/fine foreground location, internet, and the app's signature-protected AndroidX receiver permission |
| Excluded permissions | Background location/service, storage, overlay and vibration |
| Packaging | 16 KiB ZIP-alignment check passed |

APK SHA-256:
```text
ea2554deb06687194984b86d7fe38cfb0a677e71ec7c5bd066bde9c1a586f6d3
```
Signing certificate SHA-256:
```text
0bfb8c223c0f8f39a26c6a7ab2c1f961f37c3fd8675f5f92b5c50ca7d3d3e212
```

Public download: [release notes](https://github.com/c-sidd/fogradar/releases/tag/v0.1.1) and [checksum](https://github.com/c-sidd/fogradar/releases/download/v0.1.1/SHA256SUMS.txt). The full local package report is `artifacts/android/apk-verification.txt` (ignored by Git). The exact mobile controller/API/WebSocket code again discovered two isolated synthetic participants through AWS with normal TLS verification. Typecheck, lint and all 12 mobile tests passed. The temporary emulator did not complete a usable boot; the final ADB inventory had no attached device. APK installation, launch, permission dialogs and real GPS/two-phone discovery remain **unverified on hardware**. Follow the [two-phone test](TWO_PHONE_TEST.md) to complete those checks.

## Build and verify on Windows

Use PowerShell 7, Node/npm, a complete Gradle-compatible JDK 21 including `javac` and `jlink`, and the existing Android SDK. IDE-bundled runtimes can lack `jlink`; the script rejects them early. This computer has a portable, SHA-256-verified Amazon Corretto 21 in the ignored build-tools directory. In Android Studio's SDK Tools tab, enable Show Package Details and install **CMake 3.31.6**. Windows long paths must already be enabled. See [Expo's Windows native-build guidance](https://docs.expo.dev/troubleshooting/windows-long-paths/). The script checks these requirements before starting.

From the repository root:

```powershell
npm ci --prefix apps/mobile
$jdkRoot = (Resolve-Path '.deployment/android-tools/jdk21/jdk21.0.13_1').Path
.\scripts\build-android.ps1 -JdkPath $jdkRoot -SdkPath 'C:\Users\CS\AppData\Local\Android\Sdk'
.\scripts\verify-android.ps1 -JdkPath $jdkRoot -SdkPath 'C:\Users\CS\AppData\Local\Android\Sdk'
```

Use your own full JDK path on another computer. Install JavaScript dependencies after checkout or lockfile changes; omit `npm ci` on subsequent unchanged builds to retain the native dependency cache. First builds compile substantial C++ dependencies. The default phone APK is **ARM64**, selected for the user's current-generation Android phones. To build a wider APK, pass `-Architectures @('arm64-v8a','armeabi-v7a','x86_64')`; an emulator-only APK can use `-Architectures x86_64`. Check the ABI list in the verification report before installing.

For a retry with unchanged app/config-plugin configuration, `-ReuseNative` uses Expo's `--no-clean` mode to retain the generated project's cache. Omit it after config-plugin changes so Expo regenerates the native project cleanly.

The build generates native files using Expo config plugins, selects CMake 3.31.6 for this local Windows invocation, and copies the signed release with its embedded Hermes bundle to `artifacts/android/FogRadar-<version>.apk`. The filename uses the version in `apps/mobile/app.json`. Add `-Diagnostic` for Gradle diagnostics. Official dependencies and missing SDK components may require downloads.

Local release builds limit native compilation to two jobs and linking to one job per module using CMake/Ninja pools. Gradle runs at most two tasks concurrently. This avoids the observed 36 concurrent compilers exhausting the 16 GiB development computer. These limits apply only with the local-release environment flag, not to unrelated builds or EAS. Changing CMake arguments creates a new native configuration and can require recompilation; completed caches are retained on disk.

If the EC2 IP changes, first restore trusted HTTPS/WSS at the new origin, then pass the same `-BackendUrl https://NEW_IP` to both scripts. The signed release uses the origin supplied at build time.

Verification checks the release signer, Android manifest, non-debuggable flag, disabled cleartext traffic, absence of background location/service permissions, embedded AWS origin and JavaScript bundle, native ABIs, and SHA-256. Its report is `artifacts/android/apk-verification.txt`; the checksum is also in `SHA256SUMS.txt`.

## Signing and updates

The first local build creates `.deployment/fogradar-release.keystore` and `.deployment/android-signing.local.json`, restricted to the current Windows operator. Subsequent builds reuse them. Keep an encrypted private backup outside Git; losing the key means an existing installation cannot receive an in-place update signed with a new key. Do not share `.deployment`, include it in an archive, copy it to AWS, or put passwords in public environment variables.

The Android package is `org.fogradar.mobile`. Git tracks the build scripts and config plugins. Generated native projects, signing material, Gradle caches, APKs and verification artifacts are ignored. EAS preview is an optional APK build path with the AWS origin and HTTPS policy and requires Expo authentication.

## Installation and testing

Follow the [one-phone and two-phone procedures](TWO_PHONE_TEST.md). Both phones can use different networks. Keep the app visible, grant precise location and wait for fresh GPS and speed fixes. Use the separate synthetic simulator for hazard scenarios.

The current build/verification result is recorded in [test results](TEST_RESULTS.md). A successfully assembled and inspected APK does not by itself prove physical-phone GPS, permission or lifecycle behavior.
