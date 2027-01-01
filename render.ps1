$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force out | Out-Null
$exe = Get-ChildItem openspace_pkg -Recurse -Filter OpenSpace.exe | Select-Object -First 1
if (-not $exe) { "NO OpenSpace.exe FOUND" | Tee-Object out/result.txt; Get-ChildItem openspace_pkg -Recurse | Select-Object -First 200 FullName | Out-File out/tree.txt; exit 1 }
"EXE: $($exe.FullName)" | Tee-Object out/result.txt
$root = $exe.Directory.Parent.FullName
if (-not (Test-Path (Join-Path $root 'openspace.cfg'))) { $root = $exe.Directory.FullName }
"ROOT: $root" | Tee-Object -Append out/result.txt
Get-ChildItem $root | Select Name | Out-File out/root.txt
if (Test-Path (Join-Path $root 'data/profiles')) { Get-ChildItem (Join-Path $root 'data/profiles') | Select Name | Out-File out/profiles.txt }
if (Test-Path (Join-Path $root 'config')) { Get-ChildItem (Join-Path $root 'config') | Select Name | Out-File out/configs.txt }
# Mesa software OpenGL beside exe (llvmpipe, GL 4.6 core in Mesa 26.3.1)
Copy-Item mesa_pkg/x64/*.dll $exe.Directory.FullName -Force
Get-ChildItem $exe.Directory.FullName -Filter *.dll | Select Name,Length | Out-File out/dlls.txt
# Help / CLI probe
$p = Start-Process $exe.FullName -ArgumentList '--help' -WorkingDirectory $root -RedirectStandardOutput out/help-out.txt -RedirectStandardError out/help-err.txt -PassThru -NoNewWindow
if (-not $p.WaitForExit(60000)) { $p.Kill(); "help timeout killed" | Tee-Object -Append out/result.txt }
"help exit: $($p.ExitCode)" | Tee-Object -Append out/result.txt
# Render attempt: bypass launcher, default profile from openspace.cfg, 5 min cap
$args = @('-b')
$p = Start-Process $exe.FullName -ArgumentList $args -WorkingDirectory $root -RedirectStandardOutput out/run-out.txt -RedirectStandardError out/run-err.txt -PassThru -NoNewWindow
$deadline = (Get-Date).AddMinutes(5)
while ((Get-Date) -lt $deadline -and -not $p.HasExited) {
  Start-Sleep -Seconds 15
  $shots = Get-ChildItem $root -Recurse -Include *.png,*.jpg -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match 'screenshot' }
  "t=$([int]((Get-Date)-($deadline.AddMinutes(-5))).TotalSeconds)s exited=$($p.HasExited) screenshots=$($shots.Count) cpu=$($p.CPU) wsMB=$([int]($p.WorkingSet64/1MB))" | Tee-Object -Append out/result.txt
}
if (-not $p.HasExited) { "STILL RUNNING after 5min = engine up (probe pass), killing" | Tee-Object -Append out/result.txt; $p.Kill() }
else { "EXITED code=$($p.ExitCode)" | Tee-Object -Append out/result.txt }
Get-ChildItem $root -Recurse -Include *.log,*.png,*.jpg -ErrorAction SilentlyContinue | Select FullName,Length | Out-File out/files.txt
Copy-Item (Join-Path $root 'log') out/log -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $root 'user/screenshots') out/screenshots -Recurse -Force -ErrorAction SilentlyContinue
Get-Content out/run-out.txt -Tail 60 -ErrorAction SilentlyContinue
Get-Content out/run-err.txt -Tail 60 -ErrorAction SilentlyContinue
