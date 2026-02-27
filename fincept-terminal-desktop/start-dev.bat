@echo off
setlocal enabledelayedexpansion

echo ============================================
echo Fincept Terminal Dev Server (E Drive Mode)
echo ============================================
echo.

set PROJECT_ROOT=%CD%
echo Project: %PROJECT_ROOT%
echo.

set RUSTUP_HOME=E:\rust\rustup
set CARGO_HOME=E:\rust\cargo
set CARGO_TARGET_DIR=%PROJECT_ROOT%\.rust-target
set CARGO_BUILD_TARGET_DIR=%PROJECT_ROOT%\.rust-target
set NODE_OPTIONS=--max-old-space-size=4096
set BUN_INSTALL_CACHE_DIR=%PROJECT_ROOT%\.bun-cache
set NPM_CONFIG_CACHE=%PROJECT_ROOT%\.npm-cache

if not exist "E:\rust\rustup" mkdir "E:\rust\rustup"
if not exist "E:\rust\cargo" mkdir "E:\rust\cargo"
if not exist ".rust-target" mkdir ".rust-target"
if not exist ".bun-cache" mkdir ".bun-cache"
if not exist ".npm-cache" mkdir ".npm-cache"
if not exist ".vite-cache" mkdir ".vite-cache"

echo Cache directories configured:
echo   - Rustup home: %RUSTUP_HOME%
echo   - Cargo home: %CARGO_HOME%
echo   - Cargo target: %CARGO_TARGET_DIR%
echo.

where rustup >nul 2>nul
if errorlevel 1 (
    echo ERROR: Rustup not found!
    echo Please install Rust first: https://rustup.rs/
    pause
    exit /b 1
)

rustup show active-toolchain >nul 2>nul
if errorlevel 1 (
    echo.
    echo Rust toolchain not configured. Installing stable...
    echo.
    rustup default stable
    if errorlevel 1 (
        echo Failed to install Rust toolchain!
        pause
        exit /b 1
    )
)

echo Rust version:
cargo --version
echo.

echo Starting development server...
echo First compile may take 5-10 minutes...
echo.

bun run tauri dev

if errorlevel 1 (
    echo.
    echo bun failed, trying npm...
    npm run tauri dev
)
