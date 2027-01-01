# RusFIK — Azur Promilia (Android) — PC-стиль KiboTL

Репозиторий обновлений Android-патчей и приложений **RusFIK** для игры Azur Promilia (JP, `com.Yostar.AzurpromiliaJP`, ресурсы 36345832). Два отдельных приложения: **RU** и **EN**.

## Скачать

Последний релиз: https://github.com/Kuroshy/RusFIK-AzurPromiliaAndroid/releases/latest

- **RusFIK-AzurPromilia-RU.apk** — русское приложение (пакет `ru.rusfik.azurpromilia`, v2.3.0, versionCode 6, Shizuku).
- **RusFIK-AzurPromilia-EN.apk** — английское приложение (пакет `ru.rusfik.azurpromilia.en`, ставится рядом, v2.3.0, versionCode 6, Shizuku).
- **android_patch.zip** — русский Android-патч (KiboTL v1.0-3219598).
- **android_patch_en.zip** — английский Android-патч (те же шрифты Onest/Noto Serif, английский Static UI).

## Как это работает

Приложение проверяет последний релиз репозитория, скачивает свой патч (`android_patch.zip` для RU, `android_patch_en.zip` для EN), сверяет SHA-256 файлов и сохраняет его. При установке пул строк и языковая таблица пересобираются прямо на телефоне из оригиналов, а шрифты/Static UI копируются в папку игры. Оригиналы сохраняются в `/sdcard/Download/AzurRU_backup` (включая `jp_fonts/`). Язык зашит в сборку; приложения RU и EN можно держать одновременно и переключать установленный язык кнопкой «Установить перевод».

Требования: ресурсы игры 36345832 (клиент 1.0.0.13), Shizuku.

Источник переводов и шрифтов: https://github.com/KiboTL/text (релиз v1.0-3219598).

## Обновление патчей (для автора)

1. Взять новый релиз KiboTL для нужного языка, пересобрать текст (пул/язык) и при необходимости шрифты/Static UI в Android-бандлы.
2. Сформировать `patch.json` + ассеты и упаковать в `android_patch.zip` (RU) или `android_patch_en.zip` (EN).
3. Прикрепить архив(ы) к новому GitHub Release (и новые APK при изменении приложения).
4. Пользователям достаточно нажать «Проверить обновления» → «Установить перевод».
