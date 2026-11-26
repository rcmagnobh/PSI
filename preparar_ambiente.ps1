# -*- coding: utf-8 -*-
# PSI - Verificação e preparação automática do ambiente
#
# Chamado pelo iniciar.bat a cada inicialização. Garante, nesta ordem:
#   1. Python >= 3.10 instalado (instala automaticamente se faltar: winget -> instalador oficial python.org)
#   2. Ambiente virtual .venv íntegro (recria se estiver ausente ou quebrado)
#   3. pip disponível no .venv
#   4. Dependências do requirements.txt instaladas e atualizadas (reinstala se o arquivo mudar)
#
# Caminho rápido: se tudo já está ok, a verificação leva cerca de 1 segundo.
# Código de saída: 0 = ambiente pronto | 1 = falha (mensagem explicativa exibida)

$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'   # acelera Invoke-WebRequest no PowerShell 5.1

# ------------------------------------------------------------------ configuração
$Raiz            = $PSScriptRoot
$VersaoMinima    = [version]'3.10'
$WingetId        = 'Python.Python.3.13'
$VersaoFallback  = '3.13.1'                   # usada só se o winget não estiver disponível
$Venv            = Join-Path $Raiz '.venv'
$VenvPython      = Join-Path $Venv 'Scripts\python.exe'
$Requisitos      = Join-Path $Raiz 'requirements.txt'
$Marcador        = Join-Path $Venv 'requisitos.ok'   # hash do requirements.txt já instalado

# ------------------------------------------------------------------ utilitários
function Info($t)  { Write-Host "  $t" }
function Ok($t)    { Write-Host "  [OK] $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "  [..] $t" -ForegroundColor Yellow }
function Falha($t) {
    Write-Host ""
    Write-Host "  [ERRO] $t" -ForegroundColor Red
    Write-Host ""
    exit 1
}

function Atualizar-Path {
    # Recarrega o PATH do registro (instalações feitas agora não aparecem na sessão atual)
    $maquina = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $usuario = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$maquina;$usuario"
}

function Testar-Python([string]$exe, [string[]]$prefixo = @()) {
    # Executa o interpretador e devolve @{ Caminho; Versao } ou $null.
    # Ignora o atalho falso da Microsoft Store (WindowsApps), que abre a loja em vez de rodar o Python.
    if (-not $exe) { return $null }
    if ($exe -like '*\WindowsApps\*') { return $null }
    try {
        $args_ = $prefixo + @('-c', 'import sys;print(sys.executable);print("%d.%d.%d" % sys.version_info[:3])')
        $saida = & $exe @args_ 2>$null
        if ($LASTEXITCODE -ne 0 -or -not $saida -or $saida.Count -lt 2) { return $null }
        $caminho = "$($saida[0])".Trim()
        $versao  = [version]"$($saida[1])".Trim()
        if ($caminho -like '*\WindowsApps\*') { return $null }
        return @{ Caminho = $caminho; Versao = $versao }
    } catch {
        return $null
    }
}

function Localizar-Python {
    # Procura um Python >= versão mínima: launcher "py", PATH e pastas padrão de instalação.
    $candidatos = @()
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { $candidatos += ,@($py.Source, @('-3')) }
    foreach ($nome in 'python', 'python3') {
        Get-Command $nome -All -ErrorAction SilentlyContinue | ForEach-Object { $candidatos += ,@($_.Source, @()) }
    }
    $pastas = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python'),
        $env:ProgramFiles,
        ${env:ProgramFiles(x86)}
    ) | Where-Object { $_ -and (Test-Path $_) }
    foreach ($p in $pastas) {
        Get-ChildItem -Path $p -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue |
            ForEach-Object {
                $exe = Join-Path $_.FullName 'python.exe'
                if (Test-Path $exe) { $candidatos += ,@($exe, @()) }
            }
    }

    $melhor = $null
    foreach ($c in $candidatos) {
        $r = Testar-Python $c[0] $c[1]
        if ($r -and $r.Versao -ge $VersaoMinima -and (-not $melhor -or $r.Versao -gt $melhor.Versao)) {
            $melhor = $r
        }
    }
    return $melhor
}

function Instalar-Python {
    Aviso "Python $VersaoMinima ou superior não encontrado. Instalando automaticamente..."
    Info  "(necessário estar conectado à internet; pode levar alguns minutos)"

    # 1) winget - presente no Windows 10 (1809+) e 11
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        Info "Instalando via winget ($WingetId)..."
        & $winget.Source install --id $WingetId -e --scope user --silent `
            --accept-package-agreements --accept-source-agreements --disable-interactivity | Out-Host
        Atualizar-Path
        $r = Localizar-Python
        if ($r) { return $r }
        Aviso "winget não concluiu a instalação. Tentando o instalador oficial do python.org..."
    }

    # 2) Instalador oficial (instalação só para o usuário atual - não exige administrador)
    $arq = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'amd64' }
    $url = "https://www.python.org/ftp/python/$VersaoFallback/python-$VersaoFallback-$arq.exe"
    $instalador = Join-Path $env:TEMP "python-$VersaoFallback-$arq.exe"
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Info "Baixando $url"
        Invoke-WebRequest -Uri $url -OutFile $instalador -UseBasicParsing
    } catch {
        Falha ("Não foi possível baixar o Python. Verifique a conexão com a internet e tente de novo,`n" +
               "         ou instale manualmente em https://www.python.org/downloads/ marcando 'Add Python to PATH'.")
    }
    Info "Executando o instalador (modo silencioso)..."
    $proc = Start-Process -FilePath $instalador -Wait -PassThru -ArgumentList @(
        '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=1', 'Include_test=0', 'Include_doc=0'
    )
    Remove-Item $instalador -Force -ErrorAction SilentlyContinue
    if ($proc.ExitCode -ne 0) {
        Falha "O instalador do Python terminou com erro (código $($proc.ExitCode))."
    }
    Atualizar-Path
    $r = Localizar-Python
    if (-not $r) { Falha "O Python foi instalado, mas não foi localizado. Feche esta janela e abra o iniciar.bat novamente." }
    return $r
}

function Venv-Ok {
    if (-not (Test-Path $VenvPython)) { return $false }
    $r = Testar-Python $VenvPython
    return [bool]($r -and $r.Versao -ge $VersaoMinima)
}

function Hash-Requisitos {
    if (-not (Test-Path $Requisitos)) { Falha "Arquivo requirements.txt não encontrado em $Raiz." }
    return (Get-FileHash -Path $Requisitos -Algorithm SHA256).Hash
}

# ------------------------------------------------------------------ 1. caminho rápido
Set-Location $Raiz
$hashAtual = Hash-Requisitos
if ((Venv-Ok) -and (Test-Path $Marcador) -and ((Get-Content $Marcador -Raw).Trim() -eq $hashAtual)) {
    & $VenvPython -c "import flask" 2>$null
    if ($LASTEXITCODE -eq 0) { exit 0 }
}

Write-Host ""
Info "Verificando o ambiente do PSI..."

# ------------------------------------------------------------------ 2. Python
$python = Localizar-Python
if ($python) {
    Ok "Python $($python.Versao) encontrado ($($python.Caminho))"
} else {
    $python = Instalar-Python
    Ok "Python $($python.Versao) instalado ($($python.Caminho))"
}

# ------------------------------------------------------------------ 3. ambiente virtual
if (-not (Venv-Ok)) {
    if (Test-Path $Venv) {
        Aviso "Ambiente virtual (.venv) danificado ou de um Python removido. Recriando..."
        Remove-Item $Venv -Recurse -Force
    } else {
        Info "Criando ambiente virtual (.venv)..."
    }
    & $python.Caminho -m venv $Venv
    if ($LASTEXITCODE -ne 0 -or -not (Venv-Ok)) { Falha "Não foi possível criar o ambiente virtual em $Venv." }
    Ok "Ambiente virtual criado"
} else {
    Ok "Ambiente virtual ok"
}

# ------------------------------------------------------------------ 4. pip
& $VenvPython -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    Aviso "pip ausente no ambiente virtual. Restaurando..."
    & $VenvPython -m ensurepip --upgrade *> $null
    if ($LASTEXITCODE -ne 0) { Falha "Não foi possível instalar o pip no ambiente virtual." }
}

# ------------------------------------------------------------------ 5. dependências
Info "Instalando/atualizando dependências (requirements.txt)..."
& $VenvPython -m pip install --quiet --disable-pip-version-check --upgrade pip *> $null   # melhor esforço
& $VenvPython -m pip install --quiet --disable-pip-version-check -r $Requisitos
if ($LASTEXITCODE -ne 0) {
    Falha ("Falha ao instalar as dependências. Verifique a conexão com a internet e tente novamente.`n" +
           "         (A internet só é necessária na primeira execução ou quando o requirements.txt mudar.)")
}
& $VenvPython -c "import flask" 2>$null
if ($LASTEXITCODE -ne 0) { Falha "As dependências foram instaladas, mas o Flask não pôde ser carregado." }

Set-Content -Path $Marcador -Value $hashAtual -Encoding ASCII
Ok "Dependências instaladas"
Write-Host ""
exit 0
