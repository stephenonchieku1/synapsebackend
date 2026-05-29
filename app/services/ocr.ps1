param (
    [string]$ImagePath
)

try {
    # Resolve relative path to absolute path
    $AbsoluteImagePath = [System.IO.Path]::GetFullPath($ImagePath)

    # Load Windows Runtime types
    [void][Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
    [void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    [void][Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]

    # Open file async
    $FileTask = [Windows.Storage.StorageFile]::GetFileFromPathAsync($AbsoluteImagePath)
    while ($FileTask.Status -eq 'Started') { Start-Sleep -Milliseconds 10 }
    $StorageFile = $FileTask.GetResults()

    # Open stream async
    $StreamTask = $StorageFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)
    while ($StreamTask.Status -eq 'Started') { Start-Sleep -Milliseconds 10 }
    $Stream = $StreamTask.GetResults()

    # Decode bitmap async
    $DecoderTask = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($Stream)
    while ($DecoderTask.Status -eq 'Started') { Start-Sleep -Milliseconds 10 }
    $Decoder = $DecoderTask.GetResults()

    # Get software bitmap async
    $BitmapTask = $Decoder.GetSoftwareBitmapAsync()
    while ($BitmapTask.Status -eq 'Started') { Start-Sleep -Milliseconds 10 }
    $SoftwareBitmap = $BitmapTask.GetResults()

    # Initialize OCR engine
    $OcrEngine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $OcrEngine) {
        Write-Error "Could not create Windows OCR engine. Ensure an OCR language pack is installed in Windows settings."
        exit 1
    }

    # Recognize text async
    $OcrTask = $OcrEngine.RecognizeAsync($SoftwareBitmap)
    while ($OcrTask.Status -eq 'Started') { Start-Sleep -Milliseconds 10 }
    $OcrResult = $OcrTask.GetResults()

    # Print the lines of text
    foreach ($Line in $OcrResult.Lines) {
        Write-Output $Line.Text
    }
} catch {
    Write-Error $_.Exception.Message
    exit 1
}
