@echo off
chcp 65001 >nul
cd /d %~dp0
echo 正在安装打包工具...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
echo 正在生成绿色免安装版...
py -m PyInstaller --noconfirm --clean --windowed --onedir --name CaiHeAI_ERP_V2 main.py
if errorlevel 1 (
  echo 打包失败，请检查上方错误信息。
  pause
  exit /b 1
)
echo.
echo 完成！绿色版位于 dist\CaiHeAI_ERP_V2\
echo 请复制整个文件夹，不要只复制 EXE。
pause
