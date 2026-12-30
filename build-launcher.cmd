@echo off
setlocal
cd /d "%~dp0"
if not defined PRIMERA_OUTPUT_DIR set "PRIMERA_OUTPUT_DIR=bin"
if not exist "%PRIMERA_OUTPUT_DIR%" mkdir "%PRIMERA_OUTPUT_DIR%"
set "NET=%SystemRoot%\Microsoft.NET\Framework\v4.0.30319"
set "TARGET=/target:winexe /out:"%PRIMERA_OUTPUT_DIR%\Primera-3D.exe""
if /i "%~1"=="--test" set "TARGET=/target:exe /main:LauncherTests /out:"%PRIMERA_OUTPUT_DIR%\LauncherTests.exe" LauncherTests.cs"
"%NET%\csc.exe" /nologo /optimize+ /codepage:65001 %TARGET% /win32icon:ss13_3d.ico /resource:Launcher.xaml,Launcher.xaml /lib:"%NET%\WPF" /r:WindowsBase.dll,PresentationCore.dll,PresentationFramework.dll,System.Xaml.dll,System.Web.Extensions.dll,System.IO.Compression.FileSystem.dll Launcher.cs Skyline.cs
if errorlevel 1 exit /b 1
if /i "%~1"=="--test" "%PRIMERA_OUTPUT_DIR%\LauncherTests.exe"
exit /b %errorlevel%
