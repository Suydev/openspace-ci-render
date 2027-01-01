$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force out | Out-Null
$exe = Get-ChildItem openspace_pkg -Recurse -Filter OpenSpace.exe | Select-Object -First 1
$root = $exe.Directory.Parent.FullName
"EXE: $($exe.FullName) ROOT: $root" | Tee-Object out/result.txt
Copy-Item mesa_pkg/x64/*.dll $exe.Directory.FullName -Force
pip install --quiet openspace-api pillow 2>&1 | Select-Object -Last 2
# discover asset paths
Get-ChildItem (Join-Path $root 'data/assets') -Recurse -Filter *.asset |
  Where-Object { $_.FullName -match 'milkyway|base_blank|earth\\earth|digitaluniverse' } |
  ForEach-Object { $_.FullName.Substring((Join-Path $root 'data/assets').Length+1) } |
  Tee-Object out/assets-found.txt
$mw = Get-ChildItem (Join-Path $root 'data/assets/scene/milkyway') -Filter *.asset -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -notmatch 'constellation' } | Select-Object -First 1
$mwAsset = if ($mw) { 'scene/milkyway/' + $mw.BaseName } else { $null }
"MW asset: $mwAsset" | Tee-Object -Append out/result.txt
Get-ChildItem (Join-Path $root 'data/assets/scene/solarsystem') -Recurse -Filter *.asset | ForEach-Object { $_.FullName.Substring((Join-Path $root 'data/assets').Length+1) } | Tee-Object out/solarsystem-assets.txt
Copy-Item (Join-Path $root 'data/assets/scene/solarsystem/planets/earth/globe.asset') out/earth-globe.asset -Force -ErrorAction SilentlyContinue
$extra=@()
foreach($n in @('scene/solarsystem/sun/sun','scene/solarsystem/planets/jupiter/jupiter','scene/solarsystem/planets/saturn/saturn','scene/solarsystem/planets/mars/mars','scene/solarsystem/planets/venus/venus')){
  if(Test-Path (Join-Path $root ("data/assets/"+$n+".asset"))){$extra+=$n}}
"extra assets: $extra" | Tee-Object -Append out/result.txt
$assets = @('scene/solarsystem/planets/earth/earth','scene/solarsystem/planets/earth/layers/default_layers','scene/solarsystem/planets/earth/layers/colorlayers/blue_marble','scene/milkyway/milkyway/volume','scene/digitaluniverse/milkyway','scene/digitaluniverse/stars') + $extra
$profile = [ordered]@{
  assets = $assets
  camera = @{ altitude=17000000.0; anchor='Earth'; latitude=20.0; longitude=0.0; type='goToGeo' }
  delta_times = @(1.0,60.0,3600.0,86400.0)
  mark_nodes = @('Earth','Sun')
  meta = @{ author='isotopeai'; description='Minimal Earth+MilkyWay CI'; license='MIT'; name='Minimal'; version='1.0' }
  properties = @()
  time = @{ is_paused=$true; type='relative'; value='-1d' }
  version = @{ major=1; minor=5 }
}
$profile | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $root 'data/profiles/minimal.profile')
Copy-Item (Join-Path $root 'data/profiles/minimal.profile') out/minimal.profile -Force
# cfg: disable ALL web modules properly + version check
$cfg = Get-Content (Join-Path $root 'openspace.cfg') -Raw
$cfg = $cfg -replace 'WebGui = \{', 'WebGui = { Enabled = false,'
$cfg = $cfg -replace 'CefWebGui = \{[^}]*Enabled = true','CefWebGui = { Enabled = false'
$cfg = $cfg -replace 'WebBrowser = \{\s*Enabled = true','WebBrowser = { Enabled = false'
$cfg = $cfg -replace 'VersionCheckUrl = "[^"]*"','VersionCheckUrl = ""'
$cfg = $cfg -replace 'UseMultithreadedInitialization = true','UseMultithreadedInitialization = false'
Get-ChildItem (Join-Path $root 'config') | Select Name | Out-File out/config-list.txt
Copy-Item (Join-Path $root 'config/default.json') out/sgct-default.json -Force -ErrorAction SilentlyContinue
$sgct = [ordered]@{ version=1; masteraddress='localhost'; settings=@{display=@{swapinterval=0}}; nodes=@(@{address='localhost'; port=20401; windows=@(@{name='OpenSpace'; stereo='none'; fullscreen=$false; msaa=0; pos=@{x=0;y=0}; size=@{x=1024;y=576}; res=@{x=1920;y=1080}; viewports=@(@{tracked=$true; pos=@{x=0.0;y=0.0}; size=@{x=1.0;y=1.0}; projection=@{type='PlanarProjection'; fov=@{hfov=80.0; vfov=50.534015846724}}})})}); users=@(@{eyeseparation=0.065; pos=@{x=0.0;y=0.0;z=0.0}}); meta=@{author='isotopeai'; description='Windowed 1024x768 framebuffer 1920x1080'; license='MIT'; name='Windowed1080'; version='1.0'} }
$sgct | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $root 'config/windowed1080.json')
Copy-Item (Join-Path $root 'config/windowed1080.json') out/sgct-windowed1080.json -Force
$cfg = $cfg -replace 'default\.json','windowed1080.json'
$cfg = $cfg -replace 'fullscreen1080\.json','windowed1080.json'
$cfg = $cfg -replace 'full\.json','windowed1080.json'
$cfg = $cfg -replace 'ShowLogMessages = true','ShowLogMessages = false'
$cfg = $cfg -replace 'ShowMessage = true','ShowMessage = false'
Set-Content (Join-Path $root 'openspace.cfg') $cfg
Copy-Item (Join-Path $root 'openspace.cfg') out/openspace.cfg -Force
$cap = Start-Job -ScriptBlock {
    Add-Type -AssemblyName System.Windows.Forms,System.Drawing
    New-Item -ItemType Directory -Force out/desktop | Out-Null
    $i=0
    while ($true) {
      try {
        $b=[Windows.Forms.Screen]::PrimaryScreen.Bounds
        $bmp=New-Object Drawing.Bitmap $b.Width,$b.Height
        $g=[Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location,[Drawing.Point]::Empty,$b.Size)
        $bmp.Save((Join-Path (Get-Location) ("out/desktop/{0:D3}.png" -f $i)),[Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
      } catch {}
      $i++; Start-Sleep -Seconds 15
    }
  }
$p = Start-Process $exe.FullName -ArgumentList @('-b','-p','minimal') -WorkingDirectory $root -RedirectStandardOutput out/run-out.txt -RedirectStandardError out/run-err.txt -PassThru -NoNewWindow
$deadline = (Get-Date).AddMinutes(10); $up = $false
while ((Get-Date) -lt $deadline -and -not $p.HasExited) {
  Start-Sleep -Seconds 15
  try { $c = New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',4681); $c.Close(); $up=$true; "API up" | Tee-Object -Append out/result.txt } catch {}
  "wait exited=$($p.HasExited) cpu=$($p.CPU) wsMB=$([int]($p.WorkingSet64/1MB))" | Tee-Object -Append out/result.txt
  if ($up) { break }
}
if ($up) {
  Start-Sleep -Seconds 240
  python drive6.py 2>&1 | Tee-Object out/drive-stdout.txt
  "drive exit: $LASTEXITCODE" | Tee-Object -Append out/result.txt
} else { "API NEVER UP exited=$($p.HasExited)" | Tee-Object -Append out/result.txt }
"screenshot flush wait 60s" | Tee-Object -Append out/result.txt; Start-Sleep -Seconds 60
Stop-Job $cap -ErrorAction SilentlyContinue; Remove-Job $cap -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 5
if (-not $p.HasExited) { $p.Kill() }
Copy-Item (Join-Path $root 'user/recordings') out/recordings -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'logs') out/oslog -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'user/screenshots') out/screenshots -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'screenshots') out/screenshots2 -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force out/native | Out-Null
Get-ChildItem $root -Recurse -Include *.png -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 50000 } | ForEach-Object { Copy-Item $_.FullName (Join-Path 'out/native' $_.Name) -Force; "NATIVE $($_.FullName) $($_.Length)" | Tee-Object -Append out/result.txt }
python -c "import pathlib;from PIL import Image; [print(p, Image.open(p).size) for p in sorted(pathlib.Path('out/native').glob('*.png'))]" 2>&1 | Tee-Object -Append out/result.txt
Get-ChildItem out -Recurse | Select FullName,Length | Out-File out/tree.txt
exit 0
