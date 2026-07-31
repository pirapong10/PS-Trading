@echo off
title PS Trading Quant Terminal v4.8 (Production Edition)
color 0B

echo =====================================================================
echo    PS TRADING QUANT SOFTWARE PIPELINE v4.8 - LIVE LAUNCHER
echo =====================================================================
echo.

echo [TASK 1/4] Terminating previous zombie processes...
FOR /F "tokens=5" %%T IN ('netstat -a -n -o ^| findstr "0.0.0.0:8000"') DO (
taskkill /F /PID %%T >nul 2>&1
)
FOR /F "tokens=5" %%T IN ('netstat -a -n -o ^| findstr "0.0.0.0:5173"') DO (
taskkill /F /PID %%T >nul 2>&1
)
echo.

echo [TASK 2/4] Verifying Python Environment...
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
color 0C
echo [FATAL ERROR] Python is NOT detected in System PATH!
echo Please install Python and check the "Add to PATH" box.
echo Read the setup_guide.md for more info.
pause
exit /b
)
echo Injecting Backend Dependencies...
python -m pip install -q fastapi uvicorn pydantic MetaTrader5 sqlalchemy pandas pandas-ta requests

echo [TASK 3/4] Ignition: Arming FastAPI Quant Server Protocol (Backend)...
start /B python quant_gateway.py

echo [TASK 4/4] Starting React Frontend Development Server (UI)...
timeout /t 3 /nobreak > NUL
if exist frontend\package.json (
echo UI Core detected in \frontend folder. Launching Vite...
cd frontend
start cmd /k "npm run dev"
cd ..
) else if exist package.json (
echo UI Core detected in root folder. Launching Vite...
start cmd /k "npm run dev"
) else (
color 0E
echo [WARNING] package.json not found! Cannot start React UI.
echo Did you build the React app? Read the setup_guide.md.
)

echo.
echo =====================================================================
echo PIPELINE STATUS: ACTIVE
echo BACKEND API: http://localhost:8000
echo FRONTEND UI: http://localhost:5173 (See the new command prompt window)
echo =====================================================================
echo !! KEEP BOTH COMMAND PROMPT WINDOWS RUNNING DURING TRADING !!
echo.
pause