$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$featureNames = @('PETFINDER_PROFILE_READ_ENABLED', 'PETFINDER_PROFILE_WRITE_ENABLED', 'PETFINDER_QUIZ_ENABLED', 'PETFINDER_QUIZ_READ_ENABLED', 'PETFINDER_CATALOG_ENABLED', 'PETFINDER_ADOPTIONS_ENABLED', 'PETFINDER_COMMUNICATION_ENABLED', 'PETFINDER_PET_MANAGEMENT_ENABLED', 'PETFINDER_ORGANIZATIONS_ENABLED', 'PETFINDER_DASHBOARD_ENABLED', 'PETFINDER_ORGANIZATION_WRITE_ENABLED', 'PETFINDER_PET_MANAGEMENT_READ_ENABLED', 'PETFINDER_ORGANIZATION_READ_ENABLED', 'PETFINDER_DISCOVERY_ADVANCED_ENABLED')
$previousFeatures = @{}
$restoredNames = $featureNames + @('XANO_API_BASE_URL', 'XANO_PETS_API_BASE_URL', 'XANO_ORGANIZATIONS_API_BASE_URL', 'XANO_QUIZ_API_BASE_URL')
foreach ($featureName in $restoredNames) {
    $previousFeatures[$featureName] = [Environment]::GetEnvironmentVariable($featureName, 'Process')
}
Push-Location -LiteralPath $projectRoot
try {
    foreach ($featureName in $featureNames) {
        [Environment]::SetEnvironmentVariable($featureName, '0', 'Process')
    }
    & .venv\Scripts\python.exe -B -m unittest discover -s tests
    if ($LASTEXITCODE -ne 0) { throw 'Testes offline reprovados.' }
    & openspec validate --all --strict
    if ($LASTEXITCODE -ne 0) { throw 'OpenSpec reprovado.' }
    & .venv\Scripts\reflex.exe compile --dry
    if ($LASTEXITCODE -ne 0) { throw 'Compile padrao reprovado.' }
    foreach ($featureName in $featureNames) {
        [Environment]::SetEnvironmentVariable($featureName, '1', 'Process')
    }
    & .venv\Scripts\reflex.exe compile --dry
    if ($LASTEXITCODE -ne 0) { throw 'Compile das funcionalidades preparadas reprovado.' }
    [Environment]::SetEnvironmentVariable('PETFINDER_QUIZ_ENABLED', '0', 'Process')
    & .venv\Scripts\reflex.exe compile --dry
    if ($LASTEXITCODE -ne 0) { throw 'Compile do quiz somente leitura reprovado.' }
    . "$PSScriptRoot/local_validated_features.ps1"
    & .venv\Scripts\reflex.exe compile --dry
    if ($LASTEXITCODE -ne 0) { throw 'Compile do preset local validado reprovado.' }
    & git diff --check
    if ($LASTEXITCODE -ne 0) { throw 'Diff com erros de whitespace.' }
} finally {
    foreach ($featureName in $restoredNames) {
        [Environment]::SetEnvironmentVariable($featureName, $previousFeatures[$featureName], 'Process')
    }
    Pop-Location
}
