$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
function Decode-Label([string]$value) { [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($value)) }
$form = New-Object Windows.Forms.Form
$form.Text = Decode-Label '5LiJ5bqT5Y+M6K+t5paH54yu5rGH57yW'
$form.ClientSize = [Drawing.Size]::new(470,290)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.Font = [Drawing.Font]::new('Microsoft YaHei UI',10)
$form.AutoScaleMode = 'Font'
$fields = @()
$labels = @((Decode-Label '5qOA57Si5Li76aKY5oiW5YWz6ZSu6K+N'),(Decode-Label '55uu5qCH56+H5pWw77yI5q2j5pW05pWw77yJ'),(Decode-Label '6LW35aeL5bm05Lu977yI5Zub5L2N5pWw5a2X77yJ'))
for ($i=0; $i -lt 3; $i++) {
    $label = New-Object Windows.Forms.Label
    $label.Text = $labels[$i]
    $label.SetBounds(20,(12+70*$i),430,24)
    $box = New-Object Windows.Forms.TextBox
    $box.SetBounds(20,(38+70*$i),430,28)
    $form.Controls.AddRange(@($label,$box))
    $fields += $box
}
$ok = New-Object Windows.Forms.Button
$ok.Text = Decode-Label '5byA5aeL5qOA57Si'
$ok.SetBounds(230,230,105,36)
$cancel = New-Object Windows.Forms.Button
$cancel.Text = Decode-Label '5Y+W5raI'
$cancel.SetBounds(345,230,105,36)
$cancel.DialogResult = 'Cancel'
$form.Controls.AddRange(@($ok,$cancel))
$form.AcceptButton = $ok
$form.CancelButton = $cancel
$ok.Add_Click({
    $topic = $fields[0].Text.Trim()
    $n = $fields[1].Text.Trim()
    $year = $fields[2].Text.Trim()
    if (!$topic -or $topic -match '^x+$' -or $n -notmatch '^[1-9][0-9]*$' -or $year -notmatch '^[1-9][0-9]{3}$' -or [int]$year -gt (Get-Date).Year) {
        [void][Windows.Forms.MessageBox]::Show($form,(Decode-Label '6K+35aGr5YaZ5Li76aKY44CB5q2j5pW05pWw56+H5pWw5ZKM5LiN5pma5LqO5LuK5bm055qE5Zub5L2N5bm05Lu944CC'))
        return
    }
    $form.Tag = @{topic=$topic; count=$n; start_year=[int]$year}
    $form.DialogResult = 'OK'
})
try {
    if ($form.ShowDialog() -eq 'OK') { $form.Tag | ConvertTo-Json -Compress }
    else { '{"cancelled":true}' }
} finally { $form.Dispose() }
