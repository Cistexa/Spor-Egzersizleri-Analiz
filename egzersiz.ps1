Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$form = New-Object Windows.Forms.Form
$form.Text = 'Egzersiz Takibi'
$form.ClientSize = New-Object Drawing.Size(460,405)
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.StartPosition = 'CenterScreen'
$form.Font = New-Object Drawing.Font('Segoe UI',11)

$title = New-Object Windows.Forms.Label
$title.Text = 'Hangi egzersizi yapacaksın?'
$title.Font = New-Object Drawing.Font('Segoe UI',18)
$title.SetBounds(22,20,420,40)
$form.Controls.Add($title)

$note = New-Object Windows.Forms.Label
$note.Text = 'Omuz hareketleri için önden, diğerleri için yandan görün.'
$note.SetBounds(24,65,412,45)
$form.Controls.Add($note)

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$script:session = $null
$script:selected = ''
function Stop-Session {
    if ($null -ne $script:session) {
        if (!$script:session.HasExited) {
            $script:session.Kill()
            $script:session.WaitForExit()
        }
        $script:session.Dispose()
        $script:session = $null
    }
}

$choices = [ordered]@{'Şınav'='sinav'; 'Mekik'='mekik'; 'Dambıl curl'='curl'; 'Lateral raise'='lateral'; 'Shoulder press'='press'}
 = 24
$row = 0
foreach ($label in $choices.Keys) {
    $button = New-Object Windows.Forms.Button
    $button.Text = $label
    $button.Tag = $choices[$label]
    $button.SetBounds($x,(110+55*$row),130,48)
    $button.Add_Click({
        param($sender,$eventArgs)
        if ($script:session -and !$script:session.HasExited -and $script:selected -eq $sender.Text) { return }
        Stop-Session
        try {
            $script:selected = $sender.Text
            $script:session = Start-Process -FilePath $python -ArgumentList @('kamera.py',$sender.Tag) -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -ErrorAction Stop
            $status.Text = "$script:selected seçildi. Kamera penceresi açılıyor."
            $stop.Enabled = $true
        } catch {
            $status.Text = 'Uygulama başlatılamadı. Python kurulumunu ve .venv klasörünü kontrol et.'
            $stop.Enabled = $false
        }
    })
    $form.Controls.Add($button)
    $x += 140
    if ($x -gt 340) { $x = 24; $row++ }
}
$video = New-Object Windows.Forms.Button
$video.Text = 'Video seç ve hareketi tahmin et'
$video.SetBounds(24,230,410,46)
$video.Add_Click({
    $picker = New-Object Windows.Forms.OpenFileDialog
    $picker.Filter = 'Video dosyaları|*.mp4;*.mov;*.avi;*.mkv;*.wmv;*.m4v|Tüm dosyalar|*.*'
    try {
        if ($picker.ShowDialog() -ne 'OK') { return }
        Stop-Session
        $script:selected = 'Video'
        $arguments = 'kamera.py auto --video "' + $picker.FileName + '"'
        $script:session = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -ErrorAction Stop
        $status.Text = 'Video analiz ediliyor. Tahminden sonra değerlendirme penceresi açılır.'
        $stop.Enabled = $true
    } catch {
        $status.Text = 'Video analizi başlatılamadı.'
    } finally {
        $picker.Dispose()
    }
})
$form.Controls.Add($video)
$status = New-Object Windows.Forms.Label
$status.SetBounds(24,292,412,56)
$form.Controls.Add($status)
$stop = New-Object Windows.Forms.Button
$stop.Text = 'Oturumu kapat'
$stop.Enabled = $false
$stop.SetBounds(24,355,165,36)
$stop.Add_Click({ Stop-Session; $stop.Enabled = $false; $status.Text = 'Kamera kapalı. Bir hareket seçebilirsin.' })
$form.Controls.Add($stop)
$timer = New-Object Windows.Forms.Timer
$timer.Interval = 500
$timer.Add_Tick({
    if ($script:session -and $script:session.HasExited) {
        $status.Text = if ($script:session.ExitCode -eq 0) { 'Oturum bitti. Bir hareket seçebilirsin.' } else { 'Oturum açılamadı. Kamera bağlantısını veya video dosyasını kontrol et.' }
        Stop-Session
        $stop.Enabled = $false
    } elseif ($script:selected -ne 'Video' -and $script:session -and $script:session.MainWindowHandle -ne 0) {
        $status.Text = "$script:selected takibi açık. Başka bir harekete geçmek için yukarıdan seç."
    }
})
$form.Add_FormClosed({ $timer.Stop(); Stop-Session })
$timer.Start()
[void]$form.ShowDialog()

