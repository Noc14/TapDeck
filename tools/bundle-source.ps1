param([Parameter(Mandatory=$true)][string]$OutputFile)
$ErrorActionPreference='Stop'
$sha='7a4bccee0f1692be722bdfb2f6372d68a8cdddba'
$repo=Split-Path $PSScriptRoot -Parent
$dest=[IO.Path]::GetFullPath($OutputFile)
if(Test-Path -LiteralPath $dest){throw "Output already exists: $dest"}
$stage=Join-Path ([IO.Path]::GetTempPath()) ('tapdeck-'+[guid]::NewGuid().ToString('N'))
$body=Join-Path $stage 'source'
New-Item -ItemType Directory -Path $body -Force | Out-Null
$upstream=Join-Path $stage 'upstream.zip'
Invoke-WebRequest -UseBasicParsing -Uri "https://codeload.github.com/taojy123/KeymouseGo/zip/$sha" -OutFile $upstream
Expand-Archive -LiteralPath $upstream -DestinationPath $body
$up=Join-Path $body "KeymouseGo-$sha"
foreach($file in 'LICENSE','KeymouseGo.py'){
    if(!(Test-Path -LiteralPath (Join-Path $up $file))){throw "Missing upstream file $file"}
}
$tree=Join-Path $body 'TapDeck'
New-Item -ItemType Directory -Path $tree | Out-Null
$manifest=Get-Content -LiteralPath (Join-Path $repo 'release/source-files.txt') -Encoding utf8
foreach($rel in $manifest){
    if($rel -notmatch '^[a-zA-Z0-9_.\-/]+$' -or $rel.Contains('..') -or $rel.StartsWith('/')){throw 'Invalid source path'}
    $f=Join-Path $tree $rel
    New-Item -ItemType Directory -Path (Split-Path $f -Parent) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $repo $rel) -Destination $f
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($body,$dest)
Get-FileHash -LiteralPath $dest -Algorithm SHA256
