@echo off
echo ==============================================
echo Installing Unified MCP Server Dependencies...
echo ==============================================

echo [1/3] Creating virtual environment (myvenv)...
python -m venv myvenv

echo [2/3] Activating virtual environment and upgrading pip...
call myvenv\Scripts\activate
python -m pip install --upgrade pip

echo [3/3] Installing required packages...
pip install -r requirements.txt

echo.
echo ==============================================
echo Setup Complete! 
echo.
echo IMPORTANT: Make sure you place your 'credentials.json' 
echo from Google Cloud Console into this folder before connecting 
echo to Claude Desktop.
echo ==============================================
pause
