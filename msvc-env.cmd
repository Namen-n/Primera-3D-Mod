@echo off
rem Use cl.exe explicitly: the local portable cl.cmd shadows Visual Studio on PATH.
set "PRIMERA_CXX=cl.exe"
set "PRIMERA_RC=rc.exe /nologo"
rem Prefer the 64-bit MSVC compiler host, targeting x86: generated artwork exceeds x86 compiler heap limits.
if defined VSCMD_ARG_TGT_ARCH if /I "%VSCMD_ARG_TGT_ARCH%"=="x86" if /I "%VSCMD_ARG_HOST_ARCH%"=="x64" exit /b 0
if defined PRIMERA_VCVARS if not exist "%PRIMERA_VCVARS%" goto missing_vcvars
if defined BS220_VCVARS if not defined PRIMERA_VCVARS set "PRIMERA_VCVARS=%BS220_VCVARS%"
if defined PRIMERA_VCVARS goto configure
set "PRIMERA_VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%PRIMERA_VSWHERE%" goto portable
for /f "usebackq tokens=*" %%i in (`"%PRIMERA_VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "PRIMERA_VCVARS=%%i\VC\Auxiliary\Build\vcvarsamd64_x86.bat"
:configure
if not defined PRIMERA_VCVARS goto portable
if not exist "%PRIMERA_VCVARS%" goto missing_vcvars
call "%PRIMERA_VCVARS%" >nul
exit /b %errorlevel%
:missing_vcvars
echo PRIMERA_VCVARS points to a missing script: %PRIMERA_VCVARS%
exit /b 1
:portable
rem No Visual Studio installation: fall back to portable clang-cl + xwin CRT/SDK.
if not defined PRIMERA_LLVM_DIR if exist "%~dp0tools\llvm\bin\clang-cl.exe" set "PRIMERA_LLVM_DIR=%~dp0tools\llvm"
if not defined PRIMERA_XWIN_DIR if exist "%~dp0tools\xwin-sdk\crt\include\cstdio" set "PRIMERA_XWIN_DIR=%~dp0tools\xwin-sdk"
if not defined PRIMERA_LLVM_DIR goto missing_tools
if not defined PRIMERA_XWIN_DIR goto missing_tools
call "%~dp0portable-msvc-env.cmd"
exit /b %errorlevel%
:missing_tools
echo Install Visual Studio C++ Build Tools and Windows SDK, set PRIMERA_VCVARS to vcvarsamd64_x86.bat,
echo or set PRIMERA_LLVM_DIR + PRIMERA_XWIN_DIR for the portable clang-cl toolchain.
exit /b 1
