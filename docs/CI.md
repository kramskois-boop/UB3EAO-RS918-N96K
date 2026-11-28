# CI и воспроизводимая сборка (Docker)

> N96K P2-2 + релизная автоматизация B1. Этот документ описывает
> автоматические проверки репозитория **UB3EAO RS918 N96K**: сборку прошивки в
> Docker с зафиксированным тулчейном **GCC 9.3.1**, хост-тесты ЦОС-таблиц и упаковку
> GitHub Release. С B7 продукт собирается **только в default-конфигурации** (FreeDV/Codec2
> удалён), опциональная `-O3`-сборка локальная и в CI не входит. Настройка собственного
> remote и первый push — см. [GITHUB.md](GITHUB.md). Обычная сборка без Docker — [BUILD.md](BUILD.md).

---

## 1. Что и зачем проверяется

| Проверка | Где | Что ловит |
|---|---|---|
| Хост-тесты ЦОС-таблиц | `tests/run_all.py` | несоответствие `numTaps`/`numStages` длинам таблиц, nan/inf и нулевые коэффициенты, таблицы IQ-фильтров, отсутствие файла фильтра в `files.mak` (регрессия P0-2), инварианты версии/продукта, карту EEPROM, инварианты VSWR/PA (P0-4/A1); сейчас **1743 проверка, 0 failed, 3 known** |
| Сборка прошивки | `docker build .` | что дерево собирается фиксированным **GCC 9.3.1** **с нуля**; проверяются `fw-mchf`/`bl-mchf`, бюджеты flash/RAM/CCM, reference-размер. **GCC 15.2.1 не годится:** его прошивки на железе зависают после splash (см. §4) |
| Генерация `.dfu` | `tools/build.py` (в образе) | после `objcopy -O ihex` вызывается Python3 `hex2dfu` (upstream 2.12.2) и создаются `fw-mchf.dfu`/`bl-mchf.dfu` (DfuSe 1.1a); генерация best-effort — при сбое сборка не падает (см. §4.1). В артефакты CI `.dfu` пока не выгружается |
| Предупреждения компилятора | `tools/check_warnings.py` + `tests/warnings-baseline.txt` | новые/усилившиеся предупреждения GCC и линкера относительно baseline (warning-гейт); baseline — **50 предупреждений, 16 текстов**, исчезновение известных предупреждений допускается |
| Отключённые опции сборки (B7.3) | `tools/check_build_config.py` + `tests/build_config_known_breakage.txt` | bitrot выключенных `#define` в `uhsdr_board*.h`: каждая отключённая boolean-опция перекомпилируется с `-D<OPTION>` для зависящих от неё TU (`-fsyntax-only`); новый/исчезнувший известный сбой валит job (build-config gate, §5.4) |
| Артефакты | `docker/verify_artifacts.py` | наличие `.elf/.bin/.hex/.map`, `build-summary.json`, размеры в бюджетах (reference `fw-mchf.bin` — **312 128 Б**), `SHA256SUMS.txt` |
| Публикация релиза | job `release` + `tools/release.py` | полнота состава `release/vX`, формат `SHA256SUMS.txt`, тело GitHub Release из `RELEASE-NOTES.md`; только на push тега `v*` |

GitHub Actions (`.github/workflows/build.yml`) запускает это тремя job'ами:
`host-tests` (чистый Python, быстро), `docker-build` (образ + артефакты + build-config гейт +
warning-гейт) и `release` (только на тег `v*`: упаковка и GitHub Release).

---

## 2. Требования к окружению

**Для хост-тестов** (то, что нужно в 99% случаев):

* Python **3.8+**, только стандартная библиотека — `pip install` не нужен;
* ничего больше: тесты не компилируют и не запускают прошивку.

**Для Docker-сборки:**

* Docker **20.10+** (используется `docker build`, BuildKit желателен);
* ~2.5 ГБ на образ (базовый Ubuntu + тулчейн xPack + объектные файлы);
* интернет при первой сборке: скачивается архив тулчейна (размер не измерялся локально;
  слой кэшируется в Actions cache);
* процессор: сборка «с нуля» ~30–60 с на 4+ ядрах (локально `-j8` — около 40 с, см. BUILD.md §2).

---

## 3. Хост-тесты

Запуск из корня репозитория (или из любого каталога — путь определяется
относительно `tests/run_all.py`):

```bash
python3 tests/run_all.py
```

Коды возврата: **0** — всё в порядке (KNOWN/SKIP не считаются ошибкой),
**1** — есть FAIL, **2** — не удалось запустить сам тест (нет `mchf-eclipse/`
и т.п.). Ключ `--verbose` печатает имена запускаемых модулей.

Что проверяется (модули в `tests/`; счётчики — B7, `ce4ee17b`):

| Модуль | Проверки |
|---|---|
| `check_filters.py` — 485 (+1 known) | все `arm_fir_*`/`arm_iir_lattice_*` дескрипторы в `mchf-eclipse/drivers/audio/filters/*.c`: `numTaps == len(pCoeffs)`, `numStages == len(pkCoeffs)`, `len(pvCoeffs) == numStages+1`, `pState` (если задан inline) = `2*numStages`; массивы дескрипторов (`FirZoomFFTDecimate[6]`) — поэлементно и против `extern ...[N]`; все коэффициенты конечны (нет nan/inf), не переполняют float32, таблица не «все нули» |
| `check_iq.py` — 176 | большие таблицы Низара: `iq_tx_filter.c` (`IQ_FilterDescriptor`, `.i`/`.q` = `.num_taps`), `iq_rx_filter.c`, `iq_rx_filter_am.c` — размеры массивов = объявленным, сверка с `extern` в `filters.h` и с `FilterPathInfo` в `audio_filter.c` |
| `check_files_mak.py` — 4 | каждый `drivers/audio/filters/*.c` есть в `SRC` из `files.mak` (в т.ч. `iir_2_8k.c`, `iir_16k5_96ks.c` — регрессия P0-2); нет «мёртвых» путей |
| `check_versions.py` — 12 | `UHSDR_VER_*` = 2.9.48 (не менять!), `UHSDR_PRODUCT_VERSION = v1.0-ub3eao`, `UHSDR_PRODUCT_NAME`, GPLv3, атрибуция `df8oe/UHSDR`; `UHSDR_BOOT_VERS = 5.0.4` — единственное допустимое значение, 4.1.2 больше не принимается как KNOWN (F5 исправлен: `ACCEPTED_BOOT_VERS` убран, откат версии загрузчика даёт FAIL) |
| `check_eeprom.py` — 952 | карта EEPROM: `MAX_VAR_ADDR = EEPROM_FIRST_UNUSED-1 < NB_OF_VAR`, уникальность адресов, диапазон `[0, MAX_VAR_ADDR]`, наличие `#error`-стража в `ui_configuration.h`, все `EEPROM_*`, на которые ссылается `ui_configuration.c`, определены; сравнение с `eeprom_descriptor_map.txt` |
| `check_vswr.py` — 92 | инварианты защиты VSWR/PA (P0-4/A1, safety-код): константы/hysteresis state machine, порог из EEPROM-дескриптора, A1-инвариант (`PA_LEVEL_MINIMAL` при foldback), guard деления и клампы, снятие recovery только на минимальном drive, индикация `SWR!`, блокировка TX вне любительских бендов |
| `check_audio.py` — 20 (+2 known) | статические biquad-инстансы в `audio_driver.c`: `pCoeffs = 5*numStages`, `pState = 4*numStages` |

Итог запуска (B7): `1743 checks passed, 0 failed, 3 known, 0 skipped` → `RESULT: PASS`
(в B6 было 1754, после B7 Batch1+2 — 1752; текущий счёт — после удаления FreeDV и правок B7; история).

**Известные дефекты** (`tests/known_issues.py`): найденные, но не входящие в
зону задачи тестов дефекты таблиц принимаются как KNOWN (XFAIL), чтобы CI не
блокировался. Сейчас это:

* `iir_3k.c:IIR_3k` — `numStages=10`, но 11 `pkCoeffs` (символ нигде не
  используется, latent-дефект);
* `audio_driver.c:IIR_biquad_Zoom_FFT_I/Q` — placeholder-инициализаторы
  (`numStages=4`, 10 коэффициентов вместо 20); `pCoeffs` заменяется в
  `AudioDriver_SetRxAudioProcessing()` до первого запуска фильтра.

Когда дефект исправлен, запись из `known_issues.py` надо удалить — тест сам
предупредит, что KNOWN-запись больше не воспроизводится (stale).

Те же host-тесты прогоняются **внутри Docker-образа** на стадии `build` (§4):
`python3 tests/run_all.py` выполняется до компиляции.

---

## 4. Сборка в Docker

`Dockerfile` (две стадии):

1. **toolchain** — Ubuntu 22.04 + скачивание xPack GNU Arm Embedded GCC и
   проверка SHA256:

   | Параметр | Значение |
   |---|---|
   | Версия | **9.3.1-1.3** — обязательна: на ней прошивка проверена на железе |
   | URL | `https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/download/v9.3.1-1.3/xpack-arm-none-eabi-gcc-9.3.1-1.3-linux-x64.tar.gz` |
   | SHA256 | `9045d261b000d921887fc801427542eed2df1616f63a2969a2640f8be2593686` |
   | Размер | не измерялся локально (архив скачивается внутри образа) |
   | Распаковка | `xpack-arm-none-eabi-gcc-9.3.1-1.3/bin/...` -> `/opt/xpack` |

   Хэш сверяется `sha256sum -c`, поэтому подмена/повреждение архива ломает
   сборку. Версия и хэш заданы `ARG` — их можно переопределить при обновлении
   тулчейна. (История: неверное значение SHA256 исправлено в `8434315e` —
   с прежним хэшем сборка образа падала на `sha256sum -c`.)

   **Почему именно GCC 9.3.1.** Прошивки, собранные прежним pinned-тулчейном
   **15.2.1**, на RS-918 запускаются, показывают splash и кратковременно UI, после
   чего **зависают** (оба LED); сборка того же кода GCC 9.3.1 работает. Причина —
   разница компилятора/LTO (UB в коде Nizar). Поэтому CI-образ и все релизы/пакеты
   фиксируются на 9.3.1-1.3; прежние GCC15-теги v1.0–v1.2 (удалены) и любые GCC15-сборки невалидны.

2. **build** — копирует `mchf-eclipse/`, `tools/`, `tests/`, `docker/`,
   запускает `python3 tests/run_all.py`, затем `python3 tools/build.py all`,
   затем `python3 docker/verify_artifacts.py build`.

Warning-гейт (`tools/check_warnings.py`) внутри образа не запускается: он
работает в job `docker-build` на извлечённом `artifacts/warnings.log` (см. §5.3).

Сборка и извлечение артефактов:

```bash
# 1) собрать образ (внутри выполняются тесты, сборка и проверка артефактов)
docker build -t rs918-n96k-build .

# 2) достать готовые артефакты из образа
docker create --name n96k rs918-n96k-build
mkdir -p artifacts
docker cp n96k:/src/build/. ./artifacts/
docker rm n96k

# 3) (опционально) проверить скачанные артефакты ещё раз
python3 docker/verify_artifacts.py artifacts
```

`tools/build.py` ищет компилятор в порядке `--toolchain`, `$ARM_GCC_BIN`,
`E:\tools\gcc9\xpack-arm-none-eabi-gcc-9.3.1-1.3\bin` (GCC 9.3.1, дефолт проекта),
`E:\tools\gcc-arm\bin` (fallback) и `PATH`; в образе задан `ARM_GCC_BIN`, поэтому
Windows-пути по умолчанию не мешают.

### Ожидаемые артефакты и бюджеты

| Артефакт | Ожидание |
|---|---|
| `fw-mchf.bin` | эталон — проверенная **B7**-сборка **GCC 9.3.1 = 312 128 байт** (`REFERENCE_FW_BIN`); допускается дрейф от патчей (по умолчанию ±8192, вне допуска — предупреждение); жёстко проверяется бюджет flash 983 040 байт (960 КиБ) |
| `bl-mchf.bin` | наличие и бюджет 32 768 байт; GCC9 all-сборка даёт **32 416 Б** (запас 352), в пакет идёт known-good 5.0.4 31 620 Б |
| `fw-mchf.elf/.hex/.map`, `bl-*` | наличие, ненулевой размер, SHA256 в `SHA256SUMS.txt` (`.dfu` в этот список пока не входит, §4.1) |
| `build-summary.json` | flash/RAM/CCM в бюджетах (RAM 128 КиБ, CCM 64 КиБ); CCM < 1 КиБ свободно — предупреждение. B7: flash 312 128/983 040, RAM 42 344/131 072, CCM 63 464/65 536 |
| `fw-mchf.dfu`, `bl-mchf.dfu` | генерируются сборкой (DfuSe 1.1a), но `verify_artifacts.py` и `SHA256SUMS` их **не проверяют**, а workflow их **не выгружает** — это известное ограничение (§4.1, §7) |

### 4.1. Генерация `.dfu` и её проверка

С B7 `tools/build.py` после `objcopy -O ihex` вызывает **Python3-конвертер upstream 2.12.2** —
`mchf-eclipse/support/hex2dfu/hex2dfu.py` (вызов через `sys.executable`, т.е. Python 3 из
образа; библиотека `intelhex` лежит рядом в `mchf-eclipse/support/hex2dfu/intelhex/`). В каталоге
сборки появляются `fw-mchf.dfu` и `bl-mchf.dfu` — **DfuSe 1.1a**: префикс `DfuSe`, 1 target
`application`, element по адресу `0x08010000`, VID:PID `0x0483:0xdf11`, CRC32. Генерация
**best-effort**: если конвертер недоступен/упал, сборка не прерывается — печатается предупреждение
`"fw-mchf.dfu not generated (hex2dfu failed)"` и остаётся `.hex` для STM32CubeProgrammer.

Проверено для B7 default: `fw-mchf.dfu` = **312 437 Б** = 11 (prefix) + 274 (target) + 8 (element)
+ 312 128 (payload = `.bin`) + 16 (suffix), CRC32 сходится; `bl-mchf.dfu` = 32 725 Б для
32 416-байтного загрузчика; повторный запуск даёт побайтово тот же файл.

Как проверить `.dfu` (CI его пока не проверяет):

```bash
# 1) конвертер запускается и печатает версию
python3 mchf-eclipse/support/hex2dfu/hex2dfu.py --version        # 1.1.0

# 2) детерминированность: повторная конвертация совпадает с файлом из сборки
python3 mchf-eclipse/support/hex2dfu/hex2dfu.py build/fw-mchf.hex /tmp/fw-mchf.dfu
cmp build/fw-mchf.dfu /tmp/fw-mchf.dfu

# 3) структура/CRC: в файле "DfuSe", bVersion=0x01, 1 target, 1 element; CRC32 сходится
#    (разбор по UM0391 — _audit/dev/b7-tooling-hex2dfu.md)
```

Ограничение апстрима (не регрессия, 1:1 с 2.12.2): в папке `intelhex` остались py2-остатки —
`bench.py` (синтаксис py2, `py_compile` падает) и `test.py` (`from cStringIO import StringIO`);
метод `IntelHex.addresses()` тоже py2. В сборке они **не используются**: рабочий путь —
`hex2dfu.py` + `intelhex/__init__.py` + `intelhex/compat.py`, проверен на Python 3.12.

**Чтобы `.dfu` попадал в артефакты CI**, нужно добавить `fw-mchf.dfu` (и `bl-mchf.dfu`) в список
`docker cp` и `upload-artifact` в `.github/workflows/build.yml`, а также в `SUFFIXES`
`docker/verify_artifacts.py`/`tools/release.py` — сейчас этого нет, и CI `.dfu` не публикует.

---

## 5. GitHub Actions

`.github/workflows/build.yml` — три job'а; верхнеуровневые ключи (`name`,
`on`, `permissions`, `concurrency`, `env`, `jobs`) встречаются ровно по
одному разу. Без PyYAML это проверяется локально:

```bash
python tools/check_workflow.py .github/workflows/build.yml
```

| Job | Когда | Что делает |
|---|---|---|
| `host-tests` | push/PR, любой ref | Ubuntu 24.04 + `actions/setup-python` 3.12, запуск `tests/run_all.py`, затем `tools/check_workflow.py` (YAML-линт), лог `host-tests.log` в артефактах |
| `docker-build` | после `host-tests` | `docker/setup-buildx-action` + `docker/build-push-action` (кэш слоёв в GitHub Actions cache, чтобы не качать архив тулчейна каждый раз); внутри образа — тесты, `tools/build.py all` (pinned GCC 9.3.1-1.3 из Dockerfile) и `docker/verify_artifacts.py`; затем `docker cp` в `artifacts/` (плюс `artifacts/obj` с `.d`-файлами, нужными гейту), build-config gate `tools/check_build_config.py artifacts` (см. §5.4), warning-гейт `tools/check_warnings.py artifacts/warnings.log` (см. §5.3), повторная проверка `verify_artifacts.py`, выгрузка `n96k-firmware` (bin/hex/elf/map, `build-summary.json`, `compile_commands.json`, `warnings.log`, `SHA256SUMS.txt`; `.dfu` в списке нет) |
| `release` | **только push тега `v*`** (`if: startsWith(github.ref, 'refs/tags/v')`, `needs: docker-build`) | `actions/download-artifact@v4` (name `n96k-firmware`) -> `python3 tools/release.py --version <tag> --build-dir artifacts --out release/<tag>` -> `sha256sum -c SHA256SUMS.txt` -> `softprops/action-gh-release@v2` (файлы каталога, тело — `RELEASE-NOTES.md`). `permissions: contents: write` выдан только этому job'у |

Триггеры: push в `main` и теги `v*`, pull request, ручной запуск
(`workflow_dispatch`); job `release` на ручной запуск не реагирует — только на
тег.

### 5.1. `tools/release.py` — упаковка каталога релиза

Скрипт (только stdlib) собирает `release/vX` из `build/` или из скачанных
CI-артефактов:

```bash
python tools/release.py --version v1.1 --build-dir build --out release/v1.1 \
    [--notes PATH] [--known-good path/to/bl-mchf-4.1.2-known-good.bin] [--force]
```

* `fw-mchf.{bin,hex,elf,map}` копируются как есть, `bl-mchf.*` — с версией
  загрузчика из `uhsdr_version.h` (`bl-mchf-5.0.4.*`);
* `build-summary.json`, `compile_commands.json`, `warnings.log` (если лога нет,
  создаётся пустой); опционально known-good загрузчик через `--known-good`.
  Сейчас константа скрипта ориентирована на прежний **4.1.2** (31 496 Б): в
  CI-артефактах known-good нет, поэтому без флага файл не включается. Пакет
  v1.0 собран вручную и содержит known-good **5.0.4 31 620 Б** —
  если `release.py` должен упаковывать именно его, константу `KNOWN_GOOD_NAME/SIZE/SHA256`
  нужно обновить (известное ограничение, §7);
* `RELEASE-NOTES.md` — из `--notes`, затем из `docs/release-notes/<version>.md`
  (если файл есть), иначе шаблон с TODO-маркерами;
* `SHA256SUMS.txt` — HEX в верхнем регистре, два пробела, сортировка без учёта
  регистра (как в прежних GCC15-релизах; их теги удалены): **13 строк** в полном локальном наборе
  (с known-good), **12** — без него; сам файл в список не входит;
* размеры и бюджеты перепроверяются `docker/verify_artifacts.py` (subprocess;
  пропускается, если каталог не похож на сырой `build/`, и при `--no-verify`);
* `--force` пересоздаёт непустой каталог; скрипт откажется удалять репозиторий,
  `build/` и корень `release/`. Код возврата: 0 — успех, 1 — ошибка упаковки
  или проверки, 2 — ошибка аргументов.

### 5.2. Статус: Actions запускались (2026-11-27, история GCC 15.2.1)

Репозиторий опубликован: <https://github.com/kramskois-boop/UB3EAO-RS918-N96K> (public).
Исторический живой прогон workflow после первого push в `main` (тогда тулчейн был GCC 15.2.1):

| Job | Результат | Детали |
|---|---|---|
| `host-tests` | **success** | 07:04:46–07:05:03 UTC (17 с): `tests/run_all.py` PASS + YAML-линт |
| `docker-build` | **success** | 07:05:06–07:10:45 UTC (5 мин 39 с): сборка в pinned GCC 15.2.1, бюджеты и `SHA256SUMS.txt` |
| `release` | skipped | push в `main` — не тег (ожидаемо) |

Job `release` проверен отдельно на временном теге `v0.0.0-citest`: `download-artifact` →
`tools/release.py` → `sha256sum -c` → `softprops/action-gh-release` — **success**,
GitHub Release с артефактами создан; после проверки тестовый релиз и тег удалены.
Прежние GCC15-теги `v1.0`, `v1.1`, `v1.2` удалены и заменены новым annotated-тегом
`v1.0`; каталоги прежних релизов удалены при cleanup 2026-11-28, пакет `release/v1.0`
создан заново под v1.0.

**Последующие прогоны B3/B4/B5** (тот же GCC 15.2.1): PR #1 (B3/B4)
и PR #2 (B5) влиты 2026-11-27, срез `ee5e06ed`. Последний прогон на `ee5e06ed`
([run 45971492786](https://github.com/kramskois-boop/UB3EAO-RS918-N96K/actions/runs/45971492786)):
`host-tests` — **success** (10 с), `docker-build` с warning-гейтом — **success** (2 мин 3 с),
`release` — skipped (не тег). Эти прогоны относятся к GCC 15.2.1, чьи прошивки
на железе **зависают**, т.е. подтверждают только работоспособность пайплайна.

> **Переход на GCC 9.3.1-1.3 (B7, `ce4ee17b`).** Dockerfile/CI переведены на xPack GCC
> 9.3.1-1.3 (SHA256 исправлен в `8434315e`), reference `docker/verify_artifacts.py` —
> **312 128**, baseline — **50**. Локального `docker build` после смены тулчейна не было
> (Docker на машине разработки не установлен); живой прогон Actions с GCC 9.3.1 выполнится
> при следующем push. Прежние успешные прогоны относились к GCC 15.2.1 и для железа невалидны.

CI собирает **только default-конфигурацию** (B7: FreeDV/Codec2 удалён, opt-in
`--freedv`/`--full` больше не существуют; `tools/build.py` их не принимает).
Опциональная `-O3`-сборка (`--opt-level O3`) в CI **не входит** — она собирается локально
для сравнения размеров/поведения на стенде; default остаётся продуктовой конфигурацией.

### 5.3. Warning-гейт: `tools/check_warnings.py`

`tools/build.py` складывает все предупреждения компилятора и линкера в
`build/warnings.log`. Job `docker-build` после извлечения артефактов выполняет

```bash
python3 tools/check_warnings.py artifacts/warnings.log
```

и валит сборку, если появилось **новое** предупреждение (его текста нет в
baseline) или известное предупреждение стало встречаться **чаще**, чем в
baseline. Если известные предупреждения исчезли — это OK (baseline стоит
понизить, чтобы зафиксировать улучшение).

* Baseline: `tests/warnings-baseline.txt`, формат `<сколько раз> <нормализованный текст>`;
  строки-комментарии `#` игнорируются, порядок — по алфавиту. Актуальный baseline
  (GCC 9.3.1, B7): **50 предупреждений, 16 различных текстов** — состояние all-сборки
  default (fw 46 + bl 4; в firmware-only логе 46). После удаления FreeDV в B7 baseline
  **не менялся**; исторически на B5/GCC 15.2.1 было 73/35 — только история, те сборки
  невалидны;
* нормализация: у диагностик GCC убираются абсолютные пути и номера
  строк/столбцов (относительный файл берётся из префикса, который пишет
  `build.py`); в сообщениях линкера дополнительно убираются абсолютные пути,
  суффикс `.exe` у `lto-wrapper` и случайные числа. Поэтому один и тот же
  baseline работает и на Windows-хосте, и в Linux-образе с тем же pinned
  GCC 9.3.1;
* локальная проверка (без пересборки) — по существующему логу:
  `python tools/check_warnings.py build` (принимается и каталог сборки, и
  сам файл `warnings.log`);
* обновление baseline после осознанного исправления/принятия предупреждений:

  ```bash
  python tools/build.py all --force
  python tools/check_warnings.py build --update-baseline
  git diff tests/warnings-baseline.txt   # посмотреть, что именно изменилось
  ```

* коды возврата: **0** — OK, **1** — есть новые/усилившиеся предупреждения,
  **2** — не удалось прочитать лог или baseline (например, сборка не
  выполнялась);
* гейт относится к **default-конфигурации** (её собирает CI). Других
  конфигураций сборки сейчас нет: `-O3` собирается локально и с этим baseline
  сравнивается только «на исчезновение» (B7: 46 предупреждений ≤ baseline 50 — OK).

### 5.4. build-config gate: `tools/check_build_config.py` (B7.3)

Функции прошивки, выключенные через комментарий (`//#define USE_CONVOLUTION`, `//#define OBSOLETE_NR`,
…, см. `mchf-eclipse/hardware/uhsdr_board.h` и `uhsdr_board_config.h`), со временем перестают
компилироваться при включении. Гейт превращает этот «тихий bitrot» в проверку CI:

* `tools/check_build_config.py` (host-tool) сканирует оба заголовка на закомментированные
  boolean-`#define`, находит по `.d`-файлам, какие единицы трансляции «видят» каждый символ, и
  перекомпилирует их штатной командой из `build/compile_commands.json` с `-fsyntax-only -D<OPTION>`;
  список сбоев сравнивается с `tests/build_config_known_breakage.txt`;
* контракт двусторонний: незаписанный сбой — FAIL (новый bitrot), а записанный сбой, который
  начал компилироваться, — тоже FAIL (запись устарела и её надо удалить тем же изменением);
* baseline B7: **6 отключённых boolean-опций** (`USE_CONVOLUTION`, `OBSOLETE_NR`,
  `USE_SMALL_HILBERT_DECIMATION_FILTERS`, `TUNISIANN`, `USE_USBDRIVE`, `CODEC_USE_SPI`),
  **17 известных сбоев** (`USE_CONVOLUTION` — 16 TU, `OBSOLETE_NR` — 1 TU); 3 опции компилируются
  чисто, `CODEC_USE_SPI` нигде не используется. Проверка — 124 syntax-only компиляции, ~5–6 с;
* закомментированные *параметрические* макросы (например `//#define DAC1 GPIO_PIN_5`) только
  выводятся в отчёт: `-DNAME` не воспроизводит раскомментирование define со значением;
* в CI шаг «Check disabled build options (build-config gate)» выполняется в job `docker-build`
  после извлечения артефактов и до warning-гейта; он запускается **в образе** (нужен pinned
  GCC 9.3.1), с монтированием checkout в `/src` (пути в `compile_commands.json`):

  ```bash
  docker run --rm -v "${PWD}:/src" -w /src rs918-n96k-build:ci \
    python3 tools/check_build_config.py artifacts
  ```

* локально: `python3 tools/build.py firmware` (создаёт `build/compile_commands.json` и `.d`) затем
  `python3 tools/check_build_config.py build`; коды возврата: **0** — OK, **1** — новый/устаревший
  сбой, **2** — не удалось запуститься (нет компайл-базы/тулчейна). Подробнее — `tests/README.md`.

---

## 6. Воспроизводимость: что гарантировано, а что нет

* **Тулчейн** зафиксирован версией и SHA256 архива — одинаковая версия
  компилятора/линкера гарантирована (xPack GCC 9.3.1-1.3,
  SHA256 `9045d261…3686`).
* **Базовый образ** `ubuntu:22.04` — тег, а не digest. Для абсолютной
  воспроизводимости можно добавить `@sha256:...` к `FROM` (нужно обновлять
  вручную).
* **Байт-в-байт одинаковый `fw-mchf.bin` между сборками невозможен**: прошивка
  содержит `UHSDR_BUILD_DAT` = `"fwt-"__DATE__" - "__TIME__` (см. BUILD.md
  §3). Совпадают размеры, карта памяти и `bl-mchf.bin` (проверено на сборках
  B6/B7); `.dfu` детерминирован. Для сравнения сборок используйте размеры из
  `build-summary.json` и карту `.map`, а не SHA256 прошивки.
* Скрипт `docker/verify_artifacts.py` проверяет бюджеты и reference-размер
  (**312 128 Б**) и пишет `SHA256SUMS.txt` для контроля целостности скачанных
  файлов, а не для сравнения независимых сборок.
* При осознанном изменении размера прошивки reference в `docker/verify_artifacts.py`
  обновляется вручную (`REFERENCE_FW_BIN`; B7 — 312 128, до удаления FreeDV в B6
  было 312 216).

---

## 7. Ограничения и что осталось

* Полный `docker build` **не проверялся на машине разработки**: Docker там не
  установлен. Проверено статически: Dockerfile-синтаксис, URL/хэш/раскладка
  архива тулчейна (xPack публикует `.sha`), `docker/verify_artifacts.py` на
  реальных артефактах, локальные сборки GCC 9.3.1 (fw/bl/.dfu, бюджеты) и
  host-тесты. **Живой прогон Actions с GCC 9.3.1-1.3 ещё не выполнялся** —
  ожидается при следующем push (до B7 CI гонялся с GCC 15.2.1, чьи прошивки на
  железе зависают).
* **`.dfu` не входит в CI-артефакты и проверки**: `tools/build.py` создаёт
  `fw-mchf.dfu`/`bl-mchf.dfu` в образе, но `docker/verify_artifacts.py`
  (`SUFFIXES`), `SHA256SUMS`, список `docker cp`/`upload-artifact` и
  `tools/release.py` (`SUFFIXES`) его не включают. Проверка `.dfu` сейчас ручная
  (§4.1: `hex2dfu --version`, `cmp` повторной конвертации, структура DfuSe/CRC32).
  Чтобы `.dfu` публиковался, нужно добавить его в эти списки.
* **`tools/release.py` и known-good загрузчик**: константы скрипта
  (`KNOWN_GOOD_NAME/SIZE/SHA256`) описывают прежний 4.1.2 (31 496 Б), а пакет
  v1.0 содержит known-good 5.0.4 (31 620 Б). Если релизный flow должен
  упаковывать 5.0.4, константы нужно обновить; пакет v1.0 собран вручную.
* В шапке `.github/workflows/build.yml` остался устаревший комментарий о тулчейне:
  фактический pinned-тулчейн задаётся `Dockerfile` — xPack GCC **9.3.1-1.3** (см. §4).
  Комментарий следует поправить при следующей правке workflow (на работу job'ов
  не влияет).
* GitHub Actions **проверены вживую** на GCC 15.2.1 (2026-11-27, включая B5):
  `host-tests` и `docker-build` зелёные на push в `main` (последний —
  `ee5e06ed`, run 45971492786), job `release` — на временном теге; см. §5.2.
  Эти прогоны подтверждают пайплайн, но не валидность прошивок для железа.
* CI собирает только default; `-O3`/`-Os` — локальные эксперименты и в
  автоматические проверки не входят (для них нет отдельных baseline/бюджетов).
* Ссылки [BUILD.md](BUILD.md) ↔ [CI.md](CI.md) актуальны (см. также [GITHUB.md](GITHUB.md));
  отдельной задачи «добавить ссылку» больше нет (P2-2 закрыт).
