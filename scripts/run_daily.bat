@echo off
REM ========================================
REM China Trend Watch 每日运行脚本 (Windows)
REM 由任务计划程序在每晚 22:30 触发
REM ========================================

set PROJECT_DIR=C:\Users\刘亦奕\Desktop\trend-watch-cn
set PYTHON=E:\ProgramData\anaconda3\python.exe
set LOG=%PROJECT_DIR%\logs\run.log

echo [%date% %time%] ============================================ >> "%LOG%"
echo [%date% %time%] China Trend Watch 开始运行 >> "%LOG%"

REM 1. 确保 RSS Hub 在运行
echo [%date% %time%] 检查 RSS Hub... >> "%LOG%"
curl -s -o nul -w "%%{http_code}" http://localhost:1200/ 2>&1 | findstr "200" >nul
if errorlevel 1 (
    echo [%date% %time%] RSS Hub 未运行，尝试启动... >> "%LOG%"
    start /B "RSSHub" node C:\Users\刘亦奕\Desktop\rsshub-local\dist\index.mjs --port 1200 >> C:\Users\刘亦奕\Desktop\rsshub-local\rsshub.log 2>&1
    timeout /t 8 /nobreak >nul
)

REM 2. 运行趋势分析
cd /d "%PROJECT_DIR%"
"%PYTHON%" -m trend_watch.main >> "%LOG%" 2>&1

echo [%date% %time%] 运行完毕，退出码: %errorlevel% >> "%LOG%"
echo [%date% %time%] ============================================ >> "%LOG%"
