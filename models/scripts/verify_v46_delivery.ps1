# verify_v46_delivery.ps1 - one-shot integrity check for the v46 delivery (state 2026-12-16 S38 / s38_bake_export.py, plan C full bake).
# ASCII-only on purpose: PowerShell 5.1 reads a BOM-less .ps1 with the ANSI codepage,
# so every non-ASCII name is resolved through wildcards or read from tool output.
#
# usage : powershell -ExecutionPolicy Bypass -File models\scripts\verify_v46_delivery.ps1
# options: -Repo <path>  -Node <node.exe>  -Blender <blender.exe>  -SkipBlend
# exit   : 0 = all checks PASS, 1 = at least one FAIL
param(
  [string]$Repo = '',
  [string]$Node = 'D:\nodejs\node.exe',
  [string]$Blender = 'D:\Blender\blender.exe',
  [switch]$SkipBlend
)

$ErrorActionPreference = 'Continue'
if (-not $Repo) { $Repo = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)) }
$models = Join-Path $Repo 'models'

$script:pass = 0
$script:fail = 0
function Chk([string]$name, [bool]$cond, [string]$detail) {
  if ($cond) { $script:pass++; Write-Host ("PASS  {0}" -f $name) }
  else { $script:fail++; Write-Host ("FAIL  {0}  [{1}]" -f $name, $detail) }
}
function Get-Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function Resolve-One([string]$pattern) {
  $hits = @(Get-ChildItem -Path $pattern -File -ErrorAction SilentlyContinue)
  if ($hits.Count -ne 1) { return '' }
  return $hits[0].FullName
}

# ------------------------------------------------------------------ 1. file hashes
$specs = @(
  @{ label = 'blend_v46';    pat = (Join-Path $models '*_v46.blend');                  bytes = 429360981; sha = 'c4645066cc9dee3ef94513d0abb316703d9f2c0bf3c1e9ce23dc085240ac95f2' },
  @{ label = 'glb_v46';      pat = (Join-Path $models 'gltf\*_v46.glb');              bytes = 190137936; sha = 'fe09492d645e923e7618aeb63c74649f30b62541164a7db7cc99460af6071a20' },
  @{ label = 'glb_v46_7z';   pat = (Join-Path $models 'gltf\factory-v46.7z');         bytes = 49698487;  sha = '4b8b44780ca46c2f4e31a8fb09a8431d44a621db330009182b796560094ae610' },
  @{ label = 'anim_v46_json'; pat = (Join-Path $models 'gltf\*_v46_animations.json'); bytes = 3004283;  sha = 'f066657f19119c17e5d63de2a54ed902d8e442aa06eb6b2a50ea434df7465524' },
  @{ label = 'tex_wall_png'; pat = (Join-Path $models 'textures\*.png');              bytes = 475746;    sha = '0af653bf815a115d2c09d5aa54d6efe0897c0ed75fea0f3e0ff8c848272ebd66' },
  @{ label = 'tex_floor_jpg'; pat = (Join-Path $models 'textures\*.jpg');             bytes = 899841;    sha = '69e8d48d75a259d6a5ebcf0e886d02df5109208b21a11851c601f1db985205da' },
  @{ label = 'script_v46clean'; pat = (Join-Path $models 'scripts\export_v46_clean.py');     bytes = 2129;  sha = '800671574c65e6d21f4752998b917f8fee51b24c14a433f3b4f67b5a49098fab' },
  @{ label = 'script_v46clean_v2'; pat = (Join-Path $models 'scripts\export_v46_clean_v2.py'); bytes = 11562; sha = 'f742f7ba9e1a412ba259564ee82cd064910303fca990a21a72c024b0df8c56d7' },
  @{ label = 'script_export';   pat = (Join-Path $models 'scripts\export_v43_glb.py');       bytes = 11412; sha = '99f6d12341c7c7aa03f7a0ad456661e537fc03f77edc467c23a849ee4711f7c2' },
  @{ label = 'script_split';    pat = (Join-Path $models 'scripts\split_glb_animations.mjs'); bytes = 2383; sha = '11b76d67b131441afe70629947c0fc58dccdb3671cb83d736e967a6850f2bebd' },
  @{ label = 'script_s38bake';  pat = (Join-Path $models 'scripts\s38_bake_export.py');        bytes = 42835; sha = '26dc457a6a7dc202eb7ae7987b6210e4cbf081b4a3717d5639aaae280f9a106f' },
  @{ label = 'script_s37bake';  pat = (Join-Path $models 'scripts\s37_bake_export.py');        bytes = 12955; sha = 'e477ae0560a8647b891ea0a35ae872db5f26f64a054c4f8b55edf8fc950ef07f' },
  @{ label = 'script_s38render'; pat = (Join-Path $models 'scripts\s38_render_all.py');        bytes = 2891;  sha = '790c20cd10cba644144b4a21f73d5c400191206ceb2c3989f0092a9efec576fd' },
  @{ label = 'script_s38imgdiff'; pat = (Join-Path $models 'scripts\s38_imgdiff.py');          bytes = 1378;  sha = 'fa534492b71f5b8174c36e971668cfd583cd3702e9c74b080333621ea4e83d28' }
)
$resolved = @{}
foreach ($s in $specs) {
  $f = Resolve-One $s.pat
  if (-not $f) { Chk ($s.label + ' present') $false ('no single match for ' + $s.pat); continue }
  $resolved[$s.label] = $f
  $sz = (Get-Item -LiteralPath $f).Length
  Chk ($s.label + ' bytes')  ($sz -eq $s.bytes) ('got ' + $sz)
  $hd = Get-Sha $f
  Chk ($s.label + ' sha256') ($hd -eq $s.sha) ('got ' + $hd)
}

# ------------------------------------------------------------------ 2. GLB structure (node)
$glb = $resolved['glb_v46']
$mjs = Join-Path $models 'scripts\verify_glb_v46.mjs'
if ($glb -and (Test-Path -LiteralPath $mjs) -and (Test-Path -LiteralPath $Node)) {
  $tmp = Join-Path $env:TEMP ('v46_glb_stats_' + [guid]::NewGuid().ToString('N') + '.json')
  $p1 = Start-Process -FilePath $Node -ArgumentList ('"' + $mjs + '" "' + $glb + '"') -NoNewWindow -Wait -PassThru -RedirectStandardOutput $tmp -RedirectStandardError ($tmp + '.err')
  $txt = ''
  if (Test-Path -LiteralPath $tmp) { $txt = [IO.File]::ReadAllText($tmp, [Text.Encoding]::UTF8) }
  $j = $null
  try { if ($txt) { $j = $txt | ConvertFrom-Json } } catch { $j = $null }
  if ($j) {
    $exp = [ordered]@{ scenes = 1; nodes = 14356; meshes = 4117; prims = 4302; tris = 5209881; materials = 266; texturedMats = 103; noBaseColorNoTex = 3; images = 304; textures = 304; animations = 67 }
    foreach ($k in $exp.Keys) { Chk ('glb.' + $k) ([int64]$j.$k -eq [int64]$exp[$k]) ('got ' + $j.$k) }
    Chk 'glb.generator' ([string]$j.generator -eq 'Khronos glTF Blender I/O v5.2.40') ('got ' + $j.generator)
    $flags = [ordered]@{
      has_hall_roof = $true; has_hall_back = $true; has_hall_front = $true; has_floor_slab = $true;
      has_air_station = $false; has_tray_plate = $false; has_slat = $false;
      has_old_wall = $false; has_old_roof = $false; has_old_column = $false;
      has_workpiece_clip = $true
    }
    foreach ($k in $flags.Keys) { Chk ('glb.' + $k) ([bool]$j.$k -eq [bool]$flags[$k]) ('got ' + $j.$k) }
  } else { Chk 'glb.stats' $false ('node produced no json, err=' + $txt) }
  Remove-Item -LiteralPath $tmp, ($tmp + '.err') -Force -ErrorAction SilentlyContinue
} else {
  Write-Host 'SKIP  glb structure check (node.exe, verify_glb_v46.mjs or the glb is missing)'
}

# ------------------------------------------------------------------ 3. blend structure (headless blender)
$blend = $resolved['blend_v46']
if (-not $SkipBlend) {
  if ($blend -and (Test-Path -LiteralPath $Blender)) {
    $py = Join-Path $models 'scripts\verify_v46_blend.py'
    $out2 = Join-Path $env:TEMP ('v46_blend_stats_' + [guid]::NewGuid().ToString('N') + '.json')
    $env:PYTHONIOENCODING = 'utf-8'
    $env:PYTHONUTF8 = '1'
    $arg = '-b "' + $blend + '" --python-exit-code 1 --python "' + $py + '" -- "' + $out2 + '"'
    $p2 = Start-Process -FilePath $Blender -ArgumentList $arg -NoNewWindow -PassThru -RedirectStandardOutput ($out2 + '.log') -RedirectStandardError ($out2 + '.err')
    $t0 = Get-Date
    while (-not $p2.HasExited -and ((Get-Date) - $t0).TotalSeconds -lt 180) { Start-Sleep -Milliseconds 300 }
    if (-not $p2.HasExited) { try { $p2.Kill() } catch { } }
    $txt2 = ''
    if (Test-Path -LiteralPath $out2) { $txt2 = [IO.File]::ReadAllText($out2, [Text.Encoding]::UTF8) }
    $jb = $null
    try { if ($txt2) { $jb = $txt2 | ConvertFrom-Json } } catch { $jb = $null }
    if ($jb) {
      $expb = [ordered]@{ objects_in_scene = 15275; objects_all = 15533; meshes = 4289; materials = 335; collections = 40; scene_children = 29; actions = 148; frame_start = 1; frame_end = 3005; fps = 24; images = 10; images_packed = 8; hide_viewport = 83; hide_render = 209; cameras = 11; lights = 3; empty_objects = 3633 }
      foreach ($k in $expb.Keys) { Chk ('blend.' + $k) ([int64]$jb.$k -eq [int64]$expb[$k]) ('got ' + $jb.$k) }
      Chk 'blend.unit_scale' ([double]$jb.unit_scale -eq 1.0) ('got ' + $jb.unit_scale)
      Chk 'blend.blender' ([string]$jb.blender -eq '5.2.2 LTS') ('got ' + $jb.blender)
      foreach ($k in @('has_hall_roof', 'has_hall_back', 'has_hall_front', 'has_floor_slab', 'has_wall_mat', 'has_floor_mat', 'has_arm_mat_0')) {
        Chk ('blend.' + $k) ([bool]$jb.$k) ('got ' + $jb.$k)
      }
    } else { Chk 'blend.stats' $false 'blender produced no json' }
    Remove-Item -LiteralPath $out2, ($out2 + '.log'), ($out2 + '.err') -Force -ErrorAction SilentlyContinue
  } else {
    Write-Host 'SKIP  blend structure check (blender.exe or the blend is missing)'
  }
}

Write-Host ('SUMMARY pass={0} fail={1}' -f $script:pass, $script:fail)
if ($script:fail -gt 0) { exit 1 }
exit 0
