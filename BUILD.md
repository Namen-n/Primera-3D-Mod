# Как собрать Primera 3D v0.1.1

Готовая сборка для игроков доступна в [Releases](https://github.com/Namen-n/Primera-3D-Mod/releases/tag/v0.1.1). Эти шаги нужны для изменения кода или самостоятельной сборки.

## Подготовка

Нужны Windows x64, Git, Python 3.11 и Visual Studio 2022 Build Tools с C++ для x86/x64 и Windows SDK. Целевая архитектура мода — x86. Компилятору нужен 64-разрядный процесс из-за размера графических данных. Ресурсы берутся из публичного репозитория [SpaceStation220/Primera](https://github.com/SpaceStation220/Primera/tree/756b2da5568a2cc42aa68a8c1c3b505f83e68a93). Сам сервер для сборки и тестов не нужен.

Откройте PowerShell в пустой папке. Если уже распаковали исходники, пропустите первую команду и подставьте имя своей папки в `Set-Location`.

```powershell
git clone --branch v0.1.1 --depth 1 https://github.com/Namen-n/Primera-3D-Mod.git Primera-3D-Mod
git clone --filter=blob:none --no-checkout https://github.com/SpaceStation220/Primera.git Primera
git -C Primera sparse-checkout set icons modular_bandastation
git -C Primera checkout --detach 756b2da5568a2cc42aa68a8c1c3b505f83e68a93
Set-Location Primera-3D-Mod
$env:PRIMERA_ROOT = (Resolve-Path ..\Primera).Path
py -3.11 -m venv ..\primera-venv
$env:PRIMERA_PYTHON = (Resolve-Path ..\primera-venv\Scripts\python.exe).Path
& $env:PRIMERA_PYTHON -m pip install -r requirements.txt Pillow==11.1.0
```

Вместо Visual Studio можно использовать LLVM для Windows x64 и подготовленные xwin библиотеки CRT и Windows SDK для x86. Для релиза использованы clang-cl 20.1.8, LLD и llvm-rc. Укажите в переменной `PRIMERA_LLVM_DIR` папку с подкаталогом `bin`, а в `PRIMERA_XWIN_DIR` папку с подкаталогами `crt` и `sdk`. Если установлен Visual Studio C++, скрипт отдаёт ему приоритет.

## Сборка и проверка

Выполняйте команды в том же окне по очереди. При ошибке остановитесь и проверьте вывод команды.

```powershell
.\build.cmd
.\check_first_person.cmd
& $env:PRIMERA_PYTHON .\test_tools.py
& $env:PRIMERA_PYTHON .\check_asset_geometry.py
& $env:PRIMERA_PYTHON .\package_release.py
```

Результаты — `bin\scene_probe.dll`, `bin\launch.exe` и архив `package\Primera-3D.zip`. Запуск описан в [README](README.md). Программа проверяет хеши установленного BYOND по файлу [compatibility.json](compatibility.json). В архив не входят BYOND, сервер, пользовательские настройки и журналы.

## Что менять

- Камера и ввод находятся в `first_person.cpp`, отрисовка в `volume.cpp`. После изменения только C++ можно использовать `.\build.cmd --code-only` при наличии уже сгенерированных данных.
- `compile_geometry.py` читает графику из `icons` и `modular_bandastation`, создаёт заголовки C++ и вызывает генераторы ракурсов и 3D-моделей. `views.rc` встраивает оба индекса в DLL. Генерация GLB не требует запуска игры.
- Исходные описания объектов находятся в `models/primera.json` и `models/machinery.json`. Геометрию задают `structure_meshes.py`, `structure_parts.py`, `machinery_meshes.py`, `door_meshes.py` и `station_devices.py`. После их изменения выполните полную сборку. Подробнее в [описании рендера](docs/RENDERING.md).
- При распространении изменённой сборки обновите ссылки на исходники, дату и описание изменений. Сохраните [авторство](AUTHORS.md), [лицензию кода](LICENSE) и [условия для графики](THIRD_PARTY.md).
