# ============================================================
# PS-Trading Repository Structure Scaffolding Script
# ============================================================

$dirs = @(
    # --- Backend ---
    "backend/app/api/v1",
    "backend/app/core",
    "backend/app/database/migrations/versions",
    "backend/app/models",
    "backend/app/schemas",
    "backend/app/services/market",
    "backend/app/services/trading",
    "backend/app/services/risk",
    "backend/app/services/ai/providers",
    "backend/app/services/journal",
    "backend/app/services/notification",
    "backend/app/workers",
    "backend/app/integrations/mt5",
    "backend/app/utils",
    # --- Documentation ---
    "docs/architecture/decisions",
    "docs/api/v1",
    "docs/database",
    "docs/development",
    "docs/deployment",
    "docs/trading",
    "docs/ai",
    # --- Tests ---
    "tests/backend/unit/services/market",
    "tests/backend/unit/services/trading",
    "tests/backend/unit/services/risk",
    "tests/backend/unit/services/ai",
    "tests/backend/unit/services/journal",
    "tests/backend/unit/models",
    "tests/backend/unit/utils",
    "tests/backend/integration/api",
    "tests/backend/integration/database",
    "tests/backend/fixtures",
    "tests/backend/mocks",
    "tests/frontend/components/ui",
    "tests/frontend/components/layout",
    "tests/frontend/features/market",
    "tests/frontend/features/trading",
    "tests/frontend/features/risk",
    "tests/frontend/hooks",
    "tests/frontend/services",
    "tests/frontend/stores",
    "tests/e2e/fixtures",
    # --- Supporting ---
    "docker",
    "config/environments",
    "config/docker",
    ".github/workflows"
)

foreach ($d in $dirs) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}

Write-Host "All directories created successfully."
