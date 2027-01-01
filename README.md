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

## Иконки приложений

Иконка — размытый арт игры с крупными буквами языка (без рамок и надписей):

| RU | EN |
|---|---|
| ![RU](docs/icon_ru.png) | ![EN](docs/icon_en.png) |

---

# English

**RusFIK — Azur Promilia (Android) — KiboTL PC-style patches**

Update repository for the **RusFIK** Android patches and apps for Azur Promilia (JP client, `com.Yostar.AzurpromiliaJP`, resource version 36345832). Russian and English KiboTL translations are available.

## Download

Latest release: https://github.com/Kuroshy/RusFIK-AzurPromiliaAndroid/releases/latest

- **RusFIK-AzurPromilia-RU.apk** — Russian app (package `ru.rusfik.azurpromilia`, v2.3.0, versionCode 6, requires Shizuku).
- **RusFIK-AzurPromilia-EN.apk** — English app (package `ru.rusfik.azurpromilia.en`, installs alongside the RU app, full English UI, v2.3.0, versionCode 6, requires Shizuku).
- **android_patch.zip** — Russian Android patch (KiboTL v1.0-3219598).
- **android_patch_en.zip** — English Android patch (same Onest/Noto Serif fonts, English Static UI).

## How it works

The app checks the latest release of this repository, downloads its own patch (`android_patch.zip` for RU, `android_patch_en.zip` for EN), verifies SHA-256 of all files and stores it. When installing, the string pool and language table are rebuilt **on the phone** from the original game files, while the fonts and Static UI bundles are copied into the game folder. Originals are backed up to `/sdcard/Download/AzurRU_backup` (including `jp_fonts/`). The translation language is baked into each build; you can keep both RU and EN apps installed and switch the installed game language via the Install translation button.

Requirements: game resources 36345832 (client 1.0.0.13), Shizuku.

Translations and fonts source: https://github.com/KiboTL/text (release v1.0-3219598).

## App icons

Each icon is the blurred game artwork with large language letters (no frames or extra text):

| RU | EN |
|---|---|
| ![RU](docs/icon_ru.png) | ![EN](docs/icon_en.png) |
