param([string]$Sdk=$env:ANDROID_SDK_ROOT,[string]$Java=$env:JAVA_HOME,[string]$Out="TapDeck-6.0.0.apk",[string]$Build="build-android",[string]$Keys="local-link-signing")
$ErrorActionPreference="Stop"
if(!$Sdk){$Sdk=$env:ANDROID_HOME}
if(!$Java -or !$Sdk){throw "Set JAVA_HOME and ANDROID_HOME, or pass -Java and -Sdk."}
$env:JAVA_HOME=$Java
$env:PATH="$Java\bin;"+$env:PATH
$tools=Join-Path $Sdk 'build-tools\35.0.1'
$android=Join-Path $Sdk 'platforms\android-35\android.jar'
$here=$PSScriptRoot
$bt=[IO.Path]::GetFullPath((Join-Path (Get-Location) $Build))
New-Item -ItemType Directory -Path "$bt\classes","$bt\gen","$bt\dex",$Keys -Force | Out-Null
function Invoke-BuildTool { $program=$args[0]; $paramsArray=$args[1..($args.Length-1)]; & $program @paramsArray; if($LASTEXITCODE -ne 0){throw "$program failed"} }
Invoke-BuildTool "$tools\aapt2.exe" compile --dir "$here\res" -o "$bt\res.zip"
Invoke-BuildTool "$tools\aapt2.exe" link -I $android --manifest "$here\AndroidManifest.xml" --java "$bt\gen" -o "$bt\raw.apk" "$bt\res.zip"
$src=@(Get-ChildItem "$here\src","$bt\gen" -Recurse -Filter *.java | ForEach-Object {$_.FullName})
Invoke-BuildTool "$Java\bin\javac.exe" -encoding UTF-8 -source 8 -target 8 -bootclasspath "$android;$tools\core-lambda-stubs.jar" -d "$bt\classes" @src
Invoke-BuildTool "$Java\bin\jar.exe" cf "$bt\app.jar" -C "$bt\classes" .
Invoke-BuildTool "$Java\bin\java.exe" -cp "$tools\lib\d8.jar" com.android.tools.r8.D8 --release --min-api 26 --lib $android --output "$bt\dex" "$bt\app.jar"
Invoke-BuildTool "$Java\bin\jar.exe" uf "$bt\raw.apk" -C "$bt\dex" classes.dex
Invoke-BuildTool "$tools\zipalign.exe" -f -p 4 "$bt\raw.apk" "$bt\aligned.apk"
if(!(Test-Path "$Keys\link.jks")){
    $bytes=New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [IO.File]::WriteAllText((Join-Path (Resolve-Path $Keys) 'pass.txt'),[Convert]::ToBase64String($bytes))
    Invoke-BuildTool "$Java\bin\keytool.exe" -genkeypair -keystore "$Keys\link.jks" "-storepass:file" "$Keys\pass.txt" -alias link -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=TapDeck Android"
}
Invoke-BuildTool "$Java\bin\java.exe" -jar "$tools\lib\apksigner.jar" sign --ks "$Keys\link.jks" --ks-pass "file:$Keys\pass.txt" --ks-key-alias link --v4-signing-enabled false --out $Out "$bt\aligned.apk"
Invoke-BuildTool "$Java\bin\java.exe" -jar "$tools\lib\apksigner.jar" verify --verbose $Out
Invoke-BuildTool "$tools\zipalign.exe" -c 4 $Out


