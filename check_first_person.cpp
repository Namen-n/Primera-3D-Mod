// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (C) 2026 TheSameEli
// Small CPU check for the camera/near clipping/picking, without a BYOND process.
#include "volume.cpp"
static MSG postedMovement;
static unsigned postedCount = 0;
static int heldModifier = 0;
static SHORT WINAPI testKeyState(int key) {
    return key == heldModifier ? SHORT(0x8000) : 0;
}
static BOOL WINAPI capturePostedMovement(HWND window, UINT message, WPARAM key, LPARAM flags) {
    ++postedCount;
    postedMovement = {};
    postedMovement.hwnd = window;
    postedMovement.message = message;
    postedMovement.wParam = key;
    postedMovement.lParam = flags;
    return TRUE;
}
// Keep the capture tests off the desktop. Simulate the game map and a
// separate TGUI window on the same GUI thread.
static HWND testMap = reinterpret_cast<HWND>(123);
static HWND testForeground = testMap;
static int cursorBalance = 0;
static DWORD WINAPI testThread(HWND, DWORD *pid) {
    if (pid) *pid = GetCurrentProcessId();
    return GetCurrentThreadId();
}
static BOOL WINAPI testFocus(DWORD, GUITHREADINFO *info) {
    info->hwndFocus = testForeground;
    return TRUE;
}
#define GetForegroundWindow() testForeground
#define GetWindowThreadProcessId testThread
#define GetAncestor(map, mode) (map)
#define IsWindowEnabled(window) TRUE
#define IsWindowVisible(window) TRUE
#define IsIconic(window) FALSE
#define GetGUIThreadInfo testFocus
#define GetClassNameW(window, name, size) ((void)0)
#define GetKeyState testKeyState
#define SetFocus(window) ((void)0)
#define SetCursor(cursor) ((void)0)
#define SetCursorPos(x,y) ((void)0)
#define ShowCursor(on) ((on) ? ++cursorBalance : --cursorBalance)
#define PostMessageW capturePostedMovement
#define GetAsyncKeyState testKeyState
#define diagnostic inputDiagnostic
#include "first_person.cpp"
#undef diagnostic
#undef GetAsyncKeyState
#undef PostMessageW
#undef GetForegroundWindow
#undef GetWindowThreadProcessId
#undef GetAncestor
#undef IsWindowEnabled
#undef IsWindowVisible
#undef IsIconic
#undef GetGUIThreadInfo
#undef GetClassNameW
#undef GetKeyState
#undef SetFocus
#undef SetCursor
#undef SetCursorPos
#undef ShowCursor
#include <cassert>
#include <string>
static HCURSOR lastCursor = reinterpret_cast<HCURSOR>(1);
static HCURSOR WINAPI captureCursor(HCURSOR cursor) {
    lastCursor = cursor;
    return nullptr;
}
struct TestClient {
    std::vector<std::string> commands;
    bool rejectLock = false;
    unsigned char __thiscall parse(const char *command, unsigned char, unsigned char, unsigned char) {
        commands.emplace_back(command);
        return !(rejectLock && commands.back() == "KeyDown \"Ctrl\" 0 0 0 0");
    }
};
static void checkCameraTurns() {
    assert(cameraFacing(.78f) == 1 && cameraFacing(.79f) == 2);
    assert(cameraFacing(-.78f) == 1 && cameraFacing(-.79f) == 8);
    assert(cameraFacing(-3.14f) == 4 && cameraFacing(3.14f) == 4);
    TestClient client;
    auto &turnCommands = client.commands;
    // The x86 parser takes its client in ECX, just like this nonvirtual method.
    auto parser = &TestClient::parse;
    static_assert(sizeof(parser) == sizeof(nativeCommandParser));
    memcpy(&nativeCommandParser, &parser, sizeof(parser));
    SetFirstPersonClient(&client);
    movementStepPending = false;
    const char *arrows[] = {"North", "East", "South", "West"};
    for (unsigned i = 0; i < 4; ++i) {
        yaw = i * 1.570796327f;
        nextFacingAttempt = 0;
        unsigned before = postedCount;
        queueCameraTurn();
        queueCameraTurn();
        assert(postedCount == before + 1 && postedMovement.message == facingMessage);
        MSG turn = postedMovement;
        HandleFirstPersonMessage(turn);
        assert(turn.message == WM_NULL && !facingPending && facingTimer && lastFacing == (1u << i));
        assert(!worldMovement && !movementStepPending && turnCommands.size() == 2);
        finishCameraTurn(nullptr, WM_TIMER, facingTimer, 0);
        std::string key = std::string("\"") + arrows[i] + "\" 0 0 0 0";
        assert((turnCommands == std::vector<std::string>{"KeyDown \"Ctrl\" 0 0 0 0", "KeyDown " + key,
                                                         "KeyUp " + key, "KeyUp \"Ctrl\" 0 0 0 0"}));
        turnCommands.clear();
        nextFacingAttempt = 0;
        faceAfterStep(1u << i);
        queueCameraTurn();
        assert(!facingTimer && postedCount == before + 1);
    }
    // A side step must restore the view direction. Use the latest yaw if
    // the mouse moved while the request was waiting in the GUI queue.
    faceAfterStep(1);
    heldModifier = VK_CONTROL;
    queueCameraTurn();
    assert(!facingPending);
    heldModifier = 0;
    queueCameraTurn();
    assert(facingPending);
    yaw = 0;
    MSG turn = postedMovement;
    HandleFirstPersonMessage(turn);
    assert(lastFacing == 1 && facingTimer);
    auto oldTimer = facingTimer;
    release();
    finishCameraTurn(nullptr, WM_TIMER, oldTimer, 0);
    assert(!facingTimer && !lastFacing && !locked && turnCommands.size() == 4);
    turn = postedMovement;
    HandleFirstPersonMessage(turn);
    assert(turnCommands.size() == 4);
    // If the lock command fails, never send an unprotected direction.
    turnCommands.clear();
    client.rejectLock = true;
    locked = true;
    lookWindow = postedMovement.hwnd;
    beginCameraTurn();
    assert(!facingTimer && !lastFacing);
    assert((turnCommands == std::vector<std::string>{"KeyDown \"Ctrl\" 0 0 0 0", "KeyUp \"Ctrl\" 0 0 0 0"}));
    SetFirstPersonClient(nullptr);
    nativeCommandParser = nullptr;
}
static void checkDirectionalViews() {
    using namespace DirectionalViews;
    const auto &views = DirectionalViews::index();
    std::vector<unsigned char> rgba;
    // These north-facing DMI layers should show the south (front) frame to
    // an observer standing north of them, without changing their native art.
    for (auto pair : {std::pair{0x6b3eb2f5791b2557ull, 0x31bfae69fd62f896ull}, // spacecat
                      std::pair{0xf2b734ad0f641badull, 0x0f3c1c479a6af249ull}, // humanoid head
                      std::pair{0x2ec7c8f42ed67d04ull, 0xefbbf3532d0f2325ull}, // robot
                      std::pair{0xb3509bf3b2b41b74ull, 0x68605a919923b76full}}) { // held item
        const auto *hint = views.find(pair.first, 32, 32);
        assert(hint && hint->mask == 2 && !views.find(pair.first, 64, 32));
        unsigned front = Observer(0, -64).select(*hint, 0xff);
        assert(front == views.offset(*hint, 0) && views.decode(front, 1024, rgba));
        uint64_t hash = 14695981039346656037ull;
        for (size_t i = 0; i < rgba.size(); ++i) {
            unsigned char byte = rgba[i | 3] ? rgba[i] : 0;
            hash = (hash ^ byte) * 1099511628211ull;
        }
        assert(hash == pair.second);
        assert(Observer(0, 64).select(*hint, 0xff) == original);
        assert(Observer(64, 0).select(*hint, 0xff) == views.offset(*hint, 2));
        assert(Observer(-64, 0).select(*hint, 0xff) == views.offset(*hint, 3));
    }
    assert(!views.decode(views.size, 1, rgba));
    bool diagonal = false;
    for (unsigned i = 0; i < views.count; ++i) {
        auto &hint = views.hints[i];
        if (hint.dirs != 8 || hint.mask != (1 << 6) || !views.offset(hint, 0))
            continue;
        assert(Observer(32, -32).select(hint, 0xff) == views.offset(hint, 0));
        diagonal = true;
        break;
    }
    assert(diagonal);

    // Compare the actual embedded fronts with the independent animation index.
    // S/N/E/W variants of a wall device must all use the upright N layer.
    unsigned panels = 0, lamps = 0;
    for (const auto &front : computerFrontHints) {
        auto g = std::lower_bound(std::begin(geometryHints), std::end(geometryHints), front.hash,
                                  [](const GeometryHint &a, uint64_t b) { return a.hash < b; });
        if (g == std::end(geometryHints) || g->hash != front.hash || (g->kind != 14 && g->kind != 36))
            continue;
        auto hint = views.find(front.hash, 32, 32);
        if (!hint || hint->dirs != 4)
            continue; // Identical directions do not need an index entry.
        assert(views.decode(views.offset(*hint, 1), 1024, rgba));
        assert(size_t(front.offset) + rgba.size() <= std::size(computerFrontPixels));
        for (size_t i = 0; i < rgba.size(); ++i)
            if ((i & 3) == 3 || rgba[i | 3])
                assert(computerFrontPixels[front.offset + i] == rgba[i]);
        if (g->kind == 14)
            ++panels;
        else
            ++lamps;
    }
    assert(panels && lamps);
    printf("Upright directional wall layers: %u panels, %u lamps\n", panels, lamps);
}
static void checkClosedWindoors() {
    unsigned char raw[stride] = {};
    raw[0xc] = 2;
    for (unsigned edge = 1; edge <= 4; ++edge) {
        bool horizontal = edge <= 2;
        Camera camera = {640, 480, {true, horizontal ? 0.f : 1.570796327f, 0}};
        activeCamera = &camera;
        Sprite door = {raw, -16, -16, -4, 0, 0xbfffffffu, -1};
        door.kind = 1;
        door.windowDoor = true;
        door.panelEdge = static_cast<unsigned char>(edge);
        if (horizontal)
            door.y = edge == 1 ? -96.f : -64.f;
        else
            door.x = edge == 3 ? 32.f : 64.f;
        Texture art;
        art.w = art.h = 32;
        art.alpha.assign(1024, 0);
        // Primera left/right: three-pixel jamb, 24-pixel leaf, five-pixel lock.
        // The opaque centre of the plan view must not hide the corridor.
        unsigned offset = edge == 1 || edge == 3 ? 25 : 0;
        for (unsigned a = 0; a < 32; ++a)
            for (unsigned c = 0; c < 7; ++c) {
                unsigned i = horizontal ? (offset + c) * 32 + a : a * 32 + offset + c;
                art.alpha[i] = a < 3 || (c > 0 && c < 6) || (a >= 27 && c == 0) ? 255 : 2;
            }
        Batch batch = {&art, {}};
        sprite(batch, door, camera);
        assert(batch.vertices.size() == 18);
        for (size_t i = 0; i < batch.vertices.size(); ++i) {
            const auto &v = batch.vertices[i];
            bool glass = i >= 6 && i < 12;
            assert((v.color >> 24) == (glass ? 28u : 191u));
            assert(std::abs(v.cz - 64) < .01f);
            float sample = (horizontal ? v.v : v.u) * 32 - offset;
            if (glass)
                assert(sample >= 1.5f && sample <= 5.5f);
        }
        AimHit hit = {};
        float depth = 1e30f;
        pickTriangles(batch, 0, door, camera, hit, depth);
        assert(hit.cid == 2 && std::abs(depth - 64) < .01f);
    }
    activeCamera = nullptr;
}
static void checkCameraMotion() {
    unsigned char turf[stride] = {}, other[stride] = {};
    turf[0xc] = other[0xc] = 3;
    other[0x10] = 1;
    std::vector<Sprite> scene = {{turf, 256, 224, -6, 0, ~0u, -1},
                                 {other, 288, 224, -6, 1, ~0u, -1}};
    CameraMotion motion;
    auto frame = [&](double ms, float x = 272, float y = 240, uint64_t self = 1) {
        Camera camera = {544, 480, {true, .3f, -.2f}, x, y};
        motion.update(camera, scene, self, ms);
        assert(camera.playerX == x && camera.playerY == y);
        assert(camera.view.yaw == .3f && camera.view.pitch == -.2f && camera.eyeZ == 24);
        return camera;
    };
    assert(frame(0).eyeX == 272);
    // The eye stays centred as the map moves. A 10 px jump spreads over
    // consecutive frames and stops exactly at the native position.
    for (auto &s : scene)
        s.x -= 10;
    auto first = frame(10);
    assert(first.eyeX > 262 && first.eyeX < 272);
    auto second = frame(20);
    assert(second.eyeX > first.eyeX && second.eyeX < 272);
    auto at30 = frame(30);
    assert(std::abs(272 - at30.eyeX - 10 * std::exp(-1.f)) < .001f);
    assert(frame(120).eyeX < 272 && frame(180).eyeX == 272);
    // Equivalent motion with a stationary map at a lower frame rate.
    auto local = frame(210, 282);
    assert(std::abs(local.eyeX - at30.eyeX - 10) < .001f);
    // Recentring the viewport moves the eye and floor equally. Changing
    // the reference turf mid-step must neither add a step nor drop easing.
    for (auto &s : scene)
        s.x -= 10;
    auto recentered = frame(220);
    assert(recentered.eyeX > at30.eyeX && recentered.eyeX < 272);
    scene.erase(scene.begin());
    assert(frame(230).eyeX < 272);
    auto diagonal = frame(240, 304, 208);
    assert(diagonal.eyeX < 304 && diagonal.eyeY > 208);
    assert(std::hypot(304 - diagonal.eyeX, diagonal.eyeY - 208) <= 12.001f);
    assert(frame(250, 400).eyeX == 400); // Teleport.
    assert(frame(260, 405).eyeX < 405);
    assert(frame(500, 407).eyeX == 407); // Pause or F8.
    assert(frame(510, 412).eyeX < 412);
    assert(frame(520, 414, 240, 2).eyeX == 414);
    scene[0].level = currentLevel = 1;
    assert(frame(530, 415, 240, 2).eyeX == 415);
    assert(frame(540, 418, 240, 2).eyeX < 418);
    scene.clear();
    assert(frame(550, 423, 240, 2).eyeX == 423);
    currentLevel = 0;
}
static void checkSpeech() {
    // BYOND 516.1694, two messages at pixel_z 32 and 49 on the same mob.
    unsigned char raw[stride] = {};
    raw[0xc] = 1;
    raw[0x52] = 10;
    Texture body, text;
    body.w = body.h = 32;
    text.w = 112;
    text.textX = -40;
    Sprite actor = {raw, 256, 128, -4, 0, ~0u, -1};
    actor.appearance = &body;
    Sprite line = {raw, 256, 96, 34, 1, 0x80ffffff, -1};
    Camera camera = {544, 480, {true, 0, 0}, 272, 240};
    auto draw = [&](const std::vector<Sprite> &scene, float pixelZ, unsigned height) {
        line.y = actor.y - pixelZ;
        text.h = height;
        text.textY = 32.f - height;
        Batch batch = {&text, {}};
        worldText(batch, line, camera, scene, {{0, {0, 448}}});
        return batch.vertices;
    };
    for (float yawAngle : {0.f, 1.570796327f, 3.141592654f, -1.570796327f}) {
        camera.view.yaw = yawAngle;
        camera.eyeX = 272 - 96 * std::sin(yawAngle);
        camera.eyeY = 144 + 96 * std::cos(yawAngle);
        for (float tilt : {-.3f, 0.f, .3f}) {
            camera.view.pitch = tilt;
            auto head = camera.project(272, 144, 32, 0, 0, ~0u);
            auto lower = draw({actor}, 32, 18), upper = draw({actor}, 49, 18);
            auto multi = draw({}, 32, 34); // Missing composite: recover the tile from the floor.
            for (auto &vertices : {lower, upper, multi}) {
                assert(vertices.size() == 6 && vertices[2].y < head.y);
                assert(std::abs((vertices[0].x + vertices[2].x) * .5f - head.x) < .001f);
                assert(vertices[0].color >> 24 == 128);
            }
            assert(std::abs(multi[2].y - lower[2].y) < .001f);
            assert(std::abs(lower[2].y - upper[2].y - (lower[2].y - lower[0].y) * 17 / 18) < .001f);
        }
    }
    camera = {544, 480, {true, 0, 0}, 272, 240};
    actor.x += 7;
    actor.y += 5;
    auto moving = draw({actor}, 32, 18);
    auto head = camera.project(279, 149, 33, 0, 0, ~0u);
    assert(std::abs((moving[0].x + moving[2].x) * .5f - head.x) < .001f);
    assert(std::abs(moving[2].y - head.y) < .001f);
    camera.view.yaw = 3.141592654f;
    assert(draw({actor}, 32, 18).empty());
}
static void checkAimToggle() {
    auto key = [](WPARAM vk, UINT message=WM_KEYDOWN, bool repeat=false) {
        MSG event = {};
        event.hwnd = testForeground;
        event.message = message;
        event.wParam = vk;
        if (repeat) event.lParam = 1L<<30;
        HandleFirstPersonMessage(event);
        return event.message;
    };
    assert(key(VK_TAB)==WM_KEYDOWN);
    enabled = true;
    AimHit target = {};
    target.window = testMap;
    PublishAim(target);
    lastMouseWindow = testMap;
    lastMouseMessage = WM_LBUTTONDOWN;
    assert(acquire(testMap) && FirstPersonAimActive() && cursorBalance==-1);
    assert(key(VK_TAB)==WM_NULL && !locked && !cursorBalance);
    assert(key(VK_TAB,WM_KEYDOWN,true)==WM_NULL && !locked);
    assert(key(VK_TAB,WM_KEYUP)==WM_NULL);
    assert(key('T')==WM_KEYDOWN && !chatReturn.pending());
    assert(key(VK_TAB)==WM_NULL && locked && cursorBalance==-1);
    assert(key(VK_TAB,WM_KEYUP)==WM_NULL);
    for (auto exitKey : {VK_RETURN,VK_ESCAPE}) {
        assert(key('T')==WM_KEYDOWN && !locked && chatReturn.pending());
        UpdateFirstPersonInput();
        assert(!locked);
        testForeground = reinterpret_cast<HWND>(456);
        UpdateFirstPersonInput();
        assert(!FirstPersonAimActive() && chatReturn.opened && !cursorBalance);
        assert(key(VK_TAB)==WM_KEYDOWN && key('W')==WM_KEYDOWN);
        assert(key(exitKey)==WM_KEYDOWN && !locked);
        testForeground = testMap;
        PublishAim(target);
        UpdateFirstPersonInput();
        assert(locked && !chatReturn.pending() && cursorBalance==-1);
    }
    assert(key('T')==WM_KEYDOWN);
    assert(!chatReturn.resume(MapFocus::inactive,GetTickCount64()) && !chatReturn.pending());
    UpdateFirstPersonInput();
    assert(!locked && !cursorBalance);
    SuspendFirstPersonInput();
    lastMouseWindow = nullptr;
    lastMouseMessage = 0;
    PublishAim({});
    puts("Tab, repeat, T, submit, cancel and focus loss: OK");
}
static void checkModelPreference() {
    // Exercise real INI persistence without touching the user's setting.
    wchar_t folder[MAX_PATH], path[MAX_PATH];
    assert(GetTempPathW(MAX_PATH, folder) && GetTempFileNameW(folder, L"ss3", 0, path));
    assert(SetEnvironmentVariableW(L"PRIMERA_MODEL_INI", path));
    assert(!ModelPreference().facePlayer);
    assert(WritePrivateProfileStringW(L"Models", L"FacePlayer", L"1", path));
    enabled = false;
    MSG key = {};
    key.message = WM_KEYDOWN;
    key.wParam = VK_F9;
    HandleFirstPersonMessage(key);
    assert(key.message == WM_KEYDOWN && StructureModelsEnabled());
    enabled = true;
    HandleFirstPersonMessage(key);
    assert(!StructureModelsEnabled() && key.message == WM_NULL && enabled);
    assert(!ModelPreference().active.load());
    key.message = WM_KEYDOWN;
    key.lParam = 1L << 30;
    HandleFirstPersonMessage(key);
    assert(!StructureModelsEnabled());
    key.message = WM_KEYUP;
    HandleFirstPersonMessage(key);
    assert(key.message == WM_NULL && !StructureModelsEnabled());
    key.message = WM_KEYDOWN;
    key.lParam = 0;
    HandleFirstPersonMessage(key);
    assert(StructureModelsEnabled() && ModelPreference().active.load());
    assert(ModelsFacePlayer() && ModelPreference().facePlayer);
    modelPreference().facePlayer = false;
    enabled = false;
    assert(DeleteFileW(path));
    SetEnvironmentVariableW(L"PRIMERA_MODEL_INI", nullptr);
    puts("F9: 2D passthrough, toggle, key repeat and saved setting: OK");
}
static void checkStructureLibrary() {
    using namespace StructureModels;
    const auto &lib = library();
    assert(lib.count && lib.total);
    assert(object(2, -4) && object(2, 4) && !object(1, -4) && !object(2, 40) && !object(2, -6));
    assert(!lib.find(0, 32, 32) && !lib.find(0x66a15ae3a7e4a5a7ull, 32, 48));
    auto chair = lib.find(0x66a15ae3a7e4a5a7ull, 32, 32);
    auto east = lib.find(0xcae938358a40dceaull, 32, 32);
    auto table = lib.find(0xce02fff5ed0ca811ull, 32, 32);
    auto closed = lib.find(0x6f77518c81d226cbull, 32, 48);
    auto opened = lib.find(0xc4b17f4d8080bcdcull, 32, 48);
    auto fuel = lib.find(0xb05b3958d76b4e58ull, 32, 32);
    auto crate = lib.find(0x24b4982f8ab57db7ull, 32, 48);
    auto lid = lib.find(0x06b94b32aa3de8d1ull, 32, 48);
    auto console = lib.find(0x7922411d545318d9ull, 32, 32);
    auto eastConsole = lib.find(0x22c9b3a4fe60e642ull, 32, 32);
    auto vendor = lib.find(0xf4b75bb156841a4eull, 32, 32);
    auto appliance = lib.find(0xa69d65dc10fb9d8full, 32, 32);
    auto cryo = lib.find(0x01575a693839a421ull, 32, 64);
    auto alarm = lib.find(0x146bf223b0bb9f10ull, 32, 32);
    auto working = lib.find(0x56257928380b35bcull, 32, 32);
    auto grille = lib.find(0x4cbaa7d59e7306fcull, 32, 32);
    assert(console && console->facing == 1 && (console->flags & machine) && console->count > 50);
    assert(eastConsole && eastConsole->facing == 3 && eastConsole->count == console->count);
    assert(vendor && (vendor->flags & machine) && vendor->count > 60);
    assert(appliance && appliance->kind == counterMachine && cryo && (cryo->flags & tall));
    assert(alarm && (alarm->flags & (wall | machine)) == (wall | machine) && alarm->kind == 14);
    assert(working && working->kind == vendor->kind && working->count == vendor->count);
    assert(vendor->turnable && console->turnable && appliance->turnable);
    assert(!alarm->turnable && !grille->turnable);
    assert(grille && grille->count == 10 && (grille->flags & glazing));
    assert(fuel && fuel->count > 200 && crate && crate->kind == 22);
    assert(lid && (lid->flags & StructureModels::open));
    assert(!lib.find(0xca0e8d5f113f6425ull, 32, 32)); // full-tile glass
    assert(chair && chair->facing == 1 && east && east->facing == 3);
    assert(table && table->kind == 3 && closed && opened && prefer(opened, closed) && !prefer(closed, opened));
    assert(closed->turnable && opened->turnable && !table->turnable && !chair->turnable);
    Library invalid;
    invalid.load("MDL1", 4);
    assert(!invalid.count);
    unsigned char raw[216] = {};
    raw[12] = 2;
    Camera camera = {512, 384};
    camera.view = {true, 0, 0};
    camera.eyeZ = 18;
    activeCamera = &camera;
    unsigned oldWidth = lightWidth, oldHeight = lightHeight;
    lightWidth = lightHeight = 512;
    Texture tex;
    Batch batch = {&tex, {}};
    Sprite item = {raw, -16, -80, -4, 0, ~0u, -1};
    for (unsigned i = 0; i < lib.count; ++i) {
        auto &hint = lib.hints[i];
        if (hint.turnable)
            assert(!(hint.flags & (wall | StructureModels::door)) &&
                   (hint.kind == 21 || hint.kind == 46 || hint.kind == 55 || hint.kind == counterMachine));
        assert(lib.find(hint.hash, hint.width, hint.height) == &hint);
        tex.w = hint.width;
        tex.h = hint.height;
        tex.alpha.assign(tex.w * tex.h, 255);
        item.model = &hint;
        item.kind = hint.kind;
        item.x = -float(tex.w) * .5f;
        item.y = -128.f - tex.h * .5f;
        batch.vertices.clear();
        sprite(batch, item, camera);
        assert(!batch.vertices.empty() && batch.vertices.size() % 3 == 0);
        for (auto &v : batch.vertices) {
            assert(std::isfinite(v.x) && std::isfinite(v.y) && v.rhw > 0);
            assert(v.u >= -.0001f && v.u <= 1.0001f && v.v >= -.0001f && v.v <= 1.0001f);
        }
    }
    tex.w = tex.h = 32;
    tex.alpha.assign(1024, 255);
    item.x = -16;
    item.y = -80;
    item.model = grille;
    item.kind = grille->kind;
    item.axis = 5;
    item.panelEdge = 1;
    batch.vertices.clear();
    sprite(batch, item, camera);
    assert(batch.vertices.size() == 60);
    for (auto &v : batch.vertices) {
        assert((v.color >> 24) <= 136 && (v.color >> 24) >= 122);
        assert(std::abs(v.cz - 64.f) < .01f);
    }
    item.axis = item.panelEdge = 0;
    item.model = appliance;
    item.kind = appliance->kind;
    footprints.clear();
    batch.vertices.clear();
    sprite(batch, item, camera);
    float countertop = batch.vertices.front().cy;
    item.supportZ = 12.25f;
    batch.vertices.clear();
    sprite(batch, item, camera);
    assert(std::abs(batch.vertices.front().cy - countertop - 12.25f) < .01f);
    item.supportZ = 0;
    footprints.clear();
    item.model = chair;
    item.kind = chair->kind;
    batch.vertices.clear();
    sprite(batch, item, camera);
    assert(batch.vertices.size() == chair->count * 6u);
    AimHit hit;
    float depth = 1e30f;
    pickTriangles(batch, 0, item, camera, hit, depth);
    assert(hit.cid == 2 && depth > 65 && depth < 74);
    camera.eyeY = -64;
    batch.vertices.clear();
    sprite(batch, item, camera);
    assert(batch.vertices.empty());
    lightWidth = oldWidth;
    lightHeight = oldHeight;
    activeCamera = nullptr;
    printf("Library: %u frame mappings, %u quads, machinery, glazing, chair picking, open locker: OK\n",
           lib.count, lib.total);
}

static void checkTableLayersAndSpeaker() {
    unsigned char icons[10][stride] = {};
    std::vector<Sprite> scene;
    auto add = [&](unsigned type, float layer, unsigned char kind) -> Sprite & {
        auto raw = icons[scene.size()];
        raw[12] = static_cast<unsigned char>(type);
        raw[16] = static_cast<unsigned char>(scene.size()+1);
        raw[4] = raw[6] = 32;
        memcpy(raw+0x14,&layer,sizeof(layer));
        scene.push_back({raw,-16,-80,-4,0,~0u,-1});
        auto &s = scene.back();
        s.kind = kind;
        s.anchor = {raw,s.x,s.y};
        return s;
    };
    add(2,2.8f,11);
    auto soda = StructureModels::library().find(0x924a09bcf91a57e5ull,32,32);
    auto beer = StructureModels::library().find(0x6d050f4d0bb04f9full,32,32);
    assert(soda && beer);
    add(2,3.f,soda->kind).model = soda;
    scene.back().y -= 22; // Bar machine with a sprite crossing the tile edge.
    add(2,2.95f,0);
    add(1,4.f,0);
    add(1,2.08f,0); // Hide
    add(2,2.47f,StructureModels::floorDevice);
    add(2,3.f,53).level = 1;
    add(2,3.f,53);
    icons[7][0x50] = 1;
    add(2,3.f,beer->kind).model = beer;
    add(2,2.55f,0);
    Camera camera = {512,384,{true,0,0}};
    scene[3].anchor.y = scene[3].y = -92;
    placeOnTables(scene,{{0,{-16,-80}}},camera,0);
    assert(scene[3].anchor.cy()==-64 && scene[3].y - scene[3].visualOffsetY==-92);
    for (unsigned i=0;i<scene.size();++i)
        assert(scene[i].supportZ == ((i==1 || i==2 || i==3 || i==8) ? 12.25f : 0.f));
    // A tall overlay adds rows above the speaker and six below. Neither
    // the ground position nor the projected height of the body can change.
    auto body = scene[3];
    activeCamera = &camera;
    auto lw=lightWidth, lh=lightHeight;
    lightWidth = lightHeight = 512;
    Texture art;
    Batch batch = {&art,{}};
    art.w=art.h=32;
    art.alpha.assign(32*32,255);
    for (auto i : {1,8}) {
        batch.vertices.clear();
        sprite(batch,scene[i],camera);
        assert(!batch.vertices.empty());
        float bottom=1e30f;
        for (const auto &v : batch.vertices)
            bottom=std::min(bottom,v.cy+camera.eyeZ);
        assert(std::abs(bottom-12.25f)<.001f);
    }
    footprints.clear();
    for (float angle : {-.45f,0.f,.45f}) {
        camera.view.yaw = angle;
        for (int extra : {0,1}) {
            art.w=32;
            art.h=32+22*extra;
            art.alpha.assign(art.w*art.h,255);
            body.y=scene[3].y-16*extra;
            batch.vertices.clear();
            sprite(batch,body,camera);
            assert(batch.vertices.size()==6);
            auto center = camera.project(0,-64,body.supportZ,0,0,~0u);
            for (auto &v : batch.vertices) {
                assert(std::abs(v.cz-center.cz)<.001f);
                assert(std::abs(v.cy+camera.eyeZ - (body.supportZ-6*extra+(1-v.v)*art.h))<.001f);
            }
        }
    }
    lightWidth=lw; lightHeight=lh;
    activeCamera=nullptr;
    puts("Native tables, Hide layer, offset machines and stationary speaker depth: OK");
}

static void checkDoorsAndStairs() {
    using namespace StructureModels;
    const auto &lib = library();
    unsigned char raw[216] = {};
    raw[12] = 2;
    raw[16] = 7;
    Sprite d = {raw,-16,-80,-4,0,~0u,-1};
    d.kind = 1;
    doorAxes.clear();
    footprints = {{-16,-112,5,0},{-16,-48,5,0}};
    resolveDoorAxis(d);
    assert(d.axis == 2);
    footprints = {{-48,-80,5,0},{16,-80,5,0},{48,-80,5,0}};
    d.axis = 0;
    resolveDoorAxis(d);
    assert(d.axis == 2); // A different visible subset must not flip the same door.
    d.axis = 1;
    resolveDoorAxis(d);
    assert(d.axis == 1);
    footprints.clear();
    doorAxes.clear();
    Camera camera = {512,384};
    camera.view = {true,0,0};
    activeCamera = &camera;
    unsigned oldWidth = lightWidth, oldHeight = lightHeight;
    lightWidth = lightHeight = 512;
    Texture art;
    art.w = art.h = 32;
    art.alpha.assign(1024,255);
    Batch batch = {&art,{}};
    modelPreference().facePlayer = true;
    auto closed = lib.find(0xdddd3708f8c8a484ull,32,32);
    auto opened = lib.find(0xfe15fda6622becefull,32,32);
    assert(closed && opened && lib.find(0x5199500237854b93ull,32,32));
    assert(opened->flags & StructureModels::open);
    for (auto phase : {closed,opened}) {
        d.model = phase;
        assert(!phase->turnable && (phase->flags & StructureModels::door));
        for (int axis : {1,2}) {
            d.axis = static_cast<unsigned char>(axis);
            for (float yaw : {-.25f,0.f,.25f}) {
                camera.view.yaw = yaw;
                batch.vertices.clear();
                sprite(batch,d,camera);
                float mx = 0, my = 0;
                for (auto &v : batch.vertices) {
                    mx = std::max(mx,std::abs(v.cx*std::cos(yaw)+v.cz*std::sin(yaw)));
                    my = std::max(my,std::abs(v.cx*std::sin(yaw)-v.cz*std::cos(yaw)+64));
                }
                assert(std::abs(mx-(axis==1?16:3)) < .01f && std::abs(my-(axis==1?3:16)) < .01f);
                if (axis==1 && yaw==0) {
                    AimHit hit = {};
                    float depth = 1e30f;
                    pickTriangles(batch,0,d,camera,hit,depth);
                    assert((hit.cid!=0)==(phase==closed));
                }
            }
        }
    }
    // Within each sector the entire cabinet stays aligned with the tile grid.
    assert(cardinalFacing(0,0,4)==4 && cardinalFacing(0,0,6)==1);
    assert(cardinalFacing(32,32,0)==1 && cardinalFacing(-32,-32,0)==2);
    d.model = lib.find(0xf4b75bb156841a4eull,32,32);
    d.kind = d.model->kind;
    auto &first = lib.faces[d.model->first];
    auto checkFacing = [&](float dx, float dy, float fx, float fy) {
        camera.playerX = dx;
        camera.playerY = dy-64;
        // Even if the smoothed eye is across a diagonal, use the player's side.
        camera.eyeX = dx-4;
        camera.eyeY = dy-64;
        for (float offset : {-.2f,.2f}) {
            float yaw = std::atan2(-camera.eyeX,dy) + offset;
            camera.view.yaw = yaw;
            batch.vertices.clear();
            sprite(batch,d,camera);
            assert(!batch.vertices.empty());
            auto &v = batch.vertices.front();
            float x = first.corners[0][0]/64.f, y = first.corners[0][1]/64.f;
            float wx = camera.eyeX + v.cx*std::cos(yaw) + v.cz*std::sin(yaw);
            float wy = dy + v.cx*std::sin(yaw) - v.cz*std::cos(yaw);
            assert(std::abs(wx - (fy*x + fx*y)) < .01f);
            assert(std::abs(wy - (fy*y - fx*x)) < .01f);
        }
    };
    checkFacing(48,64,0,1);
    checkFacing(63,64,0,1);
    checkFacing(65,64,1,0);
    checkFacing(-64,25,-1,0);
    checkFacing(15,-64,0,-1);
    camera.view.yaw = 0;
    modelPreference().facePlayer = false;
    assert(object(2,-6,stairs) && !object(3,-6,stairs));
    auto pipe = lib.find(0x3b952a19e1495735ull,32,32);
    auto gas = lib.find(0x34e032652fff8893ull,32,32);
    assert(pipe && pipe->kind==floorDevice && !pipe->turnable && object(2,-6,pipe->kind));
    assert(gas && gas->kind==colouredMachine && !gas->turnable);
    d.model = lib.find(0x38dd21e270a1b2bdull,32,32);
    assert(d.model && d.model->kind==stairs && d.model->facing==2);
    d.kind = stairs;
    d.plane = -6;
    d.level = currentLevel;
    std::vector<Sprite> flight(2,d);
    flight[1].y += 32;
    camera.eyeX = 0;
    for (float y : {-64.f,-48.f,-32.f}) {
        camera.eyeY = y;
        placeStairs(flight,camera);
        assert(flight[0].stairScale==.5f && flight[1].stairBase==24);
        assert(camera.eyeZ==36.f+(y+64)*.75f);
    }
    for (auto id : {0x779bbe0cd0954ffdull,0x874ad6d4615596a5ull,0x4f1275e21b79920dull}) {
        auto ladder = lib.find(id,32,32);
        assert(ladder && !ladder->turnable);
        int top = 0;
        for (unsigned i=0; i<ladder->count; ++i)
            for (auto &pt : lib.faces[ladder->first+i].corners)
                top = std::max(top,int(pt[2]));
        assert(top==64*(id==0x874ad6d4615596a5ull ? 14 : 48));
    }
    activeCamera = nullptr;
    lightWidth = oldWidth;
    lightHeight = oldHeight;
    puts("Doors, passage picking, four cardinal facings, pipes, stairs and ladders: OK");
}

int main() {
    checkModelPreference();
    checkAimToggle();
    checkStructureLibrary();
    checkTableLayersAndSpeaker();
    checkDoorsAndStairs();
    checkCameraMotion();
    checkSpeech();
    checkDirectionalViews();
    checkClosedWindoors();
    auto savedCursorFunction = nativeSetCursor;
    nativeSetCursor = captureCursor;
    enabled = true;
    locked = true;
    firstPersonSetCursor(reinterpret_cast<HCURSOR>(7));
    assert(lastCursor == nullptr);
    locked = false;
    firstPersonSetCursor(reinterpret_cast<HCURSOR>(7));
    assert(lastCursor == reinterpret_cast<HCURSOR>(7));
    enabled = false;
    nativeSetCursor = savedCursorFunction;
    assert(nativeMouseFlags(MK_LBUTTON, MK_CONTROL, false) == 9);
    assert(nativeMouseFlags(MK_LBUTTON, MK_SHIFT, false) == 17);
    assert(nativeMouseFlags(MK_RBUTTON, MK_CONTROL | MK_SHIFT, true) == 58);
    // A non-drawable native actor parent owns the rotation. Garment/body
    // children contain no matrix and must inherit it before compositing.
    unsigned char actorTree[432] = {};
    auto put = [&](unsigned offset, unsigned value) { memcpy(actorTree + offset, &value, 4); };
    put(0, 65535);
    put(8, 0x200);
    put(12, 1);
    put(36, unsigned(-4));
    put(44, ~0u);
    float one = 1, negative = -1;
    memcpy(actorTree + 0x90, &one, 4);
    memcpy(actorTree + 0x98, &negative, 4);
    uint16_t firstChild = 1, lastChild = 2;
    memcpy(actorTree + 0xae, &firstChild, 2);
    memcpy(actorTree + 0xb0, &lastChild, 2);
    put(216, 1);
    put(216 + 12, 1);
    put(216 + 36, unsigned(-4));
    put(216 + 44, ~0u);
    std::vector<Sprite> actorSprites;
    std::vector<unsigned char> actorSeen(2);
    walk(actorTree, 1, 2, 0, 0, 0, ~0u, actorSprites, actorSeen, 0);
    assert(actorSprites.size() == 1 && actorSprites[0].lying && actorSprites[0].lyingTurn < -1.5f);
    Camera camera = {640, 480};
    camera.view = {true, 0, 0};
    camera.eyeX = 0;
    camera.eyeY = 0;
    camera.eyeZ = 16;
    activeCamera = &camera;
    auto middle = camera.project(0, -32, 16, 0, 0, ~0u);
    assert(std::abs(middle.x - 319.5f) < .001f && std::abs(middle.y - 239.5f) < .001f);
    camera.view.yaw = 1.570796327f;
    middle = camera.project(32, 0, 16, 0, 0, ~0u);
    assert(std::abs(middle.x - 319.5f) < .001f);
    camera.view.yaw = 0;
    Texture art;
    art.w = art.h = 32;
    art.alpha.assign(1024, 255);
    Batch batch = {&art, {}};
    auto p = [&](float x, float y, float z, float u, float v) { return camera.project(x, y, z, u, v, ~0u); };
    quad(batch, p(-16, -32, 32, 0, 0), p(16, -32, 32, 1, 0), p(16, -32, 0, 1, 1), p(-16, -32, 0, 0, 1));
    unsigned char raw[216] = {};
    *reinterpret_cast<uint64_t *>(raw + 0xc) = 0x12300000001ull;
    Sprite sprite = {raw, -16, -32, -4, 0, ~0u, -1};
    AimHit hit;
    float distance = 1e30f;
    pickTriangles(batch, 0, sprite, camera, hit, distance);
    assert(hit.cid == 0x12300000001ull && std::abs(distance - 32) < .001f);
    art.alpha.assign(1024, 0);
    hit = {};
    distance = 1e30f;
    pickTriangles(batch, 0, sprite, camera, hit, distance);
    assert(!hit.cid);
    batch.vertices.clear();
    quad(batch, p(-16, 4, 32, 0, 0), p(16, -16, 32, 1, 0), p(16, -16, 0, 1, 1), p(-16, 4, 0, 0, 1));
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(v.cz >= 1.249f && std::isfinite(v.x) && std::isfinite(v.y));
    batch.vertices.clear();
    quad(batch, p(-16, 4, 32, 0, 0), p(16, 4, 32, 1, 0), p(16, 4, 0, 1, 1), p(-16, 4, 0, 0, 1));
    assert(batch.vertices.empty());
    enabled = true;
    locked = true;
    lookWindow = reinterpret_cast<HWND>(1);
    for (int turn = 0; turn < 4; ++turn) {
        yaw = turn * 1.570796327f;
        const unsigned ring[] = {'W', 'D', 'S', 'A'};
        for (int index = 0; index < 4; ++index) {
            unsigned key = ring[index];
            MSG down = {};
            down.message = WM_KEYDOWN;
            down.wParam = key;
            HandleFirstPersonMessage(down);
            assert(down.wParam == key && mappedKeys[key] == 1);
            const unsigned directions[] = {1, 2, 4, 8};
            assert(postedMovement.wParam == directions[(index + turn) % 4] &&
                   postedMovement.message == movementStepMessage && down.message == WM_NULL);
            MSG queued = postedMovement;
            HandleFirstPersonMessage(queued);
            assert(queued.message == WM_NULL && !movementStepPending);
            unsigned beforeRelease = postedCount;
            MSG repeat = {};
            repeat.message = WM_KEYDOWN;
            repeat.wParam = key;
            HandleFirstPersonMessage(repeat);
            assert(mappedKeys[key] == 1);
            MSG up = {};
            up.message = WM_KEYUP;
            up.wParam = key;
            HandleFirstPersonMessage(up);
            assert(up.wParam == key && !mappedKeys[key] && !worldMovement);
            assert(postedCount == beforeRelease && up.message == WM_NULL);
            up.message = WM_KEYUP;
            up.wParam = key;
            HandleFirstPersonMessage(up);
            assert(up.message == WM_NULL && !mappedKeys[key]);
        }
    }
    const unsigned compass[] = {1, 3, 2, 6, 4, 12, 8, 9};
    for (unsigned i = 0; i < 8; ++i) {
        assert(cameraMovement(i * .7853981634f, 1, 0) == compass[i]);
        assert(cameraMovement(i * .7853981634f, 0, 1) == compass[(i + 2) % 8]);
        assert(cameraMovement(i * .7853981634f, -1, 0) == compass[(i + 4) % 8]);
        assert(cameraMovement(i * .7853981634f, 0, -1) == compass[(i + 6) % 8]);
    }
    assert(cameraMovement(0, 1, 1) == 3 && cameraMovement(0, 0, 0) == 0);
    yaw = 0;
    mappedKeys['W'] = 1;
    updateWorldMovement();
    for (int i = 0; i < 10; ++i) {
        followMovementYawFromPhysical(1);
        assert(worldMovement == 1);
    }
    // A delayed/native arrow must never become a physical movement key.
    MSG arrow = {};
    arrow.message = WM_KEYDOWN;
    arrow.wParam = VK_DOWN;
    HandleFirstPersonMessage(arrow);
    assert(!mappedKeys[VK_DOWN]);
    followMovementYawFromPhysical(0);
    assert(worldMovement == 0);
    unsigned idlePosts = postedCount;
    yaw = 2.f;
    followMovementYawFromPhysical(0);
    assert(worldMovement == 0 && postedCount == idlePosts);
    for (unsigned direction : compass)
        assert(movementCommand(direction));
    assert(!movementCommand(0));
    assert(nativeMovementCommand("KeyDown W 0 0 100 100"));
    assert(nativeMovementCommand("KeyDown \"W\" 0 0 100 100"));
    assert(nativeMovementCommand("KeyDown \"North\" 0 0 100 100"));
    assert(!nativeMovementCommand("KeyUp \"W\" 0 0 100 100"));
    assert(nativeMovementCommand("KeyDown North 0 0 100 100"));
    assert(nativeMovementCommand(".north"));
    assert(!nativeMovementCommand("KeyUp W 0 0 100 100"));
    assert(!nativeMovementCommand("KeyDown X 0 0 100 100"));
    assert(!nativeMovementCommand("say hi"));
    checkCameraTurns();
    locked = false;
    enabled = false;
    art.alpha.assign(1024, 255);
    sprite.appearance = &art;
    sprite.color = ~0u;
    for (int kind : {21, 22, 23}) {
        sprite.kind = static_cast<unsigned char>(kind);
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        float nearZ = 1e30f, farZ = 0;
        for (auto &v : batch.vertices) {
            nearZ = std::min(nearZ, v.cz);
            farZ = std::max(farZ, v.cz);
        }
        assert(farZ - nearZ >= 15.f);
        for (auto &v : batch.vertices) {
            float worldY = camera.eyeY - v.cz;
            assert(worldY >= sprite.y - .01f && worldY <= sprite.y + 32.01f);
        }
    }
    sprite.kind = 25;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    printf("Computer vertices=%zu\n", batch.vertices.size());
    assert(batch.vertices.size() >= 24 && batch.vertices.size() <= 60);
    for (size_t i = 0; i + 6 < batch.vertices.size(); ++i)
        assert(batch.vertices[i].u == batch.vertices[0].u && batch.vertices[i].v == batch.vertices[0].v);
    sprite.kind = 8;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty() && batch.vertices.size() < 100);
    // A side-facing middle section has only a six-pixel-wide opaque strip.
    // Its UVs must sample that fabric, never the transparent canvas margins.
    Texture narrow;
    narrow.w = narrow.h = 32;
    narrow.alpha.assign(1024, 0);
    for (unsigned y = 0; y < 32; ++y)
        for (unsigned x = 7; x < 13; ++x)
            narrow.alpha[y * 32 + x] = 255;
    seatFabric(narrow, 3);
    assert(narrow.seatUV[0] > 7.f / 32 && narrow.seatUV[2] < 13.f / 32);
    assert(narrow.seatUV[1] < 1.f / 32 && narrow.seatUV[3] > 31.f / 32);
    sprite.kind = 7;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    for (auto &v : batch.vertices)
        assert((v.color >> 24) < 100);
    for (int kind : {27, 28, 29}) {
        sprite.kind = static_cast<unsigned char>(kind);
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        float lowest = 1e30f, highest = -1e30f;
        for (auto &v : batch.vertices) {
            lowest = std::min(lowest, v.cy);
            highest = std::max(highest, v.cy);
        }
        assert(!batch.vertices.empty());
        assert(std::abs(highest - lowest - (kind == 29 ? 18.f : kind == 28 ? 12.f : 8.f)) < .01f);
    }
    sprite.y = -96;
    sprite.x = -16;
    sprite.kind = 31;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    float gateLow = 1e30f, gateHigh = -1e30f;
    for (auto &v : batch.vertices) {
        gateLow = std::min(gateLow, v.cy);
        gateHigh = std::max(gateHigh, v.cy);
    }
    assert(std::abs(gateHigh - gateLow - 48) < .01f);
    sprite.kind = 40;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    float capsuleFront = 1e30f, capsuleBack = -1e30f;
    for (auto &v : batch.vertices) {
        capsuleFront = std::min(capsuleFront, v.cz);
        capsuleBack = std::max(capsuleBack, v.cz);
    }
    assert(std::abs(capsuleBack - capsuleFront - 24) < .01f);
    sprite.kind = 2;
    sprite.panelEdge = 3;
    sprite.appearance = &narrow;
    batch.texture = &narrow;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(v.u > 7.f / 32 && v.u < 13.f / 32);
    sprite.panelEdge = 0;
    sprite.appearance = &art;
    batch.texture = &art;
    sprite.kind = 14;
    sprite.x = -16;
    sprite.y = -92;
    sprite.doorX = -16;
    sprite.doorY = -64;
    sprite.doorW = sprite.doorH = 32;
    footprints = {{-16, -96, 5, 0, 0, 32, 32}};
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    float panelTop = -1e30f;
    for (auto &v : batch.vertices)
        panelTop = std::max(panelTop, v.cy + camera.eyeZ);
    assert(std::abs(panelTop - 27) < .01f);
    sprite.x = 12;
    sprite.y = -96;
    sprite.doorX = -16;
    sprite.doorY = -96;
    footprints = {{16, -96, 5, 0, 0, 32, 32}};
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(std::abs(v.cx - 15.75f) < .01f);
    footprints.clear();
    sprite.x = -16;
    sprite.doorW = sprite.doorH = 0;
    *reinterpret_cast<uint32_t *>(raw + 0xc) = 1;
    sprite.kind = 0;
    sprite.lying = true;
    sprite.lyingTurn = -1.570796327f;
    sprite.y = -96;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    float proneBottom = 1e30f, proneTop = -1e30f;
    float proneNear = 1e30f, proneFar = -1e30f;
    for (auto &v : batch.vertices) {
        proneBottom = std::min(proneBottom, v.cy);
        proneTop = std::max(proneTop, v.cy);
        proneNear = std::min(proneNear, v.cz);
        proneFar = std::max(proneFar, v.cz);
    }
    assert(std::abs(proneBottom - (2 - camera.eyeZ)) < .01f);
    assert(std::abs(proneTop - proneBottom - 32 * .406736643f) < .01f);
    assert(std::abs(proneFar - proneNear - 32 * .913545458f) < .01f);
    // Outdoor sky must survive clipping when it is thousands of pixels away.
    Camera distant = camera;
    distant.view.pitch = 1.570796327f;
    distant.clipDepth = 16384;
    activeCamera = &distant;
    batch.vertices.clear();
    quad(batch, distant.project(-4096, -4096, 4120, 0, 0, ~0u), distant.project(4096, -4096, 4120, 1, 0, ~0u),
         distant.project(4096, 4096, 4120, 1, 1, ~0u), distant.project(-4096, 4096, 4120, 0, 1, ~0u));
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(std::isfinite(v.x) && std::isfinite(v.y) && v.cz > 4000);
    activeCamera = &camera;
    sprite.lying = false;
    sprite.kind = 0;
    sprite.plane = -6;
    sprite.lava = true;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6); // One continuous surface; no walls between liquid cells.
    bool recessed = false;
    for (auto &v : batch.vertices)
        if (std::abs(v.cy + camera.eyeZ + 3) < .01f)
            recessed = true;
    assert(recessed);
    camera.view.pitch = .65f;
    sprite.plane = -5;
    sprite.lava = false;
    sprite.rock = true;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    bool tallRock = false;
    for (auto &v : batch.vertices)
        if (std::abs(v.cy * std::cos(camera.view.pitch) + v.cz * std::sin(camera.view.pitch) + camera.eyeZ -
                     128) < .01f)
            tallRock = true;
    assert(tallRock);
    Texture rockArt;
    rockArt.w = rockArt.h = 32;
    rockArt.alpha.assign(1024, 0);
    for (unsigned y = 3; y < 30; ++y)
        for (unsigned x = 3; x < 30; ++x)
            rockArt.alpha[y * 32 + x] = 255;
    sprite.appearance = &rockArt;
    batch.texture = &rockArt;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices) {
        assert(v.u > 3.f / 32 && v.u < 30.f / 32);
        assert(v.v > 3.f / 32 && v.v < 30.f / 32);
    }
    // A tall wall lamp hangs below the ceiling, clear of the floor.
    Texture lamp;
    lamp.w = lamp.h = 32;
    lamp.alpha.assign(1024, 0);
    for (unsigned y = 2; y < 30; ++y)
        for (unsigned x = 14; x < 18; ++x)
            lamp.alpha[y * 32 + x] = 255;
    camera.view.pitch = 0;
    sprite.rock = false;
    sprite.kind = 16;
    sprite.plane = -4;
    sprite.x = -16;
    sprite.y = -92;
    sprite.doorX = -16;
    sprite.doorY = -64;
    sprite.doorW = sprite.doorH = 32;
    footprints = {{-16, -96, 5, 0, 0, 32, 32}};
    sprite.appearance = &lamp;
    batch.texture = &lamp;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(v.cy + camera.eyeZ >= 1.99f);
    assert(std::abs(batch.vertices.front().cy + camera.eyeZ - 46) < .01f);
    sprite.doorW = sprite.doorH = 0;
    // The native S footprint still chooses the south wall even though the
    // upright N texture is at the opposite end of the same tile.
    Texture nativeLamp;
    nativeLamp.w = nativeLamp.h = 32;
    nativeLamp.rgba.assign(1024 * 4, 0);
    lamp.alpha.assign(1024, 0);
    for (unsigned y = 0; y < 4; ++y)
        for (unsigned x = 3; x < 29; ++x) {
            lamp.alpha[y * 32 + x] = 255;
            nativeLamp.rgba[((28 + y) * 32 + x) * 4 + 3] = 255;
        }
    sprite.y = -96;
    sprite.appearance = &nativeLamp;
    sprite.viewAppearance = &lamp;
    footprints = {{-16, -128, 5, 0}, {-16, -64, 5, 0}};
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    assert(std::abs(batch.vertices.front().cz - 64.25f) < .01f);
    assert(batch.vertices[0].v < batch.vertices[2].v && batch.vertices[0].y < batch.vertices[2].y);
    sprite.viewAppearance = nullptr;
    footprints.clear();
    Texture openArt;
    openArt.w = openArt.h = 32;
    openArt.alpha.assign(1024, 0);
    for (unsigned y = 29; y < 32; ++y)
        for (unsigned x = 0; x < 32; ++x)
            openArt.alpha[y * 32 + x] = 255;
    for (unsigned y = 25; y < 32; ++y)
        for (unsigned x = 0; x < 2; ++x)
            openArt.alpha[y * 32 + x] = 255;
    camera.view.pitch = 0;
    sprite.rock = false;
    sprite.kind = 1;
    sprite.plane = -4;
    sprite.windowDoor = true;
    sprite.doorOpen = true;
    sprite.panelEdge = 1;
    sprite.appearance = &openArt;
    batch.texture = &openArt;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    unsigned raised = 0;
    for (auto &v : batch.vertices)
        if (v.cy + camera.eyeZ > 1)
            ++raised;
    assert(raised > 0 && raised <= 3); // Only the jamb rises; the open guide stays down.
    sprite.windowDoor = false;
    sprite.doorOpen = false;
    sprite.panelEdge = 0;
    sprite.kind = 17;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(!batch.vertices.empty());
    for (auto &v : batch.vertices)
        assert(std::abs(v.cy + camera.eyeZ - 1.f) < .01f);
    // Looking squarely through a glass cell must draw its front once,
    // rather than stacking its hidden back/top/internal faces over the view.
    sprite.kind = 6;
    sprite.plane = -5;
    sprite.x = -16;
    sprite.y = -96;
    sprite.appearance = &art;
    batch.texture = &art;
    batch.vertices.clear();
    footprints.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    for (auto &v : batch.vertices)
        assert((v.color >> 24) == unsigned((sprite.color >> 24)*cellGlassOpacity));
    sprite.kind = 7;
    sprite.axis = 5;
    sprite.panelEdge = 1;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    for (auto &v : batch.vertices)
        assert((v.color >> 24) == unsigned((sprite.color >> 24)*grilleOpacity));
    sprite.axis = sprite.panelEdge = 0;
    assert(adjustedLight(0,lightLift)==0 && adjustedLight(1,lightLift)==1);
    assert(std::abs(adjustedLight(.5f,lightLift)-.56f)<.0001f);
    // Ordinary chairs stay a single upright sprite, without extruded sides.
    sprite.kind = 51;
    sprite.plane = -4;
    sprite.x = -16;
    sprite.y = -96;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    // A charger rests on the received table surface, even as a flat sprite.
    sprite.kind = 53;
    sprite.x = -16;
    sprite.y = -96;
    sprite.appearance = &art;
    batch.texture = &art;
    sprite.supportZ = 12.25f;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    for (auto &v : batch.vertices)
        assert(v.cy + camera.eyeZ >= 12.24f);
    sprite.supportZ = 0;
    footprints.clear();
    sprite.kind = 1;
    sprite.doubleDoor = true;
    sprite.axis = 2;
    sprite.doorX = 0;
    sprite.doorY = -96;
    sprite.doorW = 64;
    sprite.doorH = 32;
    batch.vertices.clear();
    ::sprite(batch, sprite, camera);
    assert(batch.vertices.size() == 6);
    for (auto &v : batch.vertices) {
        assert(std::abs(v.cx - 16) < .01f);
        assert(v.v >= .5f);
        assert(v.cy + camera.eyeZ >= -.01f && v.cy + camera.eyeZ <= 48.01f);
    }
    sprite.doubleDoor = false;
    // Upright models keep their own world direction instead of turning with
    // the camera: the front artwork stays on the south-facing front plane and
    // the back is plain casing, not the front pixels repeated mirrored.
    {
        Texture solid;
        solid.w = solid.h = 32;
        solid.alpha.assign(1024, 255);
        bodyTexel(solid);
        const float bodyU = solid.bodyU, bodyV = solid.bodyV;
        auto worldOf = [&](const Vertex &v, const Camera &cam) {
            float cy = std::cos(cam.view.yaw), sy = std::sin(cam.view.yaw);
            float dx = v.cx * cy + v.cz * sy, dy = v.cx * sy - v.cz * cy;
            return std::array<float, 3>{cam.eyeX + dx, cam.eyeY + dy, cam.eyeZ + v.cy};
        };
        camera.view = {true, 0, 0};
        camera.eyeX = 0;
        camera.eyeY = 0;
        sprite = {raw, -16, -96, -4, 0, ~0u, -1};
        sprite.appearance = &solid;
        sprite.kind = 21;
        batch.texture = &solid;
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        size_t n = batch.vertices.size();
        const Vertex &front = batch.vertices[n - 6], &frontRight = batch.vertices[n - 5],
                     &frontBottom = batch.vertices[n - 4];
        assert(front.u == 0 && frontRight.u == 1 && frontBottom.v == 1);
        assert(front.x < frontRight.x && front.y < frontBottom.y);
        auto art = worldOf(front, camera);
        auto artRight = worldOf(frontRight, camera);
        auto artBottom = worldOf(frontBottom, camera);
        assert(std::abs(art[1] - (-69.f)) < .01f); // Front plane at the feet line.
        assert(std::abs(artRight[0] - 16.f) < .01f && std::abs(artRight[2] - 32.f) < .01f);
        assert(std::abs(artBottom[2]) < .01f);
        // Turning the camera alone never moves or turns the model: whatever
        // the view direction, the cabinet's front stays on the same world plane.
        for (float yaw : {0.f, 0.4f, -0.4f, 0.7f, -0.7f}) {
            camera.view = {true, yaw, 0};
            float fx = std::sin(yaw), fy = -std::cos(yaw), rx = std::cos(yaw), ry = std::sin(yaw);
            camera.eyeX = 0;
            camera.eyeY = 0;
            sprite.x = fx * 80 - rx * 20 - 16;
            sprite.y = fy * 80 - ry * 20 - 16;
            batch.vertices.clear();
            ::sprite(batch, sprite, camera);
            assert(batch.vertices.size() == n);
            auto turned = worldOf(batch.vertices[n - 6], camera);
            assert(std::abs(turned[0] - sprite.x) < .01f && std::abs(turned[1] - (sprite.y + 27.f)) < .01f &&
                   std::abs(turned[2] - 32.f) < .01f);
        }
        // Looking south at a cabinet from behind shows its plain casing back
        // at the rear plane, never the front artwork mirrored.
        camera.view = {true, 3.141592654f, 0};
        camera.eyeX = 0;
        camera.eyeY = 0;
        sprite.x = -16;
        sprite.y = 32;
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        bool frontShown = false, casingBack = false;
        float backY = 1e9f;
        for (auto &v : batch.vertices) {
            if (v.u == 0.f || v.u == 1.f)
                frontShown = true;
            if (v.u == bodyU && v.v == bodyV) {
                casingBack = true;
                backY = std::min(backY, worldOf(v, camera)[1]);
            }
        }
        assert(!frontShown);
        assert(casingBack && std::abs(backY - 37.f) < .01f); // feet (59) - thickness (22)
        // From the south the same cabinet shows its front artwork.
        camera.view = {true, 0, 0};
        camera.eyeY = 100;
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        n = batch.vertices.size();
        const Vertex &southFront = batch.vertices[n - 6];
        assert(southFront.u == 0 && southFront.x < batch.vertices[n - 5].x);
        auto southArt = worldOf(southFront, camera);
        assert(std::abs(southArt[1] - 59.f) < .01f && southArt[2] > 31.9f);
        // Directional consoles keep their map direction: the canonical front
        // faces that way and is hidden from behind, where only casing shows.
        camera.view = {true, 0, 0};
        camera.eyeX = 0;
        camera.eyeY = 0;
        sprite = {raw, -16, -96, -4, 0, ~0u, -1};
        sprite.appearance = &solid;
        sprite.kind = 25;
        for (int dir : {1, 2, 3, 4}) {
            sprite.axis = static_cast<unsigned char>(dir);
            batch.texture = &solid;
            batch.vertices.clear();
            ::sprite(batch, sprite, camera);
            bool shown = false;
            for (auto &v : batch.vertices)
                if ((v.u == 0.f && v.v == 0.f) || (v.u == 1.f && v.v == 0.f))
                    shown = true;
            // 1 = south-facing (camera in front); 2/3/4 face north/east/west,
            // away from the camera at the origin.
            assert(shown == (dir == 1));
        }
        sprite.axis = 0;
        // The chair's shown frame follows the player's side while the chair
        // keeps its own facing (S = 0, N = 1, E = 2, W = 3).
        assert(directionViewIndex(0, 0, 100, 0, 0) == 0);  // facing S, player in front
        assert(directionViewIndex(0, 0, -100, 0, 0) == 1); // facing S, player behind
        assert(directionViewIndex(1, 0, -100, 0, 0) == 0); // facing N, player in front
        assert(directionViewIndex(1, 0, 100, 0, 0) == 1);  // facing N, player behind
        assert(directionViewIndex(1, 100, 0, 0, 0) == 2);  // facing N, player to the east
        assert(directionViewIndex(1, -100, 0, 0, 0) == 3); // facing N, player to the west
        assert(directionViewIndex(2, 100, 0, 0, 0) == 0);  // facing E, player in front
        assert(directionViewIndex(2, -100, 0, 0, 0) == 1); // facing E, player behind
        assert(directionViewIndex(3, -100, 0, 0, 0) == 0); // facing W, player in front
        assert(directionViewIndex(3, 100, 0, 0, 0) == 1);  // facing W, player behind
        // Embedded chair direction frames match the geometry hints.
        assert(std::size(directionHints) > 100 && std::size(directionFrameOffsets) % 4 == 0);
        for (auto &hint : directionHints) {
            assert(hint.group * 4 + 3 < std::size(directionFrameOffsets));
            auto g = std::lower_bound(std::begin(geometryHints), std::end(geometryHints), hint.hash,
                                      [](const GeometryHint &a, uint64_t b) { return a.hash < b; });
            assert(g != std::end(geometryHints) && g->hash == hint.hash && (g->kind == 9 || g->kind == 51));
        }
        for (unsigned offset : directionFrameOffsets)
            assert(offset == 0xffffffffu || size_t(offset) + 1024 * 4 <= std::size(directionPixels));
        // Wall north faces and wall-mounted panels seen while looking south
        // are not mirrored: their artwork still reads left-to-right.
        camera.view = {true, 3.141592654f, 0};
        camera.eyeX = 0;
        camera.eyeY = 0;
        sprite = {raw, -16, 32, -5, 0, ~0u, -1};
        sprite.appearance = &solid;
        sprite.kind = 5;
        batch.texture = &solid;
        footprints.clear();
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        n = batch.vertices.size();
        assert(n >= 24 && batch.vertices[n - 5].u == 0 && batch.vertices[n - 6].u == 1);
        assert(batch.vertices[n - 5].x < batch.vertices[n - 6].x);
        footprints = {{-16, 32, 5, 0, 0, 32, 32}};
        camera.view = {true, 3.141592654f, -.25f};
        sprite = {raw, -16, 32, -4, 0, ~0u, -1};
        sprite.appearance = &solid;
        sprite.kind = 14;
        batch.texture = &solid;
        batch.vertices.clear();
        ::sprite(batch, sprite, camera);
        assert(batch.vertices.size() == 6);
        assert(batch.vertices[0].u == 1 && batch.vertices[1].u == 0);
        assert(batch.vertices[1].x < batch.vertices[0].x);
        footprints.clear();
        camera.view = {true, 0, 0};
        camera.eyeX = 0;
        camera.eyeY = 0;
    }
    assert(std::size(lavaFrames) > 0 && std::size(rockFrames) > 0 && std::size(naturalFrames) > 0);
    ID3DBlob *compiled = nullptr, *errors = nullptr;
    HRESULT shaderResult =
        D3DCompile(lightingShaderSource, strlen(lightingShaderSource), nullptr, nullptr, nullptr, "main",
                   "ps_2_0", D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, &compiled, &errors);
    if (errors) {
        printf("Shader: %s\n", static_cast<const char *>(errors->GetBufferPointer()));
        errors->Release();
    }
    assert(SUCCEEDED(shaderResult));
    if (compiled)
        compiled->Release();
    puts("Distant sky, recessed lava, cave height and D3D9 lighting shader: OK");
    puts("Movement press/repeat/release in all four camera directions: OK");
    puts("Camera turns in place, strafe correction and key release: OK");
    puts("Camera smoothing, scrolling, diagonal steps, stops and discontinuities: OK");
    puts("Runechat above moving speakers, stacked lines, pitch and tile fallback: OK");
    puts("Directional DMI views: cat, humanoid, robot, held item and diagonal facing: OK");
    puts("First-person projection, near clipping and alpha-aware aiming: OK");
}
