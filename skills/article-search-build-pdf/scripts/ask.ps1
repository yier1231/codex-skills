$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
function LabelText([string]$s) { [regex]::Unescape($s) }
function NewPanel([int]$height) {
    $w = New-Object Windows.Forms.Form
    $w.Text = LabelText '\u6587\u732e\u68c0\u7d22'
    $w.Font = [Drawing.Font]::new('Microsoft YaHei UI',10)
    $w.ClientSize = [Drawing.Size]::new(560,$height)
    $w.StartPosition = 'CenterScreen'
    $w.FormBorderStyle = 'FixedDialog'
    $w.MaximizeBox = $false
    $w.AutoScaleMode = 'Dpi'
    return $w
}
function AddField($parent,$kind,$caption,$x,$y,$width,$height) {
    $c = New-Object "System.Windows.Forms.$kind"
    $c.Text = LabelText $caption
    $c.SetBounds($x,$y,$width,$height)
    $parent.Controls.Add($c)
    return $c
}
$pick = NewPanel 145
$null = AddField $pick Label '\u8bf7\u9009\u62e9\u68c0\u7d22\u65b9\u5f0f' 22 18 500 30
$a = AddField $pick Button '\u6309\u4f5c\u8005\u59d3\u540d' 22 60 245 52
$k = AddField $pick Button '\u6309\u5173\u952e\u8bcd' 290 60 245 52
$a.DialogResult = 'Yes'
$k.DialogResult = 'No'
try { $choice = $pick.ShowDialog() } finally { $pick.Dispose() }
if ($choice -eq 'Yes') {
    $mode = 'author'
    $title = '\u4f5c\u8005\u59d3\u540d\uff08\u897f\u6587\u59d3\u540d\u6309\u540d\u5728\u524d\u3001\u59d3\u5728\u540e\u586b\u5199\uff09'
    $example = '\u4f8b\u5982 Paolo Raiteri, Julian D. Gale'
    $allText = '\u5168\u90e8\u6ee1\u8db3 AND\uff08\u5171\u540c\u7f72\u540d\uff09'
    $anyText = '\u4efb\u4e00\u6ee1\u8db3 OR\uff08\u4efb\u4e00\u4f5c\u8005\u7f72\u540d\uff09'
} elseif ($choice -eq 'No') {
    $mode = 'keyword'
    $title = '\u5173\u952e\u8bcd\uff08\u4e2d\u6587\u6216\u82f1\u6587\uff09'
    $example = '\u4f8b\u5982 \u78b3\u9178\u9499\u3001\u9884\u6210\u6838\u56e2\u7c07\u3001\u5206\u5b50\u52a8\u529b\u5b66'
    $allText = '\u5168\u90e8\u6ee1\u8db3 AND\uff08\u6240\u6709\u5173\u952e\u8bcd\uff09'
    $anyText = '\u4efb\u4e00\u6ee1\u8db3 OR\uff08\u81f3\u5c11\u4e00\u4e2a\u5173\u952e\u8bcd\uff09'
} else { '{"cancelled":true}'; return }
$form = NewPanel 365
$null = AddField $form Label $title 20 16 520 26
$inputBox = AddField $form TextBox '' 20 44 520 30
$null = AddField $form Label '\u591a\u9879\u7528\u9017\u53f7\uff08\uff0c\u6216 ,\uff09\u6216\u987f\u53f7\uff08\u3001\uff09\u9694\u5f00' 20 80 520 25
$null = AddField $form Label $example 20 105 520 26
$all = AddField $form RadioButton $allText 20 143 250 30
$any = AddField $form RadioButton $anyText 270 143 285 30
$all.Checked = $true
$null = AddField $form Label '\u76ee\u6807\u603b\u7bc7\u6570\uff08\u4f8b\u5982 30\uff09' 20 198 240 28
$null = AddField $form Label '\u8d77\u59cb\u5e74\u4efd\uff08\u4f8b\u5982 2008\uff09' 288 198 245 28
$countBox = AddField $form TextBox '' 20 229 240 30
$yearBox = AddField $form TextBox '' 288 229 250 30
$ok = AddField $form Button '\u5f00\u59cb\u68c0\u7d22' 290 296 120 42
$cancel = AddField $form Button '\u53d6\u6d88' 425 296 112 42
$cancel.DialogResult = 'Cancel'
$form.AcceptButton = $ok
$form.CancelButton = $cancel
$ok.Add_Click({
    $raw = $inputBox.Text.Trim()
    $items = @($raw -split '[,\uFF0C\u3001]' | ForEach-Object { $_.Trim() } | Where-Object { $_ } | Select-Object -Unique)
    $n = $countBox.Text.Trim()
    $year = $yearBox.Text.Trim()
    if (!$items.Count -or $raw -match '^x+$' -or $n -notmatch '^[1-9][0-9]*$' -or $year -notmatch '^[1-9][0-9]{3}$' -or [int]$year -gt (Get-Date).Year) {
        [void][Windows.Forms.MessageBox]::Show($form,(LabelText '\u8bf7\u8f93\u5165\u6709\u6548\u68c0\u7d22\u5185\u5bb9\u3001\u6b63\u6574\u6570\u7bc7\u6570\u53ca\u4e0d\u665a\u4e8e\u4eca\u5e74\u7684\u56db\u4f4d\u5e74\u4efd\u3002'))
        return
    }
    $logic = if ($any.Checked) { 'OR' } else { 'AND' }
    $form.Tag = @{mode=$mode; items=$items; raw=$raw; logic=$logic; count=$n; start_year=[int]$year}
    $form.DialogResult = 'OK'
})
try {
    if ($form.ShowDialog() -eq 'OK') { $form.Tag | ConvertTo-Json -Compress }
    else { '{"cancelled":true}' }
} finally { $form.Dispose() }
