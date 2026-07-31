# Create frontend PSS directories inside existing frontend/src/

$dirs = @(
    "frontend/src/app",
    "frontend/src/pages",
    "frontend/src/features/market/components",
    "frontend/src/features/market/hooks",
    "frontend/src/features/trading/components",
    "frontend/src/features/trading/hooks",
    "frontend/src/features/risk/components",
    "frontend/src/features/risk/hooks",
    "frontend/src/features/ai/components",
    "frontend/src/features/ai/hooks",
    "frontend/src/features/journal/components",
    "frontend/src/features/journal/hooks",
    "frontend/src/components/ui",
    "frontend/src/components/layout",
    "frontend/src/hooks",
    "frontend/src/services",
    "frontend/src/stores",
    "frontend/src/types",
    "frontend/src/utils",
    "frontend/src/styles/themes"
)

foreach ($d in $dirs) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}

Write-Host "Frontend directories created successfully."
