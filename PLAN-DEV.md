# UB3EAO RS918 N96K — план развития (v1.0, пересмотрен 2026-11-28)

**Продукт:** UB3EAO RS918 N96K **v1.0** — сборка на базе доработок **Nizar (3V8MN)** для
UHSDR 2.9.48: приём 96 кГц / передача 12 кГц с целочисленными преобразованиями, расширенный
ЦОС-тракт и UI. Строка продукта — `v1.0-ub3eao`; числовая версия UHSDR — 2.9.48 (сохранена
только для EEPROM/логики версий, не менять). **Автор — UB3EAO**, соавторы — [docs/CREDITS.md](docs/CREDITS.md).
**Аппаратная цель:** mcHF / RS-918 (STM32F407, 1 МБ flash; загрузчик UHSDR 5.0.4).
**База:** upstream UHSDR 2.9.48 (`ae93edf6`) + Nizar (тег `nizar-baseline`) + патчи P0–B7.
**Сборка:** только **GCC 9.3.1** (xPack 9.3.1-1.3). GCC 15.2.1 собирает, но прошивка
зависает на железе после стартового экрана — запрещён для релизов.
**Политика git:** работаем **только в `main`**, без параллельных ветвей; коммиты — по темам.
**Релиз v1.0:** сборка GCC 9.3.1 — default `312 128 Б`, Build `Nov 28 2026 - 18:28:58`;
пакет `release/v1.0` → `UB3EAO-RS918-N96K-v1.0.zip`; annotated-тег **`v1.0`** на релизном
коммите; прежние GCC15-теги v1.0–v1.2 удалены. Документы обновлены без git-коммитов — коммит
и тег ставит lead при финализации.

## 1. Решения (2026-11-28, утверждено)

1. **FreeDV удаляется полностью** — vendor `drivers/freedv`, флаги `--freedv`/`--full`,
   интеграция, UI, меню, тесты, документация. Из сборок остаётся default (+ опционально O3).
2. **Batch 1+2 (B7) вносится в main** — безопасные бэкпорты upstream 2.12.2 и CAT-фиксы форка.
3. **Остальное — резерв v2.0:** convolution RX-фильтр, SITOR-B/NAVTEX, Hellschreiber, FAT32,
   high-prio PTT, крупные фичи 2.12.2. Сейчас не разрабатываем.
4. **Репозитории/рабочая папка очищены** под новый план; ветки/worktrees/старые GCC15-релизы
   удалены (архив и `_backup` не трогались).
5. **Версия:** релиз — **v1.0** (`v1.0-ub3eao`); после успешного стенда B8 — **v1.1**
   (строка продукта `v1.1-ub3eao`), не раньше.

## 2. Этапы

| Этап | Статус | Содержание | Приёмка |
|---|---|---|---|
| **B7.1** | ✅ | Batch 1: `ea89ed28` шаги 1/10 МГц; `80c00c6d` спектр (маркеры/UB); `ec7311b5` DSP-маска; `9e65dc72`+`fd3a36e6` защита EEPROM signature; CAT-фиксы форка (`f86fd1e` bc/BCD/offset) + `325462c5` BlockAck | GCC9 build, host tests, diff-ревью |
| **B7.2** | ✅ | Batch 2: `91ebcaff` RTTY uninit; остальные пункты либо уже были (`59219f3f`), закрыты иначе (`04512483`), либо не применимы к Nizar-UI (`03e9fca3`, `d651e279`, FM squelch `f64d4229` — в резерв) | GCC9 build, host tests |
| **B7.3** | ✅ | Python3 `hex2dfu`/`intelhex` (upstream 2.12.2, байт-в-байт) + генерация `.dfu` в `build.py`; build-config gate (`tools/check_build_config.py` + baseline, шаг CI) | `.dfu` создаётся, DfuSe/CRC32 валидны; CI-гейт PASS |
| **B7.4** | ✅ | Полное удаление FreeDV (код/vendor/флаги/UI/docs), сохранение численных EEPROM enum | default build PASS, host tests, нет `--freedv/--full` |
| **B7.5** | ✅ | Документы/планы под v1.0; чек-лист/тест-план; пакет `release/v1.0` (только default + rollback + bootloader) | docs согласованы; SHA256SUMS пакета |
| **v1.0** | ✅ | Релиз: сборка GCC 9.3.1 (default **312 128 Б**, Build `Nov 28 2026 - 18:28:58`; host-тесты **1743/0/3**), тег **`v1.0`**, пакет `release/v1.0` | CI green, SHA256SUMS, annotated-тег v1.0 |
| **B8** | ⏳ | Стенд на железе: H1/H2/H3/H5/H13, EEPROM save/reload (#1675), CAT (BCD/offset/bc), шаги 1/10 МГц, маркеры спектра, DSP-маска | чек-лист PASS/PASS с замечаниями |
| **v1.1** | ⏳ | После успешного стенда B8: `v1.1-ub3eao`, тег `v1.1`, релизный пакет default, CI-gated | CI green, release SHA |

## 3. B7 — состав изменений (main)

| # | Источник | Что сделано | Файлы |
|---|---|---|---|
| 1 | upstream `ea89ed28` | шаги 1 МГц/10 МГц достижимы | `ui_driver.c` |
| 2 | upstream `80c00c6d` | маркеры/UB спектра, `wfall_line` uint32, force_update | `ui_spectrum.c` |
| 3 | upstream `ec7311b5` | DSP-маска: нулевая маска → полный список, DSP OFF всегда есть | `audio_driver.h`, `ui_configuration.c`, `uhsdr_main.c` |
| 4 | upstream `9e65dc72`+`fd3a36e6` | #1675: не писать signature с RAM-cache, bulk с 2-го байта, unaligned page write | `config_storage.c`, `serial_eeprom.c`, `ui_configuration.c` |
| 5 | fork `f86fd1e` | CAT: `bc` на команду, BCD-валидация SET_FREQ, signed translate offset, общий helper | `cat_driver.c` |
| 6 | upstream `325462c5` | `CatDriver_BlockAck`: инициализация `c` | `cat_driver.c` |
| 7 | upstream `91ebcaff` | RTTY: uninitialized bool/byte при пустом DPLL/буфере | `rtty.c` |
| 8 | upstream 8d3b2379… | Python3 `hex2dfu`+`intelhex`, `.dfu` в `build.py` | `mchf-eclipse/support/hex2dfu/`, `tools/build.py` |
| 9 | — | удаление FreeDV целиком | `drivers/freedv/**`, build/Makefile/docs |

## 4. Качество и проверки

- Сборка: `python tools/build.py firmware --build-dir build --force` (GCC9) — PASS;
- Host: `python tests/run_all.py` — PASS (1743 проверка, 0 failed, 3 known);
- Warning-гейт: 50 = baseline (all-сборка; firmware 46) — обновление baseline не требуется;
- CI: Docker pinned GCC 9.3.1, host tests + firmware + verify_artifacts;
- Build-config gate: `tools/check_build_config.py` + `tests/build_config_known_breakage.txt` —
  6 опций / 17 известных сбоев, шаг в job `docker-build` (B7.3);
- Пакет: только `default` (+ rollback original Nizar GCC9 + bootloader known-good); SHA256SUMS;
- Печатные чек-лист/сводка — B6-era, пересобрать из docs/CHECKLIST.md и docs/CHANGES.md (вне релиза).

## 5. Резерв v2.0 (не разрабатываем сейчас)

| Тема | Оценка | Примечание |
|---|---|---|
| Convolution RX-фильтр | XL | заменяет Гильберт/FIR в 12k-домене; +54 КБ RAM/+44 КБ flash (256), CCM почти полон; нужен DSP-стенд и ре-валидация всех 46 фильтров Nizar |
| SITOR-B/NAVTEX RX | M/L | 783 строки DSP + glue, ~28 КБ RAM; порт на Nizar audio-путь |
| Hellschreiber / FAT32 writer | M/XL | в форке не подключено к прошивке; отдельная R&D |
| high-prio PTT | M | b568eef1 + #1754; аудит TX/PTT |
| FreeDV | ❌ | **исключён решением 2026-11-28** (не резерв) |

## 6. Cleanup (выполнено 2026-11-28)

- Удалены merged-ветки `b3-b4`, `b4`, `b5`, `nizar-review` (локально; remote — после push).
- Удалены worktrees `_diag/*`, каталог `_diag`; удалён reference-клон `_audit/refs/josevega-uhsdr`.
- Удалены каталоги прежних GCC15-релизов (v1.0–v1.2) и `release/diag` (невалидны/устарели);
  затем заново собран пакет `release/v1.0` (v1.0, GCC 9.3.1).
- Удалены прежние GCC15-теги v1.0–v1.2 и заменены новым annotated-тегом `v1.0`.
- Оставлены: оригинальный архив (read-only), `_backup`, пакет v1.0, audit-отчёты.

## 7. Ссылки

- [docs/STATUS.md](docs/STATUS.md) — текущий статус;
- [docs/CHANGES.md](docs/CHANGES.md) — сводка «было → стало → плюсы»;
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — история;
- [docs/PATCHES.md](docs/PATCHES.md) — каталог патчей;
- [_audit/dev/gap-upstream-safe.md](../_audit/dev/gap-upstream-safe.md), [gap-fork-custom.md](../_audit/dev/gap-fork-custom.md) — обоснование B7;
- [docs/BUILD.md](docs/BUILD.md), [docs/CI.md](docs/CI.md), [docs/CHECKLIST.md](docs/CHECKLIST.md),
  [docs/TESTPLAN.md](docs/TESTPLAN.md), [docs/RELEASE.md](docs/RELEASE.md), [docs/CREDITS.md](docs/CREDITS.md);
- [docs/PERFORMANCE.md](docs/PERFORMANCE.md) — разбивка работ по быстродействию (P0–P4, топ-5 low-risk);
- [docs/LAYOUT.md](docs/LAYOUT.md) — структура проекта, P2-улучшения, что не трогать;

