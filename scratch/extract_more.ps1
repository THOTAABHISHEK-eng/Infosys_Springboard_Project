Add-Type -AssemblyName PresentationCore, WindowsBase, PresentationFramework

$videoPath = "C:\Users\ABHI\Videos\Screen Recordings\Screen Recording 2026-11-17 225846.mp4"
$outDir = "C:\Users\ABHI\.gemini\antigravity\brain\7937eded-b2ef-4b0e-8a33-46f1bfd894a9\scratch\frames_new"

$player = New-Object System.Windows.Media.MediaPlayer
$player.ScrubbingEnabled = $true
$uri = New-Object System.Uri($videoPath)
$player.Open($uri)

$waited = 0
while (-not $player.NaturalDuration.HasTimeSpan -and $waited -lt 150) {
    Start-Sleep -Milliseconds 100
    $waited++
}

$width = $player.NaturalVideoWidth
$height = $player.NaturalVideoHeight

$moreSecs = @(82, 85, 95, 102, 135)

foreach ($sec in $moreSecs) {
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
    $encoder.QualityLevel = 90
    $frame = [System.Windows.Media.Imaging.BitmapFrame]::Create($rtb)
    $encoder.Frames.Add($frame)

    $outFile = Join-Path $outDir ("frame_{0:D3}s.jpg" -f $sec)
    $fs = [System.IO.File]::OpenWrite($outFile)
    $encoder.Save($fs)
    $fs.Close()
}

$player.Close()
Write-Host "DONE"
