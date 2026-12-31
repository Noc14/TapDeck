param([Parameter(Mandatory=$true)][string]$Base,[string]$Python='python',[string]$Java=$env:JAVA_HOME)
$ErrorActionPreference='Stop'
$baseFile=(Resolve-Path -LiteralPath $Base).Path
$pythonPath=(Get-Command $Python).Source
$javaPath=Join-Path $Java 'bin/java.exe'
$compiler=Join-Path $Java 'bin/javac.exe'
function Invoke-CheckedTool { $exe=$args[0];$paramsArray=$args[1..($args.Length-1)]; & $exe @paramsArray; if($LASTEXITCODE -ne 0){throw "$exe exited $LASTEXITCODE"} }
Push-Location (Split-Path $PSScriptRoot -Parent)
$oldPython=$env:TAPDECK_TEST_PYTHON
try {
    $tmp=Join-Path (Get-Location) ("build-tests/"+[guid]::NewGuid().ToString('N'))
    $qa=Join-Path $tmp 'qa'
    $classes=Join-Path $tmp 'classes'
    New-Item -ItemType Directory -Path "$qa/scripts",$classes -Force | Out-Null
    Invoke-CheckedTool $compiler -encoding UTF-8 -d $classes android/src/Wire.java android/src/Direct.java android/src/Dual.java tests/Interop.java tests/ProbeCheck.java tests/DualCheck.java
    Invoke-CheckedTool $javaPath -cp $classes app.kmg.link.ProbeCheck
    Invoke-CheckedTool $pythonPath -B -X utf8 tests/dual_test.py $javaPath $classes
    Invoke-CheckedTool $javaPath -cp $classes app.kmg.link.Interop prepare $qa
    $env:TAPDECK_TEST_PYTHON=$pythonPath
    Invoke-CheckedTool $pythonPath -B -X utf8 desktop/build.py $baseFile "$qa/Test.exe" tests/desktop_test.py
    $process=Start-Process -FilePath "$qa/Test.exe" -WorkingDirectory $qa -WindowStyle Hidden -PassThru
    if(!$process.WaitForExit(80000)){throw 'Desktop tests timed out'}
    $log=Get-Content -LiteralPath "$qa/probe.txt" -Encoding UTF8
    $log | Write-Output
    if($process.ExitCode -ne 0 -or $log[-1] -ne 'PASS'){throw 'Desktop tests failed'}
    Invoke-CheckedTool $javaPath -cp $classes app.kmg.link.Interop verify $qa
} finally {
    $env:TAPDECK_TEST_PYTHON=$oldPython
    Pop-Location
}
