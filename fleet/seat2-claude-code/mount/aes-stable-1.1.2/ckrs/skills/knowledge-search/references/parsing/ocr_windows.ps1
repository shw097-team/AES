$ErrorActionPreference = 'Stop'
try {
  Add-Type -AssemblyName System.Drawing
  Add-Type -AssemblyName System.Runtime.WindowsRuntime

  $imagePath = $env:CKRS_OCR_IMAGE
  if (-not $imagePath -or -not (Test-Path -LiteralPath $imagePath)) {
    throw "missing OCR image"
  }
  $bmp = New-Object System.Drawing.Bitmap($imagePath)
  $mem = New-Object System.IO.MemoryStream
  $bmp.Save($mem, [System.Drawing.Imaging.ImageFormat]::Png)
  $bytes = $mem.ToArray()
  $bmp.Dispose()
  $mem.Dispose()

  [void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
  [void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
  [void][Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Foundation,ContentType=WindowsRuntime]

  $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
      $_.Name -eq 'AsTask' -and
      $_.GetParameters().Count -eq 1 -and
      $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]
  function AwaitOp($op, $type) {
    $task = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))
    if (-not $task.Wait(20000)) { throw 'ocr timeout' }
    $task.Result
  }

  $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  $netStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($stream)
  $netStream.Write($bytes, 0, $bytes.Length)
  $netStream.Flush()
  $stream.Seek(0)
  $decoder = AwaitOp ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bitmap = AwaitOp ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  if ($null -eq $engine) { throw 'no OCR recognizer language' }
  $result = AwaitOp ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
  $lines = @()
  foreach ($line in $result.Lines) {
    $words = @()
    foreach ($w in $line.Words) {
      $words += [ordered]@{
        text = $w.Text
        bbox = @([double]$w.BoundingRect.X, [double]$w.BoundingRect.Y,
                 [double]$w.BoundingRect.Width, [double]$w.BoundingRect.Height)
      }
    }
    $lines += [ordered]@{ text = $line.Text; words = $words }
  }
  $payload = [ordered]@{
    ok = $true
    engine = 'Windows.Media.Ocr'
    language = $engine.RecognizerLanguage.LanguageTag
    text = $result.Text
    lines = $lines
  }
  $json = ($payload | ConvertTo-Json -Depth 8 -Compress)
  [Console]::Out.WriteLine($json)
} catch {
  $payload = [ordered]@{ ok = $false; error = $_.Exception.Message }
  [Console]::Out.WriteLine(($payload | ConvertTo-Json -Compress))
  exit 1
}
