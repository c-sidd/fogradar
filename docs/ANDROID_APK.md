# Standalone Android APK

This release targets the deployed hackathon backend at **https://13.232.160.232**, with WSS derived from the same origin. No Expo Go or Metro server is needed. The IP can change after EC2 stop/start; confirm deployment status before rebuilding or testing.

## Verified release — December 18, 2026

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

The build generates native files using Expo config plugins, selects CMake 3.31.6 only for this local Windows invocation, assembles a release with an embedded Hermes bundle and copies it to `artifacts/android/FogRadar-0.1.1.apk`. Add `-Diagnostic` for Gradle diagnostics. Official dependencies and missing supported SDK components may require downloads. A failed build exits with an error; it must not be reported as a completed APK.

Local release builds limit native compilation to two jobs and linking to one job per module using CMake/Ninja pools. Gradle runs at most two tasks concurrently. This avoids the observed 36 concurrent compilers exhausting the 16 GiB development computer. These limits apply only with the local-release environment flag, not to unrelated builds or EAS. Changing CMake arguments creates a new native configuration and can require recompilation; completed caches are retained on disk.

If the EC2 IP changes, first restore trusted HTTPS/WSS at the new origin, then pass the same `-BackendUrl https://NEW_IP` to both scripts. The setup screen also permits a different trusted HTTPS origin without rebuilding.

Verification checks the release signer, Android manifest, non-debuggable flag, disabled cleartext traffic, absence of background location/service permissions, embedded AWS origin and JavaScript bundle, native ABIs, and SHA-256. Its report is `artifacts/android/apk-verification.txt`; the checksum is also in `SHA256SUMS.txt`.

## Signing and updates

The first local build creates `.deployment/fogradar-release.keystore` and `.deployment/android-signing.local.json`, restricted to the current Windows operator. Subsequent builds reuse them. Keep an encrypted private backup outside Git; losing the key means an existing installation cannot receive an in-place update signed with a new key. Do not share `.deployment`, include it in an archive, copy it to AWS, or put passwords in public environment variables.

`org.fogradar.mobile`, version `0.1.1`, versionCode `2`. Build scripts and config plugins are tracked; generated native projects, signing material, Gradle caches, APKs and verification artifacts are ignored. EAS preview remains an optional APK build path with the AWS origin and HTTPS policy, but cloud builds require Expo authentication and were not used for this local release.

## Installation and testing

Follow the [two-phone procedure](TWO_PHONE_TEST.md). USB file transfer avoids publishing an unauthenticated download endpoint on EC2. Both phones can use different networks, but must remain foreground, grant precise location and have valid fresh GPS/speed fixes. Deterministic hazards use the separate synthetic simulator; do not stage road hazards with real vehicles.

The current build/verification result is recorded in [test results](TEST_RESULTS.md). A successfully assembled and inspected APK does not by itself prove physical-phone GPS, permission or lifecycle behavior.
