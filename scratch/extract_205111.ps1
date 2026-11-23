Add-Type -AssemblyName PresentationCore, WindowsBase, PresentationFramework

$videoPath = "C:\Users\ABHI\Videos\Screen Recordings\Screen Recording 2026-11-18 205111.mp4"
$outDir = "C:\Users\ABHI\.gemini\antigravity\brain\7937eded-b2ef-4b0e-8a33-46f1bfd894a9\scratch\frames_205111"

if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

$player = New-Object System.Windows.Media.MediaPlayer
$player.ScrubbingEnabled = $true
$uri = New-Object System.Uri($videoPath)
$player.Open($uri)

$waited = 0
while (-not $player.NaturalDuration.HasTimeSpan -and $waited -lt 200) {
    Start-Sleep -Milliseconds 100
    $waited++
}

if (-not $player.NaturalDuration.HasTimeSpan) {
    Write-Host "ERROR: Could not get duration"
    exit 1
}

$duration = $player.NaturalDuration.TimeSpan.TotalSeconds
$width = $player.NaturalVideoWidth
$height = $player.NaturalVideoHeight

Write-Host "DURATION: $duration seconds, RESOLUTION: ${width}x${height}"

$step = [Math]::Max(3, [int]($duration / 12))
$samplePoints = @()
for ($s = 2; $s -lt $duration; $s += $step) {
    $samplePoints += [int]$s
}
if ($samplePoints[-1] -lt [int]($duration - 2)) {
    $samplePoints += [int]($duration - 2)
}

Write-Host "Sample points: $($samplePoints -join ', ')"

foreach ($sec in $samplePoints) {
    $player.Position = [TimeSpan]::FromSeconds($sec)
    Start-Sleep -Milliseconds 600

    $visual = New-Object System.Windows.Media.DrawingVisual
    $dc = $visual.RenderOpen()
    $rect = New-Object System.Windows.Rect(0, 0, $width, $height)
    $dc.DrawVideo($player, $rect)
    $dc.Close()

    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap($width, $height, 96, 96, [System.Windows.Media.PixelFormats]::Pbgra32)
    $rtb.Render($visual)

    $encoder = New-Object System.Windows.Media.Imaging.JpegBitmapEncoder
    $encoder.QualityLevel = 85
    $frame = [System.Windows.Media.Imaging.BitmapFrame]::Create($rtb)
    $encoder.Frames.Add($frame)

    $outFile = Join-Path $outDir ("frame_{0:D3}s.jpg" -f [int]$sec)
    $fs = New-Object System.IO.FileStream($outFile, [System.IO.FileMode]::Create)
    $encoder.Save($fs)
    $fs.Close()
    Write-Host "Saved: $outFile"
}

$player.Close()
Write-Host "EXTRACTION COMPLETE"
