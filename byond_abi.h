// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (C) 2026 TheSameEli
#pragma once
// BYOND 516.1694 x86 (Primera). Static audit against the portable 516.1694 binaries;
// runtime verification is recorded in docs/VALIDATION.md.
namespace ByondAbi {
constexpr unsigned mapIconStride = 216;
constexpr const char *screenEdgeSymbol = "?ScreenEdge@GraphicsWnd@@QAE?AUPixelPoint@@PAUMapIcon@@@Z";
constexpr unsigned rendererVtable = 0x17fe88;
constexpr unsigned renderScene = 0x112be0;
constexpr unsigned presentScene = 0x10f280;
constexpr unsigned lookupTexture = 0x116ee0;
constexpr unsigned getMapText = 0x110670;
} // namespace ByondAbi
