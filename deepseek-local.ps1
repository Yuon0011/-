param([switch]$Evaluate,[switch]$Replace,[switch]$Check)
$ErrorActionPreference = 'Stop'
$file = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'ShixingAI\deepseek.dpapi'
$python = if ($env:SHIXING_PYTHON) {$env:SHIXING_PYTHON} else {'python'}
Set-Location -LiteralPath $PSScriptRoot
if ($Check) {
    $sample = Read-Host -AsSecureString -Prompt 'Test value'
    $encrypted = ConvertFrom-SecureString $sample
    $restored = ConvertTo-SecureString $encrypted
    if ($restored.Length -ne $sample.Length) {throw 'Check failed'}
    exit 0
}
$old = $env:DEEPSEEK_API_KEY
try {
    if ($Replace -or !$old) {
        if (!$Replace -and (Test-Path -LiteralPath $file)) {
            $secret = ConvertTo-SecureString (Get-Content -LiteralPath $file -Raw)
        } else {
            $secret = Read-Host -Prompt 'New DeepSeek API key (hidden, saved for this Windows account)' -AsSecureString
            $save = $true
        }
        $env:DEEPSEEK_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    }
    if ($env:DEEPSEEK_API_KEY -notmatch '^sk-[a-zA-Z0-9_-]{12,}$') {throw 'Invalid key format. Run with -Replace.'}
    $env:DEEPSEEK_CHAT_URL = 'https://api.deepseek.com/chat/completions'
    $env:DEEPSEEK_MODEL = 'deepseek-flash'
    if ($save) {
        $null = New-Item -Type Directory -Force -Path (Split-Path $file)
        [IO.File]::WriteAllText($file,(ConvertFrom-SecureString $secret))
    }
    if ($Evaluate) {
        & $python -B -m shixing_ai.deepseek_report
    } else {
        & $python -B -c "from shixing_algorithms.mvp_server import create_server; import webbrowser; s=create_server(port=0); url='http://127.0.0.1:%d/platform/guide.html'%s.server_port; print(url,flush=True); webbrowser.open(url); s.serve_forever()"
    }
} finally {
    $env:DEEPSEEK_API_KEY = $old
}
