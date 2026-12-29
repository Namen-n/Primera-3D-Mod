@echo off
setlocal
call "%~dp0msvc-env.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not defined PRIMERA_OUTPUT_DIR if defined BS220_OUTPUT_DIR set "PRIMERA_OUTPUT_DIR=%BS220_OUTPUT_DIR%"
if not defined PRIMERA_OUTPUT_DIR set "PRIMERA_OUTPUT_DIR=bin"
if not exist "%PRIMERA_OUTPUT_DIR%" mkdir "%PRIMERA_OUTPUT_DIR%"
call views-resource.cmd
if errorlevel 1 exit /b 1
call %PRIMERA_CXX% /nologo /W4 /O2 /std:c++17 /EHsc /MT check_first_person.cpp /Fe"%PRIMERA_OUTPUT_DIR%\check_first_person.exe" /Fo"%PRIMERA_OUTPUT_DIR%\\" /link "%PRIMERA_OUTPUT_DIR%\views.res" d3d9.lib d3dcompiler.lib user32.lib
if errorlevel 1 exit /b 1
"%PRIMERA_OUTPUT_DIR%\check_first_person.exe"
exit /b %errorlevel%
