# RusFIK — Azur Promilia (Android) — PC-стиль KiboTL

Репозиторий обновлений Android-патча и приложения **RusFIK** для игры Azur Promilia (JP, `com.Yostar.AzurpromiliaJP`, ресурсы 36345832).

## Скачать

Последний релиз: https://github.com/Kuroshy/RusFIK-AzurPromiliaAndroid/releases/latest

- **RusFIK-AzurPromilia.apk** — приложение-русификатор (v2.1.0, versionCode 4). Ставится на телефон, нужен Shizuku. Внутри: кнопки «Установить перевод», «Вернуть оригинал», «Проверить обновления» (скачивает патч с GitHub).
- **android_patch.zip** — Android-патч: `patch.json` + `new_strings.bin.gz` + `lang_redirect.bin.gz` + 4 бандла (Onest Regular, Onest Bold, Noto Serif SemiBold, русский Static UI).

## Как это работает

Приложение проверяет последний релиз этого репозитория, скачивает `android_patch.zip`, сверяет SHA-256 файлов и сохраняет патч. При установке пул строк и языковая таблица пересобираются прямо на телефоне из оригиналов, а шрифты/Static UI копируются в папку игры. Оригиналы сохраняются в `/sdcard/Download/AzurRU_backup` (включая `jp_fonts/`).

Требования: ресурсы игры 36345832 (клиент 1.0.0.13), Shizuku.

Источник перевода и шрифтов: https://github.com/KiboTL/text (релиз v1.0-3219598).

## Обновление патча (для автора)

1. Взять новый релиз KiboTL (`https://github.com/KiboTL/text/releases`), пересобрать текст (пул/язык) и при необходимости шрифты/Static UI в Android-бандлы.
2. Сформировать `patch.json` + ассеты и упаковать в `android_patch.zip`.
3. Создать новый GitHub Release (например, тег `vX.Y-XXXX-androidN`) и прикрепить `android_patch.zip` (и новый APK при изменении приложения).
4. Пользователям достаточно нажать в приложении «Проверить обновления» → «Установить перевод».
