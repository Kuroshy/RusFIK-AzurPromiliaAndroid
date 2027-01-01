# RusFIK — Azur Promilia (Android) — PC-стиль KiboTL

Репозиторий обновлений Android-патчей и приложения **RusFIK** для игры Azur Promilia (JP, `com.Yostar.AzurpromiliaJP`, ресурсы 36345832). Доступны русский и английский переводы KiboTL.

## Скачать

Последний релиз: https://github.com/Kuroshy/RusFIK-AzurPromiliaAndroid/releases/latest

- **RusFIK-AzurPromilia.apk** — приложение-русификатор (v2.2.0, versionCode 5). Ставится на телефон, нужен Shizuku. Кнопки: «Установить перевод», «Вернуть оригинал», «Проверить обновления» (скачивает патч с GitHub), «Язык перевода» (Русский / English).
- **android_patch.zip** — русский Android-патч.
- **android_patch_en.zip** — английский Android-патч (те же шрифты Onest/Noto Serif, английский Static UI).

## Как это работает

Приложение проверяет последний релиз этого репозитория, скачивает `android_patch.zip` (RU) или `android_patch_en.zip` (EN), сверяет SHA-256 файлов и сохраняет патч. При установке пул строк и языковая таблица пересобираются прямо на телефоне из оригиналов, а шрифты/Static UI копируются в папку игры. Оригиналы сохраняются в `/sdcard/Download/AzurRU_backup` (включая `jp_fonts/`).

Требования: ресурсы игры 36345832 (клиент 1.0.0.13), Shizuku.

Источник переводов и шрифтов: https://github.com/KiboTL/text (релиз v1.0-3219598).

## Обновление патчей (для автора)

1. Взять новый релиз KiboTL (`https://github.com/KiboTL/text/releases`) для нужного языка, пересобрать текст (пул/язык) и при необходимости шрифты/Static UI в Android-бандлы.
2. Сформировать `patch.json` + ассеты и упаковать в `android_patch.zip` (RU) или `android_patch_en.zip` (EN).
3. Прикрепить архив(ы) к GitHub Release (и новый APK при изменении приложения).
4. Пользователям достаточно нажать в приложении «Проверить обновления» → «Установить перевод».
