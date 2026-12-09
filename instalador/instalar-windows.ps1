# Instalador do Cipher Edits (Windows 10/11). Pode rodar de novo: continua de onde parou.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Pacote = Split-Path -Parent $PSScriptRoot
$Kit    = Join-Path $env:USERPROFILE ".cipher-edits"
$Pasta  = if ($env:KIT_EDICAO_PASTA) { $env:KIT_EDICAO_PASTA } else { Join-Path ([Environment]::GetFolderPath("Desktop")) "Cipher Edits" }
$Log    = Join-Path $env:USERPROFILE "cipher-edits-instalacao.log"
$ModeloUrl = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"
$Utf8 = New-Object System.Text.UTF8Encoding($false)

function Passo($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan; Add-Content $Log "$(Get-Date -f HH:mm:ss) $t" }
function Falha($t) { Write-Host ""; Write-Host "ERRO: $t" -ForegroundColor Red; Write-Host "Detalhes em: $Log"; Add-Content $Log "ERRO: $t"; Read-Host "Aperte Enter para fechar"; exit 1 }
function Baixa($url, $dest) {
  for ($i = 1; $i -le 3; $i++) {
    try { Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing; return } catch { Add-Content $Log $_; Start-Sleep 3 }
  }
  Falha "nao consegui baixar $url (confira a internet)"
}
function ParaBash($p) { $p = $p -replace '\\', '/'; return "/" + $p.Substring(0,1).ToLower() + $p.Substring(2) }

Set-Content $Log "Cipher Edits - instalacao"
Write-Host "Cipher Edits - instalacao" -ForegroundColor Green
Write-Host "Leva de 5 a 15 minutos. Deixe o computador ligado na tomada."

Passo "1/7 Conferindo o computador"
if (-not [Environment]::Is64BitOperatingSystem) { Falha "precisa de Windows 64 bits" }
try { $null = Invoke-WebRequest -Uri "https://github.com" -Method Head -TimeoutSec 15 -UseBasicParsing } catch { Falha "sem internet" }
$livre = [math]::Floor((Get-PSDrive ($env:USERPROFILE.Substring(0,1))).Free / 1GB)
if ($livre -lt 3) { Falha "precisa de pelo menos 3 GB livres (tem $livre GB)" }
New-Item -ItemType Directory -Force -Path "$Kit\modelos" | Out-Null

Passo "2/7 Conferindo o Git (o Claude precisa dele no Windows)"
if (-not (Get-Command git -ErrorAction SilentlyContinue) -and -not (Test-Path "C:\Program Files\Git\bin\bash.exe")) {
  if (Get-Command winget -ErrorAction SilentlyContinue) {
    winget install --id Git.Git -e --silent --accept-package-agreements --accept-source-agreements | Out-File -Append $Log
  } else { Falha "instale o Git em https://git-scm.com/download/win e rode este instalador de novo" }
}

Passo "3/7 Baixando o gerenciador de programas"
$MM = "$Kit\micromamba.exe"
if (-not (Test-Path $MM)) { Baixa "https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-win-64" $MM }

Passo "4/7 Instalando ffmpeg, reconhecimento de voz e Python (a parte mais demorada)"
if (-not (Test-Path "$Kit\env\Library\bin\whisper-cli.exe") -or -not (Test-Path "$Kit\env\Library\bin\ffmpeg.exe")) {
  $env:MAMBA_ROOT_PREFIX = "$Kit\mamba"
  & $MM create -y -p "$Kit\env" -c conda-forge python=3.12 ffmpeg whisper.cpp yt-dlp *>> $Log
  if ($LASTEXITCODE -ne 0) { Falha "nao consegui instalar os programas" }
}

Passo "5/7 Baixando o modelo de transcricao (~470 MB)"
$Mod = "$Kit\modelos\ggml-small.bin"
if (-not (Test-Path $Mod) -or (Get-Item $Mod).Length -lt 400000000) {
  Baixa $ModeloUrl "$Mod.tmp"; Move-Item -Force "$Mod.tmp" $Mod
}

Passo "6/7 Instalando o motor de edicao e a skill no Claude"
if (Test-Path "$Kit\motor") { Remove-Item -Recurse -Force "$Kit\motor" }
Copy-Item -Recurse "$Pacote\motor" "$Kit\motor"
if (Test-Path "$Pacote\VERSAO") { Copy-Item -Force "$Pacote\VERSAO" "$Kit\VERSAO" }
$KitB = ParaBash $Kit; $PastaB = ParaBash $Pasta
# comando "kit" para o terminal do Claude (Git Bash) e para o cmd
[IO.File]::WriteAllText("$Kit\kit", "#!/bin/bash`nexport KIT_EDICAO_PASTA=`"$PastaB`"`nexport PYTHONUTF8=1`nexec `"$KitB/env/python.exe`" `"$KitB/motor/kit.py`" `"`$@`"`n", $Utf8)
[IO.File]::WriteAllText("$Kit\kit.cmd", "@echo off`r`nset KIT_EDICAO_PASTA=$Pasta`r`nset PYTHONUTF8=1`r`n`"$Kit\env\python.exe`" `"$Kit\motor\kit.py`" %*`r`n", $Utf8)
$Skills = Join-Path $env:USERPROFILE ".claude\skills"
New-Item -ItemType Directory -Force -Path $Skills | Out-Null
foreach ($v in "editar","cipher-edits") { if (Test-Path "$Skills\$v") { Remove-Item -Recurse -Force "$Skills\$v" } }
Copy-Item -Recurse "$Pacote\skills\cipher-edits" "$Skills\cipher-edits"
$sk = [IO.File]::ReadAllText("$Skills\cipher-edits\SKILL.md", $Utf8)
$sk = $sk.Replace("__PASTA__", (ParaBash $Pasta)).Replace("__KIT__", "$(ParaBash $Kit)/kit").Replace("__FFMPEG__", "$(ParaBash $Kit)/env/Library/bin/ffmpeg.exe")
[IO.File]::WriteAllText("$Skills\cipher-edits\SKILL.md", $sk, $Utf8)
& "$Kit\env\python.exe" "$Kit\motor\permissoes.py" "$(ParaBash $Kit)/kit" "$(ParaBash $Kit)/env/Library/bin/ffmpeg.exe" "$(ParaBash $Kit)/env/Library/bin/ffprobe.exe" "$Pasta" *>> $Log
if ($LASTEXITCODE -ne 0) { Falha "nao consegui liberar as permissoes no Claude" }

foreach ($p in "1 - Meus videos", "2 - Referencias", "3 - Prontos", "_trabalho", ".claude") { New-Item -ItemType Directory -Force -Path "$Pasta\$p" | Out-Null }
if (-not (Test-Path "$Pasta\CLAUDE.md")) {
  $md = [IO.File]::ReadAllText("$Pacote\instalador\CLAUDE.modelo.md", $Utf8)
  $md = $md.Replace("__KIT__", "$KitB/kit").Replace("__FFMPEG__", "$KitB/env/Library/bin/ffmpeg.exe")
  [IO.File]::WriteAllText("$Pasta\CLAUDE.md", $md, $Utf8)
}
$KitW = $Kit -replace '\\', '/'
$json = @"
{
  "permissions": {
    "defaultMode": "acceptEdits",
    "allow": [
      "Bash($KitB/kit:*)",
      "Bash($KitW/kit:*)",
      "Bash($KitB/env/Library/bin/ffmpeg.exe:*)",
      "Bash($KitB/env/Library/bin/ffprobe.exe:*)",
      "Bash(ls:*)"
    ]
  }
}
"@
[IO.File]::WriteAllText("$Pasta\.claude\settings.json", $json, $Utf8)

Passo "7/7 Testando"
$ff = "$Kit\env\Library\bin\ffmpeg.exe"
& $ff -v error -y -f lavfi -i "testsrc2=s=1080x1920:d=3" -f lavfi -i "sine=f=440:d=3" -shortest -c:v libx264 -c:a aac "$Kit\teste.mp4" *>> $Log
if ($LASTEXITCODE -ne 0) { Falha "o ffmpeg nao funcionou" }
& "$Kit\kit.cmd" info "$Kit\teste.mp4" *>> $Log
if ($LASTEXITCODE -ne 0) { Falha "o motor de edicao nao funcionou" }
Remove-Item -Force "$Kit\teste.mp4"

Write-Host ""
Write-Host "PRONTO!" -ForegroundColor Green
Add-Content $Log "PRONTO!"
Write-Host "Agora:"
Write-Host "  1. Coloque seu video na pasta '1 - Meus videos' (vai abrir agora)."
Write-Host "  2. Abra o app do Claude, aba Code (qualquer pasta serve)."
Write-Host "  3. Escreva ou fale: edita no Cipher Edits"
Start-Process explorer.exe $Pasta
Read-Host "Aperte Enter para fechar"
