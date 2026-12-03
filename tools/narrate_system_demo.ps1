$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$demoOut = Join-Path $PSScriptRoot '../artifacts/system-demo'
$demoLines = Get-Content -LiteralPath (Join-Path $demoOut 'narration.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$demoNarrationDir = Join-Path $demoOut 'voice'
New-Item -ItemType Directory -Path $demoNarrationDir -Force | Out-Null
$demoVoice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$demoVoice.SelectVoice('Microsoft Huihui Desktop')
$demoVoice.Rate = 1
$demoVoice.Volume = 100
foreach ($demoItem in $demoLines.PSObject.Properties) {
    $demoAudio = [IO.Path]::GetFullPath((Join-Path $demoNarrationDir ($demoItem.Name + '.wav')))
    $demoVoice.SetOutputToWaveFile($demoAudio)
    $demoVoice.Speak([string]$demoItem.Value)
    $demoVoice.SetOutputToNull()
    Write-Output ('NARRATED ' + $demoItem.Name)
}
$demoVoice.Dispose()
$demoPython = 'D:/software/anaconda3/python.exe'
if (-not (Test-Path -LiteralPath $demoPython)) {
    throw 'Python was not found at D:/software/anaconda3/python.exe. Please confirm its installed location.'
}
& $demoPython (Join-Path $PSScriptRoot 'mix_system_narration.py')
if ($LASTEXITCODE -ne 0) { throw 'Narration mixing failed. Please keep the error details shown above.' }
