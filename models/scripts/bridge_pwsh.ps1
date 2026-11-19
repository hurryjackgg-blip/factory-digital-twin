# blender_bridge PowerShell client (no python/git/cmd on this box).
# Keep this file ASCII-only: PS 5.1 parses BOM-less .ps1 with the ANSI codepage,
# and CJK comments can break parsing.
# Usage:
#   & bridge_pwsh.ps1 ping
#   & bridge_pwsh.ps1 scene
#   & bridge_pwsh.ps1 code "print(len(bpy.data.objects))"
#   & bridge_pwsh.ps1 codefile C:\path\probe.py
param(
  [Parameter(Mandatory = $true, Position = 0)][string]$Cmd,
  [Parameter(Position = 1)][string]$Arg
)
$ErrorActionPreference = 'Stop'
$BridgeHostName = '127.0.0.1'
$BridgePort = 9876

function New-JsonString([string]$s) {
  $sb = New-Object System.Text.StringBuilder
  foreach ($ch in $s.ToCharArray()) {
    if ($ch -eq '"') { [void]$sb.Append('\"') }
    elseif ($ch -eq '\') { [void]$sb.Append('\\') }
    elseif ($ch -eq "`n") { [void]$sb.Append('\n') }
    elseif ($ch -eq "`r") { [void]$sb.Append('\r') }
    elseif ($ch -eq "`t") { [void]$sb.Append('\t') }
    elseif ([int]$ch -lt 32) { [void]$sb.Append(('\u{0:x4}' -f [int]$ch)) }
    else { [void]$sb.Append($ch) }
  }
  return $sb.ToString()
}

function Send-BridgeRaw([string]$json, [int]$timeoutMs = 1800000) {
  $client = New-Object System.Net.Sockets.TcpClient
  $client.Connect($BridgeHostName, $BridgePort)
  $stream = $client.GetStream()
  $stream.ReadTimeout = $timeoutMs
  $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
  $stream.Write($bytes, 0, $bytes.Length)
  $stream.Flush()
  $buf = New-Object System.IO.MemoryStream
  $chunk = New-Object byte[] 65536
  $deadline = (Get-Date).AddMilliseconds($timeoutMs)
  while ($true) {
    if ((Get-Date) -gt $deadline) { break }
    try { $n = $stream.Read($chunk, 0, $chunk.Length) } catch { break }
    if ($n -le 0) { break }
    $buf.Write($chunk, 0, $n)
    $text = [System.Text.Encoding]::UTF8.GetString($buf.ToArray())
    try { $null = $text | ConvertFrom-Json; break } catch { continue }
  }
  $client.Close()
  return [System.Text.Encoding]::UTF8.GetString($buf.ToArray())
}

if ($Cmd -eq 'ping') { return Send-BridgeRaw '{"type":"get_scene_info"}' 10000 }
if ($Cmd -eq 'scene') { return Send-BridgeRaw '{"type":"get_scene_info"}' }
if ($Cmd -eq 'code' -or $Cmd -eq 'codefile') {
  if ($Cmd -eq 'codefile') { $code = [System.IO.File]::ReadAllText($Arg, [System.Text.Encoding]::UTF8) }
  else { $code = $Arg }
  $json = '{"type":"execute_code","params":{"code":"' + (New-JsonString $code) + '"}}'
  return Send-BridgeRaw $json
}
return "unknown cmd $Cmd"
