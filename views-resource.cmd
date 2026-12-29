@echo off
rem Build a native read-only resource, so the DLL needs no external asset files.
if not exist views.generated.bin (
    echo Missing views.generated.bin. Run compile_views.py or build.cmd first.
    exit /b 1
)
if not exist structures.generated.bin (
    echo Missing structures.generated.bin. Run compile_structures.py or build.cmd first.
    exit /b 1
)
%PRIMERA_RC% /fo "%PRIMERA_OUTPUT_DIR%\views.res" views.rc
exit /b %errorlevel%
