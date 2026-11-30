# Local presentation only. Files and references stay in .local-pet-photos/.
. "$PSScriptRoot/local_validated_features.ps1"
$env:PETFINDER_PET_PHOTOS_ENABLED = '1'
$env:PETFINDER_PET_PHOTOS_STORAGE = 'local'
Write-Output 'Fotos locais habilitadas para validação; não é armazenamento compartilhado de produção.'
