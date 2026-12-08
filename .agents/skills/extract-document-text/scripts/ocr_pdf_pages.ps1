$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$pdfPath = $env:HUMANIZER9000_OCR_PDF
$pageNumbers = $env:HUMANIZER9000_OCR_PAGES -split ','
$language = $env:HUMANIZER9000_OCR_LANGUAGE

$storageFileType = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$pdfDocumentType = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$decoderType = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$bitmapType = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$ocrResultType = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType = WindowsRuntime]
$ocrEngineType = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]

$taskMethods = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1
}
$asTask = $taskMethods | Where-Object {
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
$asAction = $taskMethods | Where-Object {
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
} | Select-Object -First 1

function Receive-WinRtResult($Operation, [type]$ResultType) {
    $task = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    $task.GetAwaiter().GetResult()
}

$ocrEngine = if ($Language) {
    $languageTag = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]::new($Language)
    $ocrEngineType::TryCreateFromLanguage($languageTag)
} else {
    $ocrEngineType::TryCreateFromUserProfileLanguages()
}
if ($null -eq $ocrEngine) {
    throw 'Windows OCR could not open a recognizer for the selected language.'
}

$file = Receive-WinRtResult ($storageFileType::GetFileFromPathAsync($PdfPath)) $storageFileType
$pdf = Receive-WinRtResult ($pdfDocumentType::LoadFromFileAsync($file)) $pdfDocumentType
$recognizedPages = @{}

foreach ($number in $pageNumbers) {
    $page = $pdf.GetPage(([int]$number - 1))
    $stream = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]::new()
    $bitmap = $null
    try {
        $options = [Windows.Data.Pdf.PdfPageRenderOptions, Windows.Data.Pdf, ContentType = WindowsRuntime]::new()
        $longSide = [Math]::Max($page.Size.Width, $page.Size.Height)
        $scale = [Math]::Min(2.5, $ocrEngineType::MaxImageDimension / $longSide)
        $options.DestinationWidth = [uint32][Math]::Max(1, [Math]::Floor($page.Size.Width * $scale))
        $options.DestinationHeight = [uint32][Math]::Max(1, [Math]::Floor($page.Size.Height * $scale))
        $render = $page.RenderToStreamAsync($stream, $options)
        [void]$asAction.Invoke($null, @($render)).GetAwaiter().GetResult()
        $stream.Seek(0)
        $decoder = Receive-WinRtResult ($decoderType::CreateAsync($stream)) $decoderType
        $bitmap = Receive-WinRtResult ($decoder.GetSoftwareBitmapAsync()) $bitmapType
        $result = Receive-WinRtResult ($ocrEngine.RecognizeAsync($bitmap)) $ocrResultType
        $recognizedPages[$number] = ($result.Lines | ForEach-Object { $_.Text }) -join [Environment]::NewLine
    } finally {
        if ($null -ne $bitmap) { $bitmap.Dispose() }
        $stream.Dispose()
        $page.Dispose()
    }
}

ConvertTo-Json -InputObject $recognizedPages -Compress
