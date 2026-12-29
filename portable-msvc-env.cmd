@echo off
rem Configure clang-cl + an xwin-splatted MSVC CRT / Windows SDK without installing Visual Studio.
rem Inputs: PRIMERA_LLVM_DIR (LLVM bin directory's parent) and PRIMERA_XWIN_DIR (xwin splat root).
if not defined PRIMERA_LLVM_DIR exit /b 1
if not defined PRIMERA_XWIN_DIR exit /b 1
if not exist "%PRIMERA_LLVM_DIR%\bin\clang-cl.exe" (
    echo Portable clang-cl not found under PRIMERA_LLVM_DIR=%PRIMERA_LLVM_DIR%
    exit /b 1
)
if not exist "%PRIMERA_XWIN_DIR%\crt\include\cstdio" (
    echo xwin CRT headers not found under PRIMERA_XWIN_DIR=%PRIMERA_XWIN_DIR%
    exit /b 1
)
set "PRIMERA_CXX=cl.cmd"
set "PRIMERA_RC=llvm-rc.exe"
set "PATH=%~dp0;%PRIMERA_LLVM_DIR%\bin;%PATH%"
set "INCLUDE=%PRIMERA_XWIN_DIR%\crt\include;%PRIMERA_XWIN_DIR%\sdk\include\ucrt;%PRIMERA_XWIN_DIR%\sdk\include\shared;%PRIMERA_XWIN_DIR%\sdk\include\um;%PRIMERA_XWIN_DIR%\sdk\include\winrt;%PRIMERA_XWIN_DIR%\sdk\include\cppwinrt;%INCLUDE%"
set "LIB=%PRIMERA_XWIN_DIR%\crt\lib\x86;%PRIMERA_XWIN_DIR%\sdk\lib\ucrt\x86;%PRIMERA_XWIN_DIR%\sdk\lib\um\x86;%LIB%"
exit /b 0
