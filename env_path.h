// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (C) 2026 TheSameEli
#pragma once
#include <windows.h>
#include <cwchar>

// Read PRIMERA_* first; keep accepting the historical BS220_* names so existing
// launch scripts and diagnostics from ss13_3d continue to work.
inline bool ModEnvironmentVariable(const wchar_t *name, wchar_t *buffer, DWORD capacity) {
    if (GetEnvironmentVariableW(name, buffer, capacity))
        return true;
    if (wcsncmp(name, L"PRIMERA_", 8))
        return false;
    wchar_t legacy[64];
    swprintf_s(legacy, L"BS220_%s", name + 8);
    return GetEnvironmentVariableW(legacy, buffer, capacity) != 0;
}
