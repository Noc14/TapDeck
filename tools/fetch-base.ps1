$ErrorActionPreference='Stop'
$expected='cc11d0ed3aae4a8ad5782386e4746cc7ce611535bc7e5b98b75eacd4b2e88f43'
$target='build-upstream/KeymouseGo_v5.2.1_win.exe'
if(Test-Path -LiteralPath $target){
    if((Get-FileHash -LiteralPath $target).Hash -ne $expected){throw 'Existing file has the wrong digest'}
    return
}
$release=Invoke-RestMethod -Uri 'https://api.github.com/repos/taojy123/KeymouseGo/releases/tags/v5.2.1' -Headers @{'User-Agent'='TapDeck-Build'}
New-Item -ItemType Directory -Path build-upstream -Force | Out-Null
foreach($item in $release.assets){
    if($item.name -notmatch '\.exe$'){continue}
    if(!$item.browser_download_url.StartsWith('https://github.com/taojy123/KeymouseGo/releases/download/v5.2.1/')){continue}
    $dl=$target+'.'+[guid]::NewGuid().ToString('N')+'.tmp'
    Invoke-WebRequest -UseBasicParsing -Uri $item.browser_download_url -OutFile $dl
    if((Get-FileHash -LiteralPath $dl).Hash -eq $expected){
        Move-Item -LiteralPath $dl -Destination $target
        Write-Output "Verified $target"
        return
    }
    Remove-Item -LiteralPath $dl
}
throw 'Supply the verified v5.2.1 Windows executable manually.'
