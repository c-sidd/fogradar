param(
    [string]$JdkPath = $env:JAVA_HOME,
    [string]$SdkPath = $env:ANDROID_HOME,
    [string]$BackendUrl = 'https://13.232.160.232',
    [string]$ApkPath
)
$ErrorActionPreference = 'Stop'
$origin = [Uri]$BackendUrl
if ($origin.Scheme -ne 'https' -or $origin.AbsolutePath -ne '/' -or $origin.Query -or $origin.UserInfo) { throw 'An HTTPS backend origin is required.' }
$expectedOrigin = $origin.GetLeftPart([UriPartial]::Authority)
if (!$ApkPath) {
    $version = (Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot '../apps/mobile/app.json') | ConvertFrom-Json).expo.version
    if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Set a numeric Android release version in apps/mobile/app.json.' }
    $ApkPath = Join-Path $PSScriptRoot "../artifacts/android/FogRadar-$version.apk"
}
$ApkPath = (Resolve-Path -LiteralPath $ApkPath).Path
$env:JAVA_HOME = $JdkPath
$tools = Get-ChildItem -LiteralPath (Join-Path $SdkPath 'build-tools') -Directory | Where-Object Name -Match '^\d+\.\d+\.\d+$' | Sort-Object { [Version]$_.Name } -Descending | Select-Object -First 1
if (!$tools) { throw 'No Android build-tools directory found.' }
$signer = Join-Path $tools.FullName 'apksigner.bat'
$signature = & $signer verify --verbose --print-certs $ApkPath
if ($LASTEXITCODE -ne 0) { throw 'APK signature verification failed.' }
if (!($signature -match '^Number of signers: 1$')) { throw 'Exactly one APK signer is required.' }
if (!($signature -match 'certificate DN:.*CN=FogRadar Hackathon(?:,|$)')) { throw 'Unexpected release signing identity.' }
& (Join-Path $tools.FullName 'zipalign.exe') -c -P 16 4 $ApkPath
if ($LASTEXITCODE -ne 0) { throw 'APK ZIP alignment verification failed.' }
$badging = & (Join-Path $tools.FullName 'aapt2.exe') dump badging $ApkPath
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect APK package metadata.' }
$manifest = & (Join-Path $tools.FullName 'aapt2.exe') dump xmltree $ApkPath --file AndroidManifest.xml
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect APK manifest.' }
if (!($badging -match "package: name='org.fogradar.mobile'")) { throw 'Unexpected application package.' }
if ($badging -match 'application-debuggable') { throw 'APK must not be debuggable.' }
$cleartext = $manifest | Select-String 'usesCleartextTraffic'
if (!$cleartext -or "$cleartext" -notmatch '=\s*(?:\(type[^)]*\))?\s*(?:0x0\b|false\b)') { throw 'Cleartext traffic must be explicitly disabled.' }
if ($manifest -match 'ACCESS_BACKGROUND_LOCATION|FOREGROUND_SERVICE_LOCATION') { throw 'This test build must use foreground location only.' }
if ($manifest -match 'android\.permission\.(READ_EXTERNAL_STORAGE|WRITE_EXTERNAL_STORAGE|SYSTEM_ALERT_WINDOW|VIBRATE)') { throw 'Unused scaffold permissions must be removed from the release.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($ApkPath)
try {
    $entry = $zip.GetEntry('assets/index.android.bundle')
    if (!$entry -or $entry.Length -lt 100000) { throw 'Standalone JavaScript bundle missing.' }
    $reader = [IO.StreamReader]::new($entry.Open(), [Text.Encoding]::UTF8)
    try { $bundle = $reader.ReadToEnd() } finally { $reader.Dispose() }
    if (!$bundle.Contains($expectedOrigin)) { throw 'Configured backend origin is missing from the compiled bundle.' }
    if ($bundle.Contains('http://10.0.2.2:8000')) { throw 'Unexpected old development backend in the compiled bundle.' }
    $abis = $zip.Entries | Where-Object FullName -Match '^lib/[^/]+/' | ForEach-Object { $_.FullName.Split('/')[1] } | Sort-Object -Unique
} finally { $zip.Dispose() }
$hash = (Get-FileHash -LiteralPath $ApkPath -Algorithm SHA256).Hash.ToLowerInvariant()
$output = @('PASS: signed standalone APK, backend endpoint embedded, cleartext disabled, foreground location only', "Backend: $expectedOrigin", "SHA256: $hash", "ABIs: $($abis -join ', ')", '', 'SIGNATURE')
$output += $signature
$output += @('', 'PACKAGE')
$output += $badging
$output += @('', 'CLEARTEXT', "$cleartext")
$output | Set-Content -LiteralPath (Join-Path (Split-Path $ApkPath) 'apk-verification.txt')
$output
