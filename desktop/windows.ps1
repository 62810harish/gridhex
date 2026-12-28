# Desktop helpers. No speech recognition runs until the user clicks the mic.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new()
if ($env:GRIDHEX_TASK -eq 'voice') {
    Add-Type -AssemblyName System.Speech
    $available = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
    if ($available.Count -eq 0) { throw 'Install Windows speech recognition for your language first.' }
    $recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::new($available[0])
    try {
        $recognizer.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
        $recognizer.SetInputToDefaultAudioDevice()
        $result = $recognizer.Recognize([TimeSpan]::FromSeconds(8))
        if ($null -eq $result) { throw 'No speech detected. Check the default microphone or type your request.' }
        Write-Output $result.Text
    } finally { $recognizer.Dispose() }
} elseif ($env:GRIDHEX_TASK -eq 'ocr') {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
    $null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
    $null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    $null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
    $converter = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and
        $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
    } | Select-Object -First 1
    function Wait-GridHexResult($Operation, [Type]$OutputType) {
        $task = $converter.MakeGenericMethod($OutputType).Invoke($null, @($Operation))
        $task.GetAwaiter().GetResult()
    }
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $engine) { throw 'Install a Windows OCR language pack first.' }
    $item = Wait-GridHexResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:GRIDHEX_IMAGE)) ([Windows.Storage.StorageFile])
    $stream = Wait-GridHexResult ($item.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Wait-GridHexResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $image = Wait-GridHexResult ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $result = Wait-GridHexResult ($engine.RecognizeAsync($image)) ([Windows.Media.Ocr.OcrResult])
            foreach ($line in $result.Lines) { Write-Output $line.Text }
        } finally { $image.Dispose() }
    } finally { $stream.Dispose() }
} else { throw 'Unknown GridHex utility.' }
