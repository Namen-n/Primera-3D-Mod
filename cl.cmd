@echo off
rem Portable clang-cl drop-in for build.cmd/check_first_person.cmd (x86 target, LLD linker).
"%PRIMERA_LLVM_DIR%\bin\clang-cl.exe" --target=i686-pc-windows-msvc -fuse-ld=lld %*
exit /b %errorlevel%
