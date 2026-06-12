@echo off
chcp 65001 >nul
echo ========================================
echo 正在检查并清理 5000 端口...
echo ========================================

for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000') do (
    echo 发现占用 5000 端口的进程 PID: %%a，正在强制关闭...
    taskkill /F /PID %%a 2>nul
)

echo ========================================
echo 端口清理完毕，准备启动 Flask 服务...
echo ========================================

:: 关键新增：先切换到你的项目目录
cd /d "C:\Users\28137\WorkBuddy\Claw\charging\back"

:: 激活 conda 虚拟环境 
call conda activate bearpi

:: 运行你的主程序
python main.py

:: 如果程序意外退出，暂停窗口以便查看报错信息
pause