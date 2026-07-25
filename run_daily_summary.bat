@echo off
cd /d C:\unified-mcp
echo [%date% %time%] Starting Daily Summary > runner.log

:: Activate the virtual environment
call myvenv\Scripts\activate.bat

:: Run the python script and append output to the log
python daily_summary.py >> runner.log 2>&1

echo [%date% %time%] Finished >> runner.log
