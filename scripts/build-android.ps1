param(
    [string]$JdkPath = $env:JAVA_HOME,
    [string]$SdkPath = $env:ANDROID_HOME,
    [string]$BackendUrl = 'https://13.232.160.232',
    [ValidateSet('arm64-v8a','armeabi-v7a','x86_64')]
    [string[]]$Architectures = @('arm64-v8a'),
    [switch]$Diagnostic,
    [switch]$ReuseNative
)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$mobileRoot = Join-Path $projectRoot 'apps/mobile'
$version = (Get-Content -Raw -LiteralPath (Join-Path $mobileRoot 'app.json') | ConvertFrom-Json).expo.version
if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Set a numeric Android release version in apps/mobile/app.json.' }
$apkName = "FogRadar-$version.apk"
$privateRoot = Join-Path $projectRoot '.deployment'
$artifactRoot = Join-Path $projectRoot 'artifacts/android'
foreach ($tool in @('java.exe','javac.exe','jlink.exe','keytool.exe')) {
    if (!(Test-Path -LiteralPath (Join-Path $JdkPath "bin/$tool"))) { throw "Set JAVA_HOME or -JdkPath to a complete compatible JDK; missing $tool." }
}
if (!(Test-Path -LiteralPath $SdkPath)) { throw 'Set ANDROID_HOME or -SdkPath to the Android SDK.' }
if (!(Test-Path -LiteralPath (Join-Path $SdkPath 'cmake/3.31.6/bin/ninja.exe'))) { throw 'Install CMake 3.31.6 in Android Studio > SDK Tools > Show Package Details before building on Windows.' }
if ((Get-ItemPropertyValue 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' LongPathsEnabled -ErrorAction SilentlyContinue) -ne 1) { throw 'Windows long paths must be enabled for the Android native toolchain; see docs/ANDROID_APK.md.' }
$origin = [Uri]$BackendUrl
if ($origin.Scheme -ne 'https' -or $origin.AbsolutePath -ne '/' -or $origin.Query -or $origin.UserInfo) { throw 'An HTTPS backend origin is required.' }
New-Item -ItemType Directory -Force $privateRoot,$artifactRoot | Out-Null
$signingPath = Join-Path $privateRoot 'android-signing.local.json'
$keystorePath = Join-Path $privateRoot 'fogradar-release.keystore'
if (!(Test-Path -LiteralPath $signingPath)) {
    if (Test-Path -LiteralPath $keystorePath) { throw 'Keystore exists without its signing config; preserve it and recover the existing configuration.' }
    $bytes = [Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
    $password = [Convert]::ToBase64String($bytes)
    @{ storePassword=$password; keyPassword=$password; alias='fogradar' } | ConvertTo-Json | Set-Content -LiteralPath $signingPath
}
$signing = Get-Content -Raw -LiteralPath $signingPath | ConvertFrom-Json
$env:JAVA_HOME = $JdkPath
$env:ANDROID_HOME = $SdkPath
$env:ANDROID_SDK_ROOT = $SdkPath
$env:GRADLE_USER_HOME = Join-Path $privateRoot 'gradle'
$env:EXPO_PUBLIC_API_URL = $origin.GetLeftPart([UriPartial]::Authority)
$env:FOGRADAR_ALLOW_HTTP = '0'
$env:FOGRADAR_LOCAL_RELEASE = '1'
$env:FOGRADAR_KEYSTORE_FILE = $keystorePath
$env:FOGRADAR_KEYSTORE_PASSWORD = $signing.storePassword
$env:FOGRADAR_KEY_ALIAS = $signing.alias
$env:FOGRADAR_KEY_PASSWORD = $signing.keyPassword
$env:CI = '1'
$env:NODE_ENV = 'production'
try {
    if (!(Test-Path -LiteralPath $keystorePath)) {
        & (Join-Path $JdkPath 'bin/keytool.exe') -genkeypair -keystore $keystorePath -storetype JKS -alias $signing.alias -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=FogRadar Hackathon, O=FogRadar' -storepass:env FOGRADAR_KEYSTORE_PASSWORD -keypass:env FOGRADAR_KEY_PASSWORD
        if ($LASTEXITCODE -ne 0) { throw 'Signing key generation failed.' }
    }
    # Restrict signing material to this Windows operator; never copy it into the APK or Git.
    $operatorIdentity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    foreach ($file in @($signingPath,$keystorePath)) {
        & icacls $file /inheritance:r /grant:r "${operatorIdentity}:(F)" | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not protect local signing material.' }
    }
    Push-Location $mobileRoot
    try {
        $prebuildArguments = @('expo','prebuild','--platform','android','--no-install')
        if ($ReuseNative) { $prebuildArguments += '--no-clean' }
        & npx @prebuildArguments
        if ($LASTEXITCODE -ne 0) { throw 'Expo native generation failed.' }
        Push-Location (Join-Path $mobileRoot 'android')
        try {
            $gradleArguments = @(':app:assembleRelease', '--no-daemon', '--max-workers=2', '-Dorg.gradle.jvmargs=-Xmx4096m -XX:MaxMetaspaceSize=1024m', "-PreactNativeArchitectures=$($Architectures -join ',')")
            # SDK 58 reads this property for all native modules. Ninja 1.12+ supports Windows long paths.
            $gradleArguments += '-Pandroid.cmakeVersion=3.31.6'
            if ($Diagnostic) { $gradleArguments += @('--info', '--stacktrace') }
            & .\gradlew.bat @gradleArguments
            if ($LASTEXITCODE -ne 0) { throw 'Android release assembly failed.' }
        } finally { Pop-Location }
    } finally { Pop-Location }
    $source = Join-Path $mobileRoot 'android/app/build/outputs/apk/release/app-release.apk'
    $target = Join-Path $artifactRoot $apkName
    Copy-Item -LiteralPath $source -Destination $target -Force
    $hash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $apkName" | Set-Content -LiteralPath (Join-Path $artifactRoot 'SHA256SUMS.txt')
    Write-Output "APK created: $target"
    Write-Output "SHA256: $hash"
} finally {
    Remove-Item Env:FOGRADAR_KEYSTORE_PASSWORD,Env:FOGRADAR_KEY_PASSWORD -ErrorAction SilentlyContinue
}
