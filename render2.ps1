$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force out | Out-Null
$exe = Get-ChildItem openspace_pkg -Recurse -Filter OpenSpace.exe | Select-Object -First 1
$root = $exe.Directory.Parent.FullName
"EXE: $($exe.FullName) ROOT: $root" | Tee-Object out/result.txt
Copy-Item mesa_pkg/x64/*.dll $exe.Directory.FullName -Force
pip install --quiet openspace-api 2>&1 | Select-Object -Last 3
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
      $i++; Start-Sleep -Seconds 30
    }
  }
$cfg = Get-Content (Join-Path $root 'openspace.cfg') -Raw
$cfg = $cfg -replace 'CefWebGui = \{[^}]*Enabled = true','CefWebGui = { Enabled = false'
$cfg = $cfg -replace 'WebBrowser = \{\s*Enabled = true','WebBrowser = { Enabled = false'
Set-Content (Join-Path $root 'openspace.cfg') $cfg
Copy-Item trimmed.profile (Join-Path $root 'data/profiles/trimmed.profile') -Force
Copy-Item (Join-Path $root 'openspace.cfg') out/openspace.cfg -Force -ErrorAction SilentlyContinue
$p = Start-Process $exe.FullName -ArgumentList @('-b','-p','trimmed') -WorkingDirectory $root -RedirectStandardOutput out/run-out.txt -RedirectStandardError out/run-err.txt -PassThru -NoNewWindow
# wait for API port (asset sync can take minutes on llvmpipe runner)
$deadline = (Get-Date).AddMinutes(12); $up = $false
while ((Get-Date) -lt $deadline -and -not $p.HasExited) {
  Start-Sleep -Seconds 20
  foreach ($port in 4681,4682) {
    try { $c = New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',$port); $c.Close(); $up=$true; "API port $port up" | Tee-Object -Append out/result.txt; break } catch {}
  }
  "wait exited=$($p.HasExited) cpu=$($p.CPU) wsMB=$([int]($p.WorkingSet64/1MB))" | Tee-Object -Append out/result.txt
  if ($up) { break }
}
if ($up) {
  Start-Sleep -Seconds 900
  python drive.py 2>&1 | Tee-Object out/drive-stdout.txt
  Stop-Job $cap -ErrorAction SilentlyContinue; Remove-Job $cap -Force -ErrorAction SilentlyContinue
  "drive exit: $LASTEXITCODE" | Tee-Object -Append out/result.txt
} else { "API NEVER UP exited=$($p.HasExited)" | Tee-Object -Append out/result.txt }
Start-Sleep -Seconds 10
if (-not $p.HasExited) { $p.Kill() }
Get-ChildItem $root -Recurse -Include *.png,*.jpg -ErrorAction SilentlyContinue |
  Where-Object { $_.FullName -match 'screenshot' } |
  Sort-Object LastWriteTime | ForEach-Object { "$($_.LastWriteTime) $($_.Length) $($_.FullName)" } | Tee-Object out/screenshots.txt
Copy-Item (Join-Path $root 'logs') out/oslog -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'data/profiles/default.profile') out/default.profile -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'user/screenshots') out/screenshots -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'screenshots') out/screenshots2 -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem out -Recurse | Select FullName,Length | Out-File out/tree.txt

exit 0
