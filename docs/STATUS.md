# RS918 N96K-Pro — статус проекта

**Обновлено:** 2026-11-28 (B7): в main внесены безопасные бэкпорты upstream 2.12.2 и CAT-фиксы,
FreeDV удалён полностью, добавлены Python3 hex2dfu и генерация .dfu, выполнен cleanup; документы
комплекта обновлены под B7 (B7.5).
**Ветка продукта:** main, HEAD **ce4ee17b** = B7 Batch 1+2 (`dc0f351e`) + полное удаление FreeDV
и Python3 `.dfu` (`ce4ee17b`). Тулчейн — **GCC 9.3.1 обязателен** (GCC 15.2.1 собирает и проходит
тесты, но прошивка зависает на железе после стартового экрана).
**Пакет:** только `default` (312 128 Б) + rollback оригинальной Nizar GCC9 + known-good bootloader
5.0.4; финализирует lead (🔄). B7-прошивка на железе ещё не проверялась — следующий шаг стенд B8.
**FreeDV:** ❌ **исключён из продукта полностью** (решение 2026-11-28); в резерв v2.0 не входит.

Легенда: ✅ сделано · 🔄 в процессе · ⏳ план · ⛔ блок · ❌ исключено.

## 1. Сводка статусов

| Область | Статус | Итог / ссылка |
|---|---|---|
| B7 Batch 1+2 (`dc0f351e`) | ✅ сделано | 7 точечных бэкпортов/фиксов в 10 файлах (+121/−70): шаги 1/10 МГц, спектр-маркеры, DSP-маска, защита EEPROM signature (#1675), CAT bc/BCD/signed offset, BlockAck, RTTY uninit; GCC9 default PASS |
| B7 — удаление FreeDV (`ce4ee17b`) | ✅ сделано | vendor 193 файла (4,07 MiB) + freedv_uhsdr + тестовые данные; флаги --freedv/--full, N96K_FREEDV/N96K_FULL_BUILD/FDV_ARM_MATH; UI/меню/маркеры; −5,2 MiB и −158 881 строка; цифровые EEPROM-значения сохранены |
| B7 — Python3 tooling (`ce4ee17b`) | ✅ сделано | hex2dfu/intelhex приведены к upstream 2.12.2 (Python 3, байт-в-байт); build.py генерирует fw-mchf.dfu (DfuSe 1.1a, CRC32 проверен); build-config gate — tools/check_build_config.py + baseline (6 опций, 17 известных сбоев), шаг CI |
| B7 — cleanup (2026-11-28) | ✅ сделано | локальные ветки b3-b4/b4/b5/nizar-review, worktrees _diag/*, reference-клон _audit/refs/josevega-uhsdr, GCC15-релизы release/v1.0–v1.2 и release/diag удалены; архив/_backup/пакет/отчёты сохранены |
| B7.5 — документы | ✅ сделано | STATUS/CHANGES/CHANGELOG/PATCHES/README/BUILD/CI/SAFETY/TESTPLAN/CHECKLIST/RELEASE/LIBS + PLAN-DEV под B7; docs/FREEDV.md удалён |
| Пакет bench B7 (default) | 🔄 финализирует lead | release/bench-2026-11-27: default 312 128 (Build `Nov 28 2026 - 17:11:42`) + rollback Nizar GCC9 317 644 + bootloader 5.0.4 31 620; .bin/.hex/.dfu, build-summary/warnings, SHA256SUMS |
| B8 — стенд на железе | ⏳ следующий шаг | EEPROM save/reload (#1675), CAT BCD/offset/bc, шаги 1/10 МГц, маркеры спектра, DSP-маска; H1/H2/H3/H5/H13 (docs/CHECKLIST.md) |
| v1.3 | ⏳ план | по результатам стенда: версия n96kp4, тег, release-пакет default, CI-gated (docs/RELEASE.md) |
| Резерв v2.0 | ⏳ план | convolution RX-фильтр, SITOR-B/NAVTEX, Hellschreiber/FAT32, high-prio PTT, крупные фичи 2.12.2 |
| FreeDV | ❌ исключён | решение 2026-11-28: не продукт и не резерв; сборок/флагов/документации больше нет |
| CI/Docker | ✅ сделано (GCC 9.3.1) | Dockerfile pinned xPack 9.3.1-1.3 (SHA256), host-tests + firmware + warning-гейт 50 + verify_artifacts (reference 312 128); живой прогон — при следующем push |
| Публикация | ✅ история | <https://github.com/kramskois-boop/RS918-N96K-Pro>; PR #1/#2 merged; Actions PASS (исторические, GCC15-era) |
| Локальный Docker | ⛔ блок | Docker на машине разработки не установлен; воспроизводимость даёт CI |
| Прежние релизы/пакеты | ⚠️ история | v1.0–v1.2 и GCC15-пакеты невалидны (зависают); B6-пакет GCC9 (Build 14:55:12) заменяется B7-пакетом |

## 2. B7 — что вошло в main

### 2.1. Batch 1+2 — безопасные бэкпорты upstream 2.12.2 (`dc0f351e`)

| # | Источник | Что исправлено | Что даёт |
|---|---|---|---|
| 1 | upstream ea89ed28 | шаги перестройки 1/10 МГц недостижимы: idx_limit ограничивал T_STEP_100KHZ_IDX | Шаги 1 МГц и 10 МГц снова доступны (EEPROM-диапазон шага и раньше допускал idx 10) |
| 2 | upstream 80c00c6d | маркеры спектра: old_iq_freq_mode = ts.dmod_mode вместо ts.iq_freq_mode; неинициализированные индексы в циклах CW/DIGI; lptr uint16 вместо uint32 | Маркеры CW/RTTY/BPSK корректны и не «пляшут», водопад без ложных строк |
| 3 | upstream ec7311b5 (субпатч) | нулевая/битая DSP-маска из EEPROM оставляла только «DSP OFF» | Все DSP-режимы доступны, «DSP OFF» есть всегда; полный refactor UiDriver_UpdateDSPmode — v1.3 |
| 4 | upstream 9e65dc72+fd3a36e6 (#1675) | запись var 0 (EEPROM_ZERO_LOC) из RAM-cache затирала байты signature I2C EEPROM; bulk писал с 0-го байта; unaligned page write | Настройки/калибровки/band memory не портятся при сохранении (EEPROM 24xx1025 в RS-918); EEPROM_FIRST_UNUSED=525 не менялся |
| 5 | fork f86fd1e | CAT: bc не сбрасывался на команду (NOOP/неизвестная отвечала длиной/байтами предыдущей); невалидные BCD-нибблы молча давали «частоту ниоткуда»; unsigned translate offset wrap в 4,3 ГГц | Корректные ответы на каждую команду, BCD-валидация SET_FREQ, signed translate offset с guard; без фантомных ACK |
| 6 | upstream 325462c5 (by-catch) | CatDriver_BlockAck: uint8_t c без инициализации, результат GetData не проверялся | Надёжный clone-ACK |
| 7 | upstream 91ebcaff | RTTY: неинициализированные bool/byte при пустом DPLL/буфере | RTTY-модулятор без UB |

Проверки: `python tools/build.py all` (GCC 9.3.1) — PASS; host-тесты 1741 PASS / 0 failed / 3 known;
warnings: all 50 (baseline), firmware 46. Diff-ревью и gap-анализ: _audit/dev/gap-upstream-safe.md.

### 2.2. Удаление FreeDV (`ce4ee17b`)

- Удалён vendor `mchf-eclipse/drivers/freedv/**` (193 файла, 4,07 MiB), интеграция
  `freedv_uhsdr.c/.h`, `freedv_test_data.c`, `misc/test_fdmdv.c`, `support/codec2*`; UI/меню/клавиши
  FreeDV, маркеры спектра 875/2125 Гц, поля layout BER/SNR, профайлер.
- Из сборки убраны `--freedv`/`--full`, defines `N96K_FREEDV`/`N96K_FULL_BUILD`/`FDV_ARM_MATH`;
  `files.mak` — 533 → 477 единиц трансляции; `IS_SMALL_BUILD` сохранён.
- Экономия: −5,2 MiB исходников, −158 881 строка; default: 312 160 → **312 128 Б** (−32),
  RAM 42 392 → **42 344** (−48), CCM 63 476 → **63 464** (−12); bootloader не изменился (32 416).
- Числовые значения `digital_modes_t` и раскладка EEPROM **не менялись** (0=none, 1=RTTY,
  2=BPSK; EEPROM_FIRST_UNUSED=525); golden-тесты EEPROM PASS.
- Осталось: буферный пул альтернативного NR (`mmb`/`NR_Buffer`, 8 192 Б CCM) — это не FreeDV;
  цифровые значения защищены комментарием «reserved (FreeDV removed)».
- **Внимание при обновлении:** EEPROM, сохранённый opt-in FreeDV-сборкой (v1.2/B4: 1=FreeDV,
  2=RTTY, 3=BPSK), теперь читается иначе — один раз заново выбрать DigiMode (или Load Defaults).

### 2.3. Python3 tooling и `.dfu` (`ce4ee17b`)

- `mchf-eclipse/support/hex2dfu` (hex2dfu.py + intelhex) приведены к upstream UHSDR 2.12.2
  **байт-в-байт**; конвертер работает на Python 3 (Windows: `python`, Linux/CI: `python3`).
- `tools/build.py` после `objcopy -O ihex` вызывает конвертер и создаёт `fw-mchf.dfu`
  (DfuSe 1.1a, 1 target/1 element, CRC32 сходится); генерация best-effort — при сбое сборка
  продолжается с предупреждением. Ручной запуск:
  `python3 mchf-eclipse/support/hex2dfu/hex2dfu.py build/fw-mchf.hex out.dfu`.
- Ограничение апстрима (сборкой не используется): в `intelhex/bench.py`/`test.py` остались
  py2-остатки; рабочий путь конвертации проверен end-to-end.

### 2.4. Cleanup (2026-11-28)

- Удалены локальные merged-ветки `b3-b4`, `b4`, `b5`, `nizar-review` (remote — после push),
  worktrees `_diag/*`, reference-клон `_audit/refs/josevega-uhsdr`.
- Удалены устаревшие GCC15-релизы `release/v1.0–v1.2` и `release/diag`; сохранены исходный
  архив, `_backup`, текущий bench-пакет и audit-отчёты.
- Git-теги (`nizar-baseline`, `cleanup-done`, `v1.0–v1.2`, upstream) не удалялись — это история.

### 2.5. Документы (B7.5)

- Обновлены под B7: STATUS, CHANGES, CHANGELOG, PATCHES, PLAN-DEV, README, BUILD, CI, SAFETY,
  TESTPLAN, CHECKLIST, RELEASE, LIBS, CONTRIBUTING; удалён `docs/FREEDV.md`.
- FreeDV/`--freedv`/`--full` убраны из активных разделов; история B4/v1.2 помечена «удалено в B7».

## 3. Текущее состояние

### 3.1. ✅ Сделано
- B7.1 (Batch 1+2), B7.2 (RTTY), B7.3 (tooling/.dfu), B7.4 (FreeDV removal) — в main (ce4ee17b).
- Сборки GCC 9.3.1: default, O3, bootloader — PASS; host-тесты 1741; warning-гейт OK.
- Cleanup веток/worktrees/refs/GCC15-релизов; документы приведены к составу B7.

### 3.2. 🔄 В процессе
- Пакет `default` для стенда: собирает/финализирует lead (release/ в этой задаче не менялся).
- Живой CI-прогон с GCC 9.3.1 — при следующем push в main.
- `build-config-check` (sweep отключённых опций) — отдельная задача B7 в работе (вне `ce4ee17b`).

## 4. План: B8 → v1.3 → резерв v2.0

### 4.1. B8 — стенд на железе (следующий шаг, docs/CHECKLIST.md)
1. Прошивка default (Build `Nov 28 2026 - 17:11:42`, Firmware 2.9.48-n96kp3, bootloader 5.0.4):
   загрузка, UI, отсутствие зависания; альтернативно — DFU (.dfu).
2. EEPROM save/reload: несколько циклов сохранить/выключить/включить — калибровки, меню,
   band memory на месте (#1675).
3. CAT (Hamlib/WSJT-X/HRD): смена/опрос частоты; неверные BCD-кадры не меняют QRG и не дают
   старый ответ; signed translate offset в DIG-IQ; clone-ACK.
4. Шаги 1 МГц/10 МГц доступны; маркеры спектра CW/RTTY/BPSK корректны; DSP-маска: список
   NR/NOTCH/PEAK не залипает на DSP OFF (в т.ч. после Load Defaults).
5. Прежние H1 (TX-границы), H2 (TX-аудио), H3 (CW-R/USB), H5 (USB), H13 (тачскрин/NR).
6. H7/H8 (ADC-clip/RF-гейн), H12/VID-PID — по решению lead.

### 4.2. v1.3 (после успешного стенда)
- Версия `n96kp4`, тег, release-пакет только default (+ rollback + bootloader), CI-gated;
  печатные PDF собрать из обновлённых CHECKLIST/CHANGES (вне B7.5).

### 4.3. Резерв v2.0 (не разрабатывается сейчас)

| Тема | Оценка | Примечание |
|---|---|---|
| Convolution RX-фильтр | XL | замена Гильберта/FIR в 12k-домене; +54 КБ RAM / +44 КБ flash (256), CCM почти полон; нужен DSP-стенд и ревалидация 46 фильтров Nizar |
| SITOR-B/NAVTEX RX | M/L | ~783 строки DSP + glue, ~28 КБ RAM; порт на Nizar audio-путь |
| Hellschreiber / FAT32 | M/XL | в форке не подключено к прошивке; отдельная R&D |
| high-prio PTT | M | b568eef1 + #1754; аудит TX/PTT |
| Крупные фичи 2.12.2 | L | #1664, #1744, 700D/squelch и др. — только точечно после стенда |
| FreeDV | ❌ | исключён решением 2026-11-28 (не резерв) |

## 5. Цифры (GCC 9.3.1, -O2)

| Конфигурация | fw-mchf.bin | RAM static | CCM | warnings | Build (System Info) |
|---|---|---|---|---|---|
| default | **312 128 Б** (свободно 670 912) | 42 344 (свободно 88 728) | 63 464 (свободно 2 072) | 46 (all 50 = baseline) | `Nov 28 2026 - 17:11:42` |
| O3 (--opt-level O3) | **411 520 Б** | 42 388 | 63 464 | 46 | `Nov 28 2026 - 17:12:33` |

- Загрузчик: GCC9 all-сборка — **32 416 / 32 768 Б** (CI, в пакет не входит); в пакете —
  known-good 5.0.4 = 31 620 Б (прошивать только при необходимости).
- Host-тесты: **1741 PASS / 0 failed / 3 known**; warning-гейт: 50 = baseline (firmware 46).
- verify_artifacts: reference fw-mchf.bin = **312 128**; единиц трансляции firmware — 477.
- Источник: build-b7/, build-b7-o3/, build-final-gcc9/ (build-summary.json, warnings.log).

Сравнение с B6 (GCC 9.3.1, Build `Nov 27 2026 - 14:55:12`): default 312 216 → 312 128 (−88),
RAM 42 392 → 42 344 (−48), CCM 63 476 → 63 464 (−12); O3 412 536 → 411 520 (−1 016),
RAM 42 436 → 42 388 (−48); warnings O3 50 → 46. B6-числа — история; FreeDV (555 608) и full
(561 720) больше не собираются.

Исторические GCC15-числа (323 304/567 040/573 088/428 236, 73 warnings) **невалидны**: такие
прошивки зависают на железе после splash — на железо только GCC 9.3.1.

## 6. Ограничения и риски
- **B7 на железе не проверялся:** EEPROM save/reload (#1675), CAT BCD/offset, маркеры спектра,
  DSP-маска, шаги 1/10 МГц — приёмка только на стенде B8.
- **EEPROM от opt-in FreeDV-сборок:** после прошивки default один раз заново выбрать DigiMode
  (иначе 1/2/3 читаются как RTTY/BPSK/неизвестно).
- **UI:** на экране выбора модуляции 480×320 клавиш стало 13 вместо 15 (2 пустые позиции сетки).
- **Пакет не финализирован:** SHA256SUMS/README — за lead; печатные PDF в пакете — B6-era,
  пересобрать при v1.3 (вне B7.5).
- **Локальный Docker** не установлен; воспроизводимость — GitHub Actions.
- **F1/PA (история):** первые ~50 мс TX без программной КСВ-защиты; watchdog IWDG выключен;
  F1 — возможные ложные foldback-trip на фронте TX (стенд).
- Known issues (3): iir_3k (мёртвый код), 2 placeholder Zoom FFT.
- Полевых испытаний (этап C) не было; 96k-панорама/VSWR/загрузчик на железе — впереди.

## 7. Ссылки
- Репозиторий: <https://github.com/kramskois-boop/RS918-N96K-Pro>
- CI: <https://github.com/kramskois-boop/RS918-N96K-Pro/actions>
- Документы: [PLAN-DEV.md](../PLAN-DEV.md), [docs/CHANGES.md](CHANGES.md),
  [docs/CHANGELOG.md](CHANGELOG.md), [docs/PATCHES.md](PATCHES.md), [docs/RELEASE.md](RELEASE.md),
  [docs/CI.md](CI.md), [docs/BUILD.md](BUILD.md), [docs/SAFETY.md](SAFETY.md),
  [docs/TESTPLAN.md](TESTPLAN.md), [docs/CHECKLIST.md](CHECKLIST.md), [docs/LIBS.md](LIBS.md),
  [docs/BOOTLOADER.md](BOOTLOADER.md), [docs/VSWR.md](VSWR.md), [docs/CREDITS.md](CREDITS.md),
  [docs/GITHUB.md](GITHUB.md).
- Аудит/отчёты (вне репозитория): E:\harnet\sdr 11\_audit\REPORT.md, _audit/parts/,
  _audit/dev/ (b7-freedv-removal, b7-tooling-hex2dfu, gap-upstream-safe, nizar-audit, cleanup и др.).

## 8. Правила обновления статуса
1. Статус меняет lead или владелец этапа; документ синхронизируется с docs/CHANGELOG.md и
   docs/PATCHES.md.
2. Все цифры — только из build-summary.json/проверочных сборок/CI; если сборка не выполнялась —
   писать «не проверено», а не предполагаемое значение.
3. «Сделано» = код в main + сборка/тесты PASS; «на железе не было» указывается отдельно.
4. **Артефакты для железа — только GCC 9.3.1.** Сборки GCC 15.2.1 (и любые другие) допускаются
   как проверка компиляции, но не как прошивка/релиз/пакет: на железе они зависают после splash.
   Числа GCC15-сборок должны быть помечены «GCC15, невалидно».
5. FreeDV исключён из продукта; в активные разделы документов его не добавлять (только история
   с пометкой «удалено в B7»).
