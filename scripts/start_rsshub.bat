@echo off
REM 启动 RSS Hub 后台服务
REM 用于在 Windows 任务计划中先启动 RSS Hub

set RSSHUB_DIR=C:\Users\刘亦奕\Desktop\rsshub-local
set PORT=1200

echo [%date% %time%] 检查 RSS Hub 状态...

REM 检查端口是否已占用
netstat -ano | findstr ":%PORT%" | findstr "LISTENING" >nul
if %errorlevel%==0 (
    echo [%date% %time%] RSS Hub 已在运行 (端口 %PORT%)
    exit /b 0
)

echo [%date% %time%] 启动 RSS Hub...
cd /d "%RSSHUB_DIR%"
start /B "RSSHub" node dist/index.mjs --port %PORT% > rsshub.log 2>&1

REM 等待服务就绪
:wait
timeout /t 3 /nobreak >nul
curl -s -o nul -w "%%{http_code}" http://localhost:%PORT%/ >nul 2>&1
if errorlevel 1 goto wait

echo [%date% %time%] RSS Hub 已就绪
exit /b 0
