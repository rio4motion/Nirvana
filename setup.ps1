$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        & uv python install 3.12
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 installation failed.' }
        & uv venv --python 3.12 .venv
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv .venv
    } else {
        throw 'Install Python 3.12 from https://www.python.org/downloads/windows/ and run setup again.'
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python 3.12 environment.' }
}
& .\.venv\Scripts\python.exe -m ensurepip --upgrade | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare pip.' }
& .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -e .
if ($LASTEXITCODE -ne 0) { throw 'Nirvana installation failed.' }
& .\.venv\Scripts\nirvana.exe --version
Write-Host 'Ready. Run: .\nirvana.cmd build examples\demo.nir --target luau'
