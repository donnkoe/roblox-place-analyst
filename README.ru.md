![Roblox Place Analyst](media/banner.png)

[![Stars](https://img.shields.io/github/stars/donnkoe/roblox-place-analyst?style=flat)](https://github.com/donnkoe/roblox-place-analyst/stargazers) [![Release](https://img.shields.io/github/v/release/donnkoe/roblox-place-analyst)](https://github.com/donnkoe/roblox-place-analyst/releases/latest) [![Tests](https://github.com/donnkoe/roblox-place-analyst/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/donnkoe/roblox-place-analyst/actions/workflows/test.yml) [![MIT](https://img.shields.io/badge/license-MIT-158677)](LICENSE) [![Install via Skills CLI](https://img.shields.io/badge/install-skills_CLI-146c94)](#установка) [![Release downloads](https://img.shields.io/github/downloads/donnkoe/roblox-place-analyst/total)](https://github.com/donnkoe/roblox-place-analyst/releases)

**От ссылки на Roblox до первой проверки в Studio.** Сравни решения игроков, подбери модели и составь план собственного прототипа.

[Скачать интерактивный отчёт Hideout](https://github.com/donnkoe/roblox-place-analyst/releases/download/v0.6.0/Hideout.html) · [Установка](#установка) · [English](README.md)

![Иллюстрация наблюдений в Hideout и идея теста](media/hideout.gif)

**Найдёт ли игрок топливо без маркера?** В отчёте есть таймкоды обычного забега, сравнение трёх игр, три модели и план теста для двух игроков. GIF иллюстрирует наблюдения из предыдущего разбора. Интерфейс HTML на английском.

## Галерея

| Пример | Что проверить |
|---|---|
| [Hideout](examples/hideout-v03.ru.md) | Когда игрок видит вывеску |
| [Четыре игры](examples/four-games.ru.md) | Какие решения определяют основной цикл |
| [Beacon Run](examples/island.md) | Как прилив влияет на выбор маршрута |
| [Проверка модели](media/demo.gif) | Какие ссылки на ассеты повторяются |

## Интерактивный отчёт · v0.6

Скачай HTML и открой в браузере с JavaScript. Интернет нужен для внешних ссылок и загрузки миниатюр Roblox. Печать включает все разделы. При перезагрузке отметки задач сбрасываются. Для сборки из корня репозитория понадобится Python 3.10+.

```sh
python roblox-place-analyst/scripts/report.py examples/hideout.json --cover media/pine-creek.png --out report.html
```

Для сравнения передай JSON в UTF-8 из `roblox.py --batch`. Для карточек добавь `--models models.json --previews` с результатом `roblox.py --models`. По одним метаданным нельзя восстановить решения игрока. [Добавь наблюдения и этапы своего прототипа](roblox-place-analyst/references/interactive.md), чтобы получить схему и задачи с критериями проверки.

### Другие агенты

В команде установки можно выбрать `-a codex`, `-a claude-code` или `-a cursor`. На Windows проверены пути установки Skills CLI и запуск скриптов Python. Диалоги с Claude Code и Cursor не проверялись. Доступ к браузеру и Studio зависит от среды.

> «У меня маленький остров. Нравится Natural Disaster Survival. Что проверить до покупки моделей?»
>
> Положи батарею у лодочной станции. К маяку ведут короткий пирс и длинная тропа по гребню. Дай сигнал о приливе до развилки. Успеет ли игрок сам сменить маршрут?

## Что нового в v0.4

[Отчёт по четырём играм](examples/four-games.ru.md) · [Результаты двух версий](examples/benchmark-v04.json) · [Список контрольных игр](tests/place_ids.json)

Передай до 25 публичных ссылок или ID одним запросом. Для сравнения моделей с кадром нужен Pillow. Для локальной проверки источников достаточно Python.

```sh
python -B roblox-place-analyst/scripts/roblox.py --batch 126585979330205 125039473548047 94217045453265 72297563441708
python -B roblox-place-analyst/scripts/match.py --image-id 138238208677416 --roi 0,48,237,157 --models tractor --free --no-scripts
python -B roblox-place-analyst/scripts/evidence.py roblox-place-analyst/examples/evidence.json
python -B tests/benchmark.py
```

- В пакетном режиме порядок сохраняется, сбои отдельных ссылок видны отдельно.
- Для локального кадра замени `--image-id 138238208677416` на `--reference frame.png` и укажи координаты объекта. Изображение остаётся на компьютере. В Roblox отправляется общий поисковый запрос. Похожие модели нужно проверить по форме и назначению.
- В файле наблюдений укажи первоисточники и время появления зон. Утилита проверит ссылки на источники внутри набора и построит схему Mermaid. Пунктир показывает только порядок наблюдений.
- Если подключена Roblox Studio, можно попросить сравнить с выбранным открытым проектом без редактирования.

Проверка по 20 названиям измеряет место ожидаемого ID в поиске, включая неудачные запросы. Поиск зависит от даты и доступности Roblox. Точность распознавания механик и происхождения ассетов оценивается отдельно.

## Установка

Если установлены Node.js и npx, выполни команду в папке проекта.

```sh
npx skills add donnkoe/roblox-place-analyst --skill roblox-place-analyst -a codex
```

Или скопируй папку [roblox-place-analyst](roblox-place-analyst) в `.agents/skills/` своего проекта. Открой новый чат Codex.

## Как пользоваться

```text
$roblox-place-analyst Natural Disaster Survival
```

Можно уточнить задачу.

- «Найди паки деревьев для острова. Покажи, какие использовал автор, если есть подтверждение. Подбери бесплатные аналоги без скриптов».
- «Сравни две игры по времени до первого осмысленного выбора. Какую механику я смогу проверить за выходные?»
- «Вот изображение моей карты. Где лучше показать игроку цель и куда поставить укрытие?»
- «Проверь мой .rbxlx локально. Какие ID повторяются и в каких ветках встречаются скрипты?»

Получишь единый отчёт на языке запроса. В нём будут путь игрока, карта, интерфейс, анимации, прогрессия, модели с прямыми ссылками, предлагаемая архитектура и порядок тестов. Подтверждённые факты, предположения, похожие ассеты и пробелы отмечаются отдельно.

## Короткие ссылки и видео в v0.3

Вставь публичную ссылку Roblox с `type=ExperienceDetails` после имени скилла. Утилита также принимает её целиком в кавычках через `--place`. Она удаляет метки отслеживания и проверяет совпадение названия, описания и идентификаторов на Roblox. Если результат неоднозначен, проверь предложенные варианты. Приватные приглашения не поддерживаются.

Для локального видео установи дополнительные библиотеки в виртуальном окружении. Укажи свою запись и новую папку для каждого запуска.

```sh
python -m pip install --only-binary=:all: -r roblox-place-analyst/requirements-video.txt
python -B roblox-place-analyst/scripts/video.py session.mp4 --out overview
python -B roblox-place-analyst/scripts/video.py session.mp4 --start 41.3 --end 41.62 --every-frame --out arrival
```

Сканер записывает метрики каждого декодированного кадра в CSV. В режиме `--every-frame` он также раскладывает все кадры по листам с номерами и временем. Для анализа интерфейса есть обрезка `--roi x,y,ширина,высота` и выгрузка `--png`. Полнота визуального разбора зависит от просмотренных листов. Для онлайн-видео агент проверяет доступные кадры через плеер и отмечает интервалы. [Тест на Hideout](examples/hideout-v03.ru.md).

## Проверка без интернета

Нужен Python 3.10 или новее. Сторонних библиотек нет. Выполни команду из корня репозитория.

```sh
python -B roblox-place-analyst/scripts/roblox.py --inspect examples/island.rbxmx
```

Ожидаемый результат на учебном файле — пять объектов, один ModuleScript и два уникальных ID. Локальная команда читает XML до 64 МиБ, пропускает исходники Luau и не отправляет файл в сеть. Поддерживаются .rbxmx и .rbxlx. Бинарные .rbxm и .rbxl потребуется экспортировать в XML.

## Данные Roblox

```sh
python -B roblox-place-analyst/scripts/roblox.py --search "Natural Disaster Survival"
python -B roblox-place-analyst/scripts/roblox.py --place 189707
python -B roblox-place-analyst/scripts/roblox.py --models "classic trees pack" --free --no-scripts
```

Онлайн-команды отправляют Roblox название, публичный ID или поисковые слова. Не передавай приватные ссылки. Скрипт возвращает данные JSON, отчёт составляет агент. При сбоях смотри поле `errors`. Доступ к видео зависит от инструментов агента.

Фильтры проверяют первые десять результатов по метаданным. Перед импортом проверь зависимости и вложенные скрипты в отдельном проекте. Сходство моделей не доказывает происхождение пака. Скилл не извлекает закрытые скрипты, не покупает модели и не меняет проект.

[Лицензия MIT](LICENSE) относится к коду и материалам скилла. У ассетов Roblox свои условия использования.
