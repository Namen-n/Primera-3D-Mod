# Сторонние компоненты и ресурсы

## Графика в Primera 3D v0.1.0

Источник графики — [SpaceStation220/Primera, версия 756b2da](https://github.com/SpaceStation220/Primera/tree/756b2da5568a2cc42aa68a8c1c3b505f83e68a93). Вклад авторов Primera, BandaStation, /tg/station и других проектов отражён в [истории исходных файлов](https://github.com/SpaceStation220/Primera/commits/756b2da5568a2cc42aa68a8c1c3b505f83e68a93/) и [ASSET_CREDITS.txt](ASSET_CREDITS.txt). В этом файле собраны уведомления из каталогов графики и модулей Primera с постоянными ссылками на оригиналы. Он охватывает и ресурсы, которые не используются в каждой сборке.

29 декабря 2026 года для этой адаптации извлечены кадры DMI, подготовлены таблицы направлений и участки текстур, объединены слои фона, созданы объёмные формы и значок из кадра игрового вида. Лицензия на производную графику повторяет лицензию соответствующего оригинала. По [правилам Primera](https://github.com/SpaceStation220/Primera/blob/756b2da5568a2cc42aa68a8c1c3b505f83e68a93/README.md#license) по умолчанию это [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

Особые условия действуют для графики Goonstation из [модуля космоподов](https://github.com/SpaceStation220/Primera/blob/756b2da5568a2cc42aa68a8c1c3b505f83e68a93/modular_bandastation/spacepods/CREDITS.md), перенесённой через ParadiseSS13/Paradise и ss220-space/Paradise. Файлы `pods.dmi`, `pod_construction.dmi`, `pod_parts.dmi` и `ship.dmi` и производная от них графика подпадают под [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). Их можно использовать только в некоммерческих целях. Для графики из `modular_bandastation/turfs/icons` см. [отдельное уведомление](https://github.com/SpaceStation220/Primera/blob/756b2da5568a2cc42aa68a8c1c3b505f83e68a93/modular_bandastation/turfs/icons/attributions.txt).

## BandaStation / SS220 и /tg/station

Основной источник игровых DMI, палитр, parallax, лавы и правил структуры мира: [ss220club/Bandastation](https://github.com/ss220club/Bandastation), происходящий от /tg/station. Ресурсы не созданы этим рендерером. Компилятор классификации читает их из отдельно указанного рабочего дерева.

В upstream README указаны AGPL v3 для современного кода, GPL v3 для старого кода и отдельные исключения. Для assets, включая иконки и звуки, указан CC BY-SA 3.0, если для конкретного ресурса не оговорено иное. Смотрите [upstream README, раздел LICENSE](https://github.com/ss220club/Bandastation#license), исходный LICENSE и индивидуальные уведомления авторов. Этот файл фиксирует происхождение, а не заменяет индивидуальные лицензии ресурсов.

Сгенерированные заголовки содержат производные данные, в том числе сами пиксели. Собранная DLL тоже встраивает часть этих ресурсов. Поэтому бинарный релиз требует сохранения атрибуции/лицензий соответствующих assets и проверки исключений; одной копии AGPL для всех данных недостаточно. Исходный exporter по умолчанию такие файлы не копирует.

Текстуры GLB и листы сравнения в `models/` используют кадры из локальной
SpaceStation220/Primera (ревизия `756b2da`). Источник для каждого типа указан в
`models/primera.json` или `models/machinery.json`. При распространении файлов учитывайте уведомления
авторов исходных DMI в этом проекте.

## BYOND

DreamSeeker, byondcore.dll и byondwin.dll — сторонние бинарные компоненты. Мод их не распространяет и не меняет на диске. Пользователь устанавливает поддерживаемую версию отдельно. Имена экспортов, RVA и наблюдаемая раскладка структур используются для совместимости с конкретной сборкой и не являются официальным стабильным SDK.

## Авторство проекта

Создатель этого мода — [TheSameEli](https://www.twitch.tv/thesameeli). См. [AUTHORS.md](AUTHORS.md). Это указание относится к проекту мода и не заменяет авторство сторонних ресурсов.

Встроенная музыка и серверное дополнение удалены; текущая сборка не содержит пользовательских аудиофайлов.

## Инструменты

Pillow используется для сборки ресурсов; Python и Visual Studio Build Tools/Windows SDK устанавливаются отдельно. Windows/D3D9/D3DCompiler — системные зависимости. Никаких копий этих инструментов исходный пакет не содержит.
