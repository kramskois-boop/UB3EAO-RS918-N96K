# Процесс релиза UB3EAO RS918 N96K v1.0

Документ описывает, как из проверенного дерева получить релиз **v1.x**: версии, обязательные проверки,
сборку, упаковку артефактов в `release/vX`, контрольные суммы, аннотированный тег и публикацию.
**Действующий релиз — v1.0** (строка продукта `v1.0-ub3eao`, пакет `release/v1.0`); процедура
ниже применима и к следующему релизу v1.1 после стенда B8.
Сборка — [docs/BUILD.md](BUILD.md), безопасность — [docs/SAFETY.md](SAFETY.md),
прошивка загрузчика — [docs/BOOTLOADER.md](BOOTLOADER.md), защита по КСВ — [docs/VSWR.md](VSWR.md),
история — [docs/CHANGELOG.md](CHANGELOG.md).

> **Текущее состояние (2026-11-28, GCC 9.3.1):** **v1.0 — релиз собран и упакован.**
> Код — `main` **`ce4ee17b`** = B7 (`dc0f351e` — безопасные бэкпорты upstream 2.12.2 и CAT-фиксы;
> `ce4ee17b` — **полное удаление FreeDV/Codec2**, Python3 `hex2dfu` и генерация `.dfu` в
> `tools/build.py`); поверх — документация v1.0. **Обязательный GCC 9.3.1** (GCC 15.2.1-прошивки
> зависают после splash; GCC 9.3.1 работает на железе). Сборки только **default**:
> `python tools/build.py all|firmware|bootloader [--opt-level O2|O3|Os] --build-dir build --force -j N`;
> флагов `--freedv`/`--full` больше нет (удалены в B7).
> **Тег `v1.0` — новый annotated-тег на релизном коммите** (UB3EAO); прежние GCC15-теги
> `v1.0`/`v1.1`/`v1.2` и собранные ими пакеты **удалены/невалидны — не прошивать** (история;
> их каталоги `release/v1.0`…`release/v1.2` были удалены в cleanup 2026-11-28, затем
> `release/v1.0` создан заново под v1.0).
> Актуальный пакет — `release/v1.0` → `UB3EAO-RS918-N96K-v1.0.zip`: только
> **default** (fw **312 128 Б**, RAM 42 344, CCM 63 464, `.dfu` 312 437 Б; Build
> `Nov 28 2026 - 18:28:58`; host-тесты **1743/0/3**, warnings 46 fw / 50 all),
> **проверенный откат** — оригинальная прошивка Nizar GCC 9.3.1 (**317 644 Б**, Build
> `Nov 24 2026 - 13:28:37`) и known-good загрузчик 5.0.4 (**31 620 Б**); артефакты
> `.bin/.hex/.dfu` + `build-summary.json`/`warnings.log` + `SHA256SUMS` + README/docs; сборки
> FreeDV/full/O3 в пакет не входят (FreeDV удалён в B7; O3 — только локальная проверка).
> Следующий релиз — **v1.1** после стенда **B8** (H1/H2/H3/H5/H13, EEPROM save/reload,
> CAT BCD/offset, шаги 1/10 МГц, маркеры спектра, DSP-маска); строка продукта — **`v1.0-ub3eao`**,
> bump до `v1.1-ub3eao` — только после успешных испытаний. **Сборка/релиз возможны только GCC 9.3.1**
> (автодетект `tools/build.py`), Docker/CI pinned 9.3.1-1.3.
> Публичный репозиторий: <https://github.com/kramskois-boop/UB3EAO-RS918-N96K>
> (`origin`), upstream — remote `upstream`. Actions: исторические прогоны GCC15 — PASS; прогон
> с GCC 9.3.1 — при следующем push/теге (docs/CI.md §5.2). `docker build` локально не запускался
> (Docker не установлен) — воспроизводимость обеспечивает CI-раннер. Аппаратных испытаний v1.0
> (VSWR/загрузчик/CAT/EEPROM) ещё не было; проверена на RS-918 GCC9-прошивка B6 (загружается,
> UI работает). Документы v1.0 обновлены без git-коммитов — коммит, тег и публикацию выполняет lead.

## 1. Версии и правила

| Сущность | Правило |
|---|---|
| Тег релиза | **действующий — `v1.0`** (annotated, релизный коммит, UB3EAO). Прежние GCC15-теги `v1.0`/`v1.1`/`v1.2` **удалены**; следующий тег — **`v1.1`** после стенда B8. Один тег на релиз, теги не перемещаются |
| Формат тега | **аннотированный** (`git tag -a`), сообщение: `UB3EAO RS918 N96K vX: <краткий состав>` |
| Строка продукта | `UHSDR_PRODUCT_VERSION = v1.0-ub3eao` (видна на устройстве, в бинаре — `fwv-v1.0-ub3eao`); меняется при изменении кода/документации, влияющей на сборку. Bump до `v1.1-ub3eao` — только в v1.1 после стенда B8 |
| Числовая версия | `UHSDR_VER_MAJOR/MINOR/RELEASE = 2.9.48` — **не менять**: её разбирает `Makefile`, по ней работает логика версий/EEPROM (`ui_driver.c:6131-6138`) |
| Версия загрузчика | `UHSDR_BOOT_VERS = 5.0.4` — менять только вместе с пересборкой/проверкой загрузчика |
| Артефакты | `release/vX/` — **вне git** (`release/` в `.gitignore`); в репозитории живут исходники и `docs/` |
| RELEASE-NOTES | обязателен начиная с v1.1 (`release/vX/RELEASE-NOTES.md`), в git его копии нет — сводка (сокращённо) дублируется в [docs/CHANGELOG.md](CHANGELOG.md) |

### 1.1. Где менять версию при bump

| Файл | Что менять |
|---|---|
| `mchf-eclipse/src/uhsdr_version.h` | `UHSDR_PRODUCT_VERSION` (строка продукта) |
| `tests/check_versions.py` | `EXPECTED_PRODUCT_VERSION` — тест падает, если версия не синхронизирована |
| `README.md` | строка версии/состояние/цифры |
| `docs/BUILD.md` | §3: размеры, flash/RAM/CCM, предупреждения |
| `docs/PATCHES.md` | шапка: срез HEAD, статусы, цифры |
| `docs/SAFETY.md` | §5: цифры бюджета |
| `docs/CI.md` | ожидаемая строка `UHSDR_PRODUCT_VERSION` |
| `docs/CHANGELOG.md` | новый раздел версии |
| `docs/STATUS.md` | статусы этапов/цифры |
| `docs/RELEASE.md`, `docs/CHECKLIST.md` | числа/Build/состав пакета |
| `release/vX/RELEASE-NOTES.md` | сводка релиза (создаётся при упаковке) |

Правило: bump версии меняет **содержимое строки** в `.bin`, поэтому размер прошивки может измениться
(история v1.2, GCC 15.2.1: `n96kp2` → 321 384 Б, `v1.0-ub3eao` → 321 392 Б, +8 Б). Все цифры в
документации обязаны совпадать с `build-summary.json` фактической сборки, а не с промежуточными отчётами.

## 2. Обязательные проверки перед тегом

Все команды — из корня репозитория (`UB3EAO_RS918_N96K`). В последнем столбце — эталоны B7 для
GCC 9.3.1 (main ce4ee17b); для конкретного релиза их надо пересчитать по фактической сборке.
Исторические B6-числа (GCC 9.3.1) и v1.2-числа (GCC 15.2.1) помечены отдельно: сборки GCC 15.2.1
на железе зависают и невалидны.

| # | Проверка | Команда/критерий | B7 |
|---|---|---|---|
| 1 | Дерево чистое, нет незакоммиченных правок | `git status --porcelain` — пусто | PASS |
| 2 | Host-тесты | `python tests/run_all.py` — exit 0, `RESULT: PASS` | 1743 проверка, 0 failed, 3 known (B7; до удаления FreeDV в B7 было 1754) |
| 3 | Чистая сборка | `python tools/build.py clean` затем `python tools/build.py all` — exit 0 | fw + bl собраны; `fw-mchf.dfu` сгенерирован (Python3 hex2dfu) |
| 4 | Размеры/бюджет | `build/build-summary.json` совпадает с документацией; flash ≤ 983 040, RAM ≤ 131 072, CCM ≤ 65 536 | **GCC9 B7:** fw 312 128 (flash свободно 670 912), RAM 42 344 (свободно 88 728), CCM 63 464/65 536 (свободно 2 072); B6 — 312 216/42 392/63 476 (история) |
| 5 | Предупреждения | число строк `build/warnings.log` равно зафиксированному; новых на строках патчей быть не должно | **GCC9 B7: 50** (all; fw 46), 16 текстов — baseline; v1.2 (GCC 15.2.1) — 78 (история) |
| 6 | Проверка артефактов | `python docker/verify_artifacts.py build` — exit 0 (бюджеты + `SHA256SUMS.txt`; reference **312128**) | PASS (на GCC9/B7-артефактах) |
| 7 | Воспроизводимость (рекомендуется) | повторный `python tools/build.py all --force`: те же размеры/секции; `bl-mchf.bin` побайтно; `fw-mchf.bin` отличается только байтами `__DATE__/__TIME__` | для B7 — повторить при релизе (в B2: bl побайтно, fw — только байты даты) |
| 8 | Версия в бинаре | строка `fwv-v1.0-ub3eao` присутствует в `build/fw-mchf.bin` (проверка поиском по `.bin`); тест `version` в `tests/run_all.py` проверяет заголовок версии | v1.0-ub3eao |
| 9 | Документация | цифры в README/BUILD/PATCHES/SAFETY/CHANGELOG совпадают с `build-summary.json` | PASS |
| 10 | Чистота диффа | `git diff --check` — пусто (нет пробельных ошибок) | PASS |
| 11 | Docker/CI | workflow `.github/workflows/build.yml` (Actions: `host-tests` + `docker-build` + warning-гейт); локально `docker build -t rs918-n96k-build .` | pinned GCC 9.3.1-1.3; исторические Actions PASS (GCC15), живой прогон GCC9 — при следующем push; локального Docker нет |

Важно: **пункты 1–6 и 8–10 обязательны**; 7 — рекомендуется (проверка воспроизводимости), 11 —
в CI (GitHub Actions работает; на машине разработки Docker не установлен — локальный
`docker build` не выполняется, см. [docs/CI.md](CI.md) §7). Релиз без аппаратных испытаний допустим, но в RELEASE-NOTES обязательна
фраза «на железе не испытывалась» и перечень непроверенного.

## 3. Сборка и контроль артефактов

```powershell
cd "E:\harnet\sdr 11\UB3EAO_RS918_N96K"
python tools\build.py clean
python tools\build.py all --build-dir build --force -j N   # fw-mchf + bl-mchf + fw-mchf.dfu
python tests\run_all.py                                   # host-tests: 1743/0/3
python docker\verify_artifacts.py build                   # бюджеты + build\SHA256SUMS.txt
```

`N` — число ядер. Флагов `--freedv`/`--full` больше нет (удалены в B7): продуктовая сборка —
только default; `--opt-level O3|Os` — только для стендовых сравнений (в пакет не входят). `build.py`
сам генерирует `.dfu` (Python3 `hex2dfu`, best-effort) и печатает размеры/бюджет.

Что должно получиться в `build/`:

| Файл | Назначение |
|---|---|
| `fw-mchf.bin/.hex/.elf/.map/.dfu` | прошивка (bin — для загрузчика, hex — для STM32CubeProgrammer, dfu — DfuSe 1.1a для STM32CubeProgrammer/DFU, elf/map — отладка/карта); `.dfu` генерируется `build.py` через Python3 `hex2dfu` (B7) |
| `bl-mchf.bin/.hex/.elf/.map` | загрузчик 5.0.4 |
| `build-summary.json` | машинночитаемые размеры (эталон для документации) |
| `warnings.log` | предупреждения компилятора/линкера |
| `compile_commands.json` | база компиляции (clangd/IDE) |

Ориентиры для релиза из **GCC 9.3.1** (main ce4ee17b, B7): `fw-mchf.bin` **312 128 Б** (flash 31,8 %,
свободно 670 912), RAM 42 344/131 072 (свободно 88 728), CCM 63 464/65 536 (свободно 2 072);
`bl-mchf.bin` из GCC9 all-сборки — **32 416/32 768 Б** (запас 352; в пакет не входит), known-good
5.0.4 — 31 620; предупреждений **50** (all; fw 46), 16 текстов — baseline. `.dfu` — 312 437 Б
(DfuSe 1.1a, CRC32 проверен); O3 (только проверка CPU, в пакет не входит): fw **411 520 Б**,
RAM 42 388, CCM 63 464, Build `Nov 28 2026 - 17:12:33`.
Исторические B6-цифры (GCC 9.3.1): fw 312 216, RAM 42 392, CCM 63 476 (свободно 670 824/2 060).
Исторические v1.2-цифры (GCC 15.2.1 — невалидны): fw 321 392, RAM 42 616, bl 31 620, 78 строк.

**Проверено в B7 (2026-11-28, GCC 9.3.1, main ce4ee17b):** чистая сборка default в `build-b7`:
exit 0, fw **312 128 Б**, RAM 42 344, CCM 63 464, warnings **46** (firmware-only) / **50**
(all-сборка), `.dfu`/`.hex`/`.elf`/`.map` сгенерированы; `docker/verify_artifacts.py` — **OK**
(reference 312 128); host-тесты **1743/0/3 PASS**. O3-проверка (`build-b7-o3`): fw **411 520 Б**,
RAM 42 388, CCM 63 464, Build `Nov 28 2026 - 17:12:33`. B2-сборка v1.2 (GCC 15.2.1: fw 321 392,
bl 31 620, 78 warnings) — история, для железа невалидна.

Проверка «артефакт — это действительно наш релиз»:

* в `fw-mchf.bin` есть строка `fwv-v1.0-ub3eao` (B7 — смещение 301 504; смещения зависят от сборки,
  ищите строку поиском);
* в `fw-mchf.bin` есть строка Build `Nov 28 2026 - 18:28:58` (System Info → Build);
* в rollback-прошивке — оригинальная Nizar GCC 9.3.1, Build `Nov 24 2026 - 13:28:37`, 317 644 Б;
* в `bl-mchf-5.0.4.bin` есть строка `Version: 5.0.4` (смещение 27 503), строки `4.1.2` нет;
* размеры `.bin` совпадают с `build-summary.json` (B7: fw 312 128, rollback 317 644, bl 31 620);
* контрольные суммы — по `SHA256SUMS.txt` (см. §4.2).

## 4. Упаковка пакета (`release/vX`, пакет v1.0)

### 4.1. Состав пакета v1.0 и релиза

`release/` в `.gitignore`; каталог собирается скриптом `tools/release.py` (§4.5) или вручную и
публикуется как артефакты релиза. **В git артефактов нет** — храните копию `release/vX` вне
рабочей машины и прикладывайте её к Release. Пакет v1.0 —
`release/v1.0` (собран, SHA256SUMS; архив `UB3EAO-RS918-N96K-v1.0.zip`); его состав:

| Путь в пакете | Откуда | Примечание |
|---|---|---|
| `default/fw-mchf.bin/.hex/.dfu` | `build/` | прошивка v1.0 (GCC 9.3.1, 312 128 Б, Build `Nov 28 2026 - 18:28:58`; `.dfu` 312 437 Б — DfuSe 1.1a) |
| `default/build-summary.json`, `default/warnings.log` | `build/` | как есть (46 предупреждений firmware-only) |
| `rollback-nizar-gcc9/fw-mchf.bin` | `release/v1.0/rollback-nizar-gcc9` | **проверенный откат**: оригинальная Nizar GCC 9.3.1, 317 644 Б, Build `Nov 24 2026 - 13:28:37` |
| `bootloader/bl-mchf-5.0.4.bin/.hex` | `build/bl-mchf.*` (known-good) | known-good 5.0.4, 31 620 Б; GCC9 all-сборка даёт 32 416 Б (в пакет не входит) |
| `printable/*.pdf/.docx` | создаётся | печатные чек-лист и сводка; в v1.0 не пересобирались (B6-era) — при печати пересобрать из docs/CHECKLIST.md и docs/CHANGES.md; в CI-артефактах нет |
| `docs/*.md`, `README.md` | `docs/`, создаётся | копии документов и описание пакета |
| `SHA256SUMS.txt` | создаётся | §4.2 |

Будущий релиз `release/v1.1` (после стенда B8, §5): в каталог дополнительно
входят `fw-mchf.elf/.map` (отладка/карта), `compile_commands.json`, `RELEASE-NOTES.md` (§4.3) и
`bl-mchf-4.1.2-known-good.bin` — 31 496 Б, SHA-256 `9332495…3B8CA1` (**не пересобирать**;
история прежнего GCC15-релиза, каталог удалён в cleanup 2026-11-28 — брать из архива) и проверенный
откат `rollback-nizar-gcc9` (оригинальная Nizar GCC 9.3.1, 317 644 Б). Сборки FreeDV/full не
выпускаются (FreeDV удалён в B7); O3 — только локальная проверка CPU и в пакет/релиз не
входит. Точный состав и число файлов фиксируются в `README.md` пакета и `SHA256SUMS.txt`.

### 4.2. `SHA256SUMS.txt`

Формат — как в пакете v1.0 и исторических `release/v1.0`–`v1.2` (GCC15-эра): **HEX в верхнем регистре, два
пробела, имя файла**, LF в конце строки; сам `SHA256SUMS.txt` в список не входит. Windows/PowerShell:

```powershell
$dir = "release\v1.1"            # плоский релизный каталог; для вложенного пакета — -Recurse
$lines = Get-ChildItem -LiteralPath $dir -File |
    Where-Object { $_.Name -ne "SHA256SUMS.txt" } | Sort-Object Name |
    ForEach-Object { "$((Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash)  $($_.Name)" }
[System.IO.File]::WriteAllText((Join-Path $dir "SHA256SUMS.txt"), ($lines -join "`n") + "`n")
```

Проверка (должны совпасть все строки):

```powershell
cd release\v1.1
$bad = 0
Get-Content -LiteralPath "SHA256SUMS.txt" | ForEach-Object {
    if ($_ -match "^([0-9A-F]{64})  (.+)$") {
        $ok = (Test-Path -LiteralPath $Matches[2]) -and ((Get-FileHash -LiteralPath $Matches[2] -Algorithm SHA256).Hash -eq $Matches[1])
        if (-not $ok) { $bad++; Write-Output ("BAD: " + $Matches[2]) }
    }
}
Write-Output ("bad=" + $bad)
```

Для вложенного пакета v1.0 суммы считаются по всем файлам (включая `default/`, `rollback-nizar-gcc9/`,
`bootloader/`, `docs/`, `printable/`, `README.md`) рекурсивно, пути — относительные от корня пакета;
`release/vX` — плоский каталог, для него подходят команды выше. `docker/verify_artifacts.py` сам пишет
`SHA256SUMS.txt` для `build/` (прошивка + загрузчик + `build-summary.json`) — запускайте его
**до переименования** файлов загрузчика: в пакете они называются `bl-mchf-5.0.4.*`, а скрипт
ждёт `bl-mchf.{bin,elf,hex,map}`. Для каталога пакета/релиза используйте команды выше; после
финализации пакета проверьте `N/N` сумм.

### 4.3. `RELEASE-NOTES.md`

Обязательные разделы (стиль — `release/v1.0`; исторические примеры — `release/v1.1`/`v1.2` GCC15-эры):

| Раздел | Что указать |
|---|---|
| Заголовок | `# UB3EAO RS918 N96K vX — release` |
| Сборка | commit (build commit), ветка, тег; версия `fwv-v1.0-ub3eao` |
| Артефакты | список файлов: `fw-mchf.bin/.hex/.dfu` (+ `.elf/.map` в релизе); известный рабочий загрузчик 5.0.4 (31 620 Б, установлен на проверенном RS-918 — не прошивать без необходимости); проверенный откат оригинальной Nizar GCC 9.3.1 (317 644 Б) и `fw-mchf.old` |
| Бюджет | flash/RAM/CCM, предупреждения, host-тесты (N/0/K PASS); v1.0 — fw 312 128, RAM 42 344, CCM 63 464/65 536, warnings 50/46, тесты 1743/0/3 |
| Что нового | патчи/темы релиза (со ссылкой на `docs/PATCHES.md`) |
| Прошивка | краткий порядок (бэкап → `fw-mchf.bin` на флешку → обновление; альтернатива — `fw-mchf.dfu` через DFU/BAND+ и STM32CubeProgrammer); ссылка на docs/BOOTLOADER.md |
| Ограничения | что не проверено на железе, известные риски (F1 и т. п.); v1.0-остаток — H7/H8/H12/H13-остаток, H14/H15/H16/N11; FreeDV исключён из продукта в B7 (история) |
| Лицензия | GNU GPLv3, исходники — тег vX |

Цифры из RELEASE-NOTES обязаны совпадать с `build-summary.json` и документацией. Для релиза
v1.0 (GCC 9.3.1): fw **312 128 Б** (Build `Nov 28 2026 - 18:28:58`, `.dfu` 312 437 Б), bl 32 416
(GCC9 all; в пакет кладётся known-good 5.0.4 31 620), CCM 63 464/65 536, 50 предупреждений (fw 46),
тесты **1743/0/3**; откат — оригинальная Nizar GCC 9.3.1 317 644 Б. Пример прежнего GCC15-релиза
v1.2 (невалиден): fw 321 392, bl 31 620, 78 строк, тесты 1134/0/3 (история).

### 4.4. Проверка упаковки

| Проверка | Критерий |
|---|---|
| Размеры `.bin` | `fw` из `build-summary.json` (v1.0 default — **312 128**); rollback — **317 644**; known-good 5.0.4 из пакета — 31 620; `bl` GCC9 all-сборки — 32 416 (в пакет не входит) |
| Версия в `fw-mchf.bin` | строка `fwv-v1.0-ub3eao` есть; Build — `Nov 28 2026 - 18:28:58` |
| Версия в rollback-прошивке | оригинальная Nizar GCC 9.3.1, Build `Nov 24 2026 - 13:28:37` |
| Версия в `bl-mchf-5.0.4.bin` | `Version: 5.0.4` есть, `4.1.2` нет |
| SHA256SUMS | N/N совпадают, формат верхнего регистра |
| `git status` | дерево чистое (артефакты не попали в git) |

### 4.5. Автоматическая упаковка (`tools/release.py`)

Скрипт (только stdlib) собирает `release/vX` из `build/` (или из артефактов CI-job'а
`docker-build`) и снимает ручную рутину §4.1-4.2:

```bash
python tools/release.py --version v1.1 --build-dir build --out release/v1.1 \
    [--notes PATH] [--known-good PATH] [--force]
```

* `fw-mchf.{bin,hex,elf,map}` копируются как есть; `.dfu` (B7) и проверенный откат
  `rollback-nizar-gcc9/fw-mchf.bin` добавляются в каталог вручную — `release.py` пока их не копирует;
  `bl-mchf.*` переименовываются в
  `bl-mchf-<версия>.{bin,hex,elf,map}` (версия из `UHSDR_BOOT_VERS` в `mchf-eclipse/src/uhsdr_version.h`);
* `build-summary.json`, `compile_commands.json`, `warnings.log` (пустой, если лога нет); known-good
  4.1.2 — только с `--known-good` (в CI-артефактах его нет); known-good загрузчик 5.0.4 из пакета
  (31 620 Б) в CI-артефактах также отсутствует — добавляется вручную;
* `RELEASE-NOTES.md`: `--notes` -> `docs/release-notes/<version>.md` -> шаблон с TODO-маркерами
  (шаблон надо просмотреть и заполнить перед публикацией);
* `SHA256SUMS.txt`: верхний регистр, два пробела, сортировка без учёта регистра — 13 строк при
  полном наборе с known-good, 12 без него (+1 строка, если добавлен `.dfu`); сам файл в список не входит;
* перед упаковкой размеры перепроверяются `docker/verify_artifacts.py` (subprocess; при
  `--no-verify` и для каталогов, не похожих на сырой `build/`, проверка пропускается); после
  записи скрипт сам сверяет `SHA256SUMS.txt` со всеми файлами;
* `--force` пересоздаёт непустой каталог; `--out` = корень репозитория, корень `release/`,
  каталог с `.git` или пересечение с `--build-dir` скрипт удалять откажется. Код возврата 0/1/2.

Для будущего v1.1 полный локальный набор — 13 строк с known-good 4.1.2 (+ `.dfu` вручную) или
12 без него; суммы v1.0 (13 записей, включая docs/ и printable/) — в `release/v1.0/SHA256SUMS.txt`;
эталонные суммы v1.2 (B1, GCC 15.2.1) — история. Для CI-релиза — и если шаблон не
устраивает — положите сводку в `docs/release-notes/<version>.md`: job `release` заберёт её автоматически.

## 5. Тег и проверка

```powershell
# 1) финальные документация/цифры закоммичены, дерево чистое
git status --porcelain
git log --oneline -5

# 2) аннотированный тег на финальный commit (для v1.0 — уже создан на релизном коммите)
git tag -a v1.1 -m "UB3EAO RS918 N96K v1.1: <краткий состав>"

# 3) проверки
git cat-file -t v1.1          # tag (аннотированный)
git show v1.1 --no-patch      # tagger, дата, сообщение, commit
git describe --tags --always
```

Правила:

* тег ставится на тот commit, из которого собраны артефакты; если после сборки добавлен только
  docs-commit (без изменений кода/`.mak`/`uhsdr_version.h`), допустимо поставить тег на него — но тогда
  в RELEASE-NOTES укажите **оба** commit-а и подтвердите, что `git diff <build-commit> <tag-commit>`
  содержит только документацию (именно так оформлен v1.0: код `ce4ee17b`, тег `v1.0` — на релизном
  коммите с документацией v1.0);
* после тега **не менять** код/версии в том же релизе — иначе новый тег (см. §7);
* тег **не ставить**, пока не выполнены §2 и §4.

## 6. Публикация

### 6.1. Remote и push

Публичный репозиторий продукта **есть**: <https://github.com/kramskois-boop/UB3EAO-RS918-N96K>
(`origin`); upstream — remote `upstream` (`https://github.com/df8oe/UHSDR.git`) — **пушить туда нельзя**.

```powershell
git remote -v                 # origin — публичный репозиторий продукта, upstream — UHSDR
git push origin main
git push origin --tags
```

Порядок публикации нового релиза:

* запушить тег и либо дать job `release` создать GitHub Release автоматически (§6.3), либо создать
  **Release** вручную и приложить файлы из `release/vX` (+ `fw-mchf.dfu`, если он нужен, — скрипт
  его пока не копирует; включая RELEASE-NOTES и SHA256SUMS); GitHub автоматически отдаст исходники по тегу;
* проверить `UHSDR_PRODUCT_REPO` в `mchf-eclipse/src/uhsdr_version.h` и строку «Репозиторий продукта»
  в README (в коде макрос не используется — бинарь не меняется; при заполнении пересоберите и
  сверьте размер, если правка попала в релизный commit);
* проверить, что `.gitignore`/`.gitattributes` не тащат `release/`, `build/`, логи.

### 6.2. GPLv3 и атрибуция

* исходники обязаны быть доступны для любой распространяемой прошивки: тег `vX` в публичном
  репозитории + `LICENCE.md` (GNU GPLv3, не менялся);
* атрибуция: **автор — UB3EAO**, соавторы — UHSDR project/team, Nizar (3V8MN) и участники проекта;
  UHSDR (`github.com/df8oe/UHSDR`, `UHSDR_REPO` в `src/uhsdr_version.h`), доработки Nizar
  (3V8MN) — маркеры NIZZ/NIZ96/NIZ32 сохранены; полный список — [docs/CREDITS.md](CREDITS.md);
* в RELEASE-NOTES указывать лицензию и что исходники — по тегу.

### 6.3. CI-релиз (job `release`)

В `.github/workflows/build.yml` три job'а: `host-tests`, `docker-build`, `release`. Job `release`
запускается **только на push тега `v*`** и только после успешного `docker-build`:

1. `actions/download-artifact@v4` забирает артефакты `n96k-firmware`;
2. `python tools/release.py --version <tag> --build-dir artifacts --out release/<tag>` собирает
   каталог релиза (см. §4.5); если в репозитории есть `docs/release-notes/<tag>.md`, он становится
   `RELEASE-NOTES.md`, иначе генерируется шаблон;
3. `sha256sum -c SHA256SUMS.txt` проверяет каталог;
4. `softprops/action-gh-release@v2` создаёт GitHub Release с файлами каталога и `RELEASE-NOTES.md`
   в описании; `permissions: contents: write` выдан только этому job'у.

Ограничения автоматического релиза: в CI **нет** `bl-mchf-4.1.2-known-good.bin` (артефакт v1.0;
добавляется через `--known-good` при локальной упаковке), **нет** `printable/` и пока **нет**
`fw-mchf.dfu` (release.py его не копирует — добавляется вручную); job публикует 13 файлов
(fw/bl + JSON/log + RELEASE-NOTES + SHA256SUMS, 12 сумм). Known-good, `.dfu` и печатные документы
при необходимости добавляются в Release вручную после создания.

**Статус:** workflow **исполнялся** (исторический прогон — GCC 15.2.1): `host-tests` и `docker-build`
зелёные; job `release` проверен на временном теге `v0.0.0-citest` (артефакты → release.py →
`sha256sum -c` → GitHub Release; тестовый релиз/тег удалены). Dockerfile/CI переведены на GCC 9.3.1,
живой прогон с новым тулчейном — при следующем push (docs/CI.md §5.2). Для нового релиза:
`git tag -a vX -m ... && git push origin vX` → job `release` создаёт GitHub Release.

## 7. Откат релиза

| Ситуация | Действие |
|---|---|
| Тег ещё не запушен | исправить, пересобрать, `git tag -d vX` и поставить тег заново; `release/vX` пересоздать |
| Тег запушен/релиз опубликован | **не перемещать** тег; выпустить `vX+1` с исправлением; в CHANGELOG/RELEASE-NOTES пометить `vX` как отозванный (yanked), артефакты убрать из Release |
| Плохая прошивка у пользователя (firmware rollback) | прошить **проверенный откат** из пакета — оригинальную Nizar GCC 9.3.1 (`rollback-nizar-gcc9/fw-mchf.bin`, 317 644 Б, Build `Nov 24 2026 - 13:28:37`), либо `.old`-дамп предыдущей прошивки (USB-флешка или DFU); см. docs/BOOTLOADER.md §6/§8. Прежние GCC15-теги/сборки v1.0–v1.2 — **невалидны**, для отката не годятся |
| Плохой загрузчик 5.0.4 | откатить `bl-mchf-4.1.2-known-good.bin` по `0x08000000` (только SWD/DFU, живой загрузчик); см. docs/BOOTLOADER.md §5.3 |
| Настройки после отката | раскладка EEPROM между сборками различается — проверьте меню; после opt-in FreeDV-EEPROM (v1.2/B4, FreeDV удалён в B7 — история) один раз заново выбрать DigiMode; дефолты — F1+F3+F5 при включении (docs/SAFETY.md §1) |

## 8. Чек-лист релиза

| Фаза | # | Пункт | PASS-критерий |
|---|---|---|---|
| Подготовка | 1 | Версия bump в `uhsdr_version.h` и `tests/check_versions.py` | тест `version` PASS |
| | 2 | Обновлены README/BUILD/PATCHES/SAFETY/CI/CHANGELOG/RELEASE/CHECKLIST | цифры совпадают с будущим build-summary |
| | 3 | `git status` чистый | пусто |
| Сборка | 4 | `python tools/build.py clean` + `all` | exit 0, fw/bl собраны |
| | 5 | `python tests/run_all.py` | exit 0, RESULT: PASS (v1.0: 1743/0/3) |
| | 6 | `python docker/verify_artifacts.py build` | exit 0, SHA256SUMS записан |
| | 7 | Размеры/бюджеты/warnings | как в документации (v1.0/GCC9: fw 312 128; RAM 42 344; CCM 63 464; bl all 32 416; 50 строк, fw 46) |
| | 8 | (Опц.) повторная сборка `--force` | размеры/секции те же, bl побайтно |
| Упаковка | 9 | Пакет/`release/vX` по §4.1 (только default + откат + known-good; FreeDV удалён в B7, full/O3 не собираются) | все файлы на месте |
| | 10 | `SHA256SUMS.txt` | N/N сумм совпадают |
| | 11 | `RELEASE-NOTES.md` | все разделы §4.3; цифры совпадают; оговорка «на железе не испытывалась», если так |
| | 12 | Откат и known-good | `rollback-nizar-gcc9` — 317 644 Б, Build `Nov 24 2026 - 13:28:37`; `bl-mchf-4.1.2-known-good.bin` (если включён) — 31 496 Б, SHA `9332495…` |
| | 13 | `release/` не попал в git | `git status --porcelain` пуст |
| Тег | 14 | `git tag -a vX -m "…"` | `git cat-file -t vX` = tag |
| | 15 | Commit сборки и тега согласованы | diff — только docs (если так), записано в RELEASE-NOTES |
| Публикация | 16 | `git push origin main` + `--tags` | тег и main на remote |
| | 17 | Release с артефактами + SHA256SUMS (вручную по §6.1 или job'ом `release`, §6.3) | скачивание проверено по сумме |
| | 18 | GPLv3: исходники по тегу доступны, атрибуция | LICENCE.md/CREDITS.md, `UHSDR_REPO` |
| После | 19 | Записать в CHANGELOG статус ревью/испытаний | обновлено |
| | 20 | Аппаратные проверки (если были) | docs/CHECKLIST.md (v1.0), docs/VSWR.md §6, docs/BOOTLOADER.md §9 — PASS, результаты в отчёте |

## 9. История релизов (факты из git и release/)

| Релиз | Дата | Commit тега | Прошивка | Загрузчик | `release/` |
|---|---|---|---|---|---|
| **v1.0 (UB3EAO)** | **2026-11-28** | релизный коммит с кодом `ce4ee17b` + docs v1.0; annotated-тег **`v1.0`** | **312 128 Б**, `v1.0-ub3eao`, Build `Nov 28 2026 - 18:28:58` — **GCC 9.3.1, действующий релиз** | known-good 5.0.4 31 620 Б (GCC9 all — 32 416) | `release/v1.0` → `UB3EAO-RS918-N96K-v1.0.zip`; 13 SHA-256 + docs/printable |
| ~~v1.0~~ (прежний GCC15) | 2026-11-26 | `82056486` | 320 024 Б — **GCC 15.2.1, невалидна** | 4.1.2, 31 496 Б | тег удалён, заменён новым `v1.0`; каталог удалён в cleanup 2026-11-28; не прошивать |
| ~~v1.1~~ (прежний GCC15) | 2026-11-26 | `cf43b068` | 321 128 Б — **GCC 15.2.1, невалидна** | 5.0.4, 31 620 Б (+4.1.2 known-good) | тег удалён; каталог удалён в cleanup 2026-11-28; не прошивать |
| ~~v1.2~~ (прежний GCC15) | 2026-11-27 | `dc204cc1` (annotated `4ca85bba`; сборка/версия `619e9187`) | 321 392 Б — **GCC 15.2.1, невалидна** | 5.0.4, 31 620 Б (+4.1.2 known-good) | тег удалён; каталог удалён в cleanup 2026-11-28; не прошивать |
| main 34d28730 (без тега) | 2026-11-27 | `34d28730` (v1.2 + B1–B6 + GCC 9.3.1) | 312 216 Б, `v1.0-ub3eao`, Build `Nov 27 2026 - 14:55:12` (B6, история) | 5.0.4 (known-good 31 620; GCC9 all — 32 416) | пакет `release/v1.0` B6 (GCC 9.3.1; история) |
| main ce4ee17b (код релиза) | 2026-11-28 | `dc0f351e` (B7 Batch1+2) + `ce4ee17b` (удаление FreeDV/Codec2 — B7, Python3 hex2dfu) | **312 128 Б**, `v1.0-ub3eao`, Build `Nov 28 2026 - 18:28:58` | known-good 5.0.4 31 620 (пакет); GCC9 all — 32 416 | пакет `release/v1.0` (GCC 9.3.1, только default + откат + загрузчик; B7.1–B7.5 ✅) |

Сообщения тегов (для единообразия):

* **новый `v1.0`** — `UB3EAO RS918 N96K v1.0: UHSDR 2.9.48 + Nizar 96k/12k, P0-P2/A1/A2 + B1-B7, GCC 9.3.1`
  (annotated; ставится на релизный коммит);
* сообщения **прежних GCC15-тегов** `v1.0`/`v1.1`/`v1.2` (удалены) содержали «FreeDV» — это
  **история B4**; FreeDV удалён в B7 и в новых тегах/пакетах не упоминается.

> **Cleanup 2026-11-28:** удалены локальные merged-ветки `b3-b4`/`b4`/`b5`/`nizar-review`, worktrees
> `_diag/*`, reference-клон `_audit/refs/josevega-uhsdr` и каталоги старых GCC15-релизов
> `release/v1.0`–`release/v1.2`; сохранены исходный архив, `_backup`, пакет v1.0 и audit-отчёты.
> Прежние GCC15-теги `v1.0`–`v1.2` **удалены и заменены новым annotated-тегом `v1.0`**;
> теги `nizar-baseline`, `cleanup-done` и upstream-история сохранены.

## 10. Ссылки

| Документ | Что смотреть |
|---|---|
| [docs/BUILD.md](BUILD.md) | сборка, артефакты, воспроизводимость, прошивка |
| [docs/SAFETY.md](SAFETY.md) | правила эксплуатации и прошивки |
| [docs/CI.md](CI.md) | Docker/CI: живой Actions, warning-гейт, ограничения |
| [docs/BOOTLOADER.md](BOOTLOADER.md) | загрузчик 5.0.4, обновление/откат |
| [docs/VSWR.md](VSWR.md) | защита по КСВ, калибровка, стендовые сценарии |
| [docs/PATCHES.md](PATCHES.md), [docs/CHANGELOG.md](CHANGELOG.md) | состав патчей и история |
| [docs/CHECKLIST.md](CHECKLIST.md) | полевой чек-лист v1.0 (стенд): System Info, EEPROM, CAT BCD/offset, шаги 1/10 МГц, маркеры спектра, DSP-маска |
| [docs/TESTPLAN.md](TESTPLAN.md) | протокол приёмочных испытаний на столе (артефакты, прошивка, ID, VSWR) |
| [LICENCE.md](../LICENCE.md), [docs/CREDITS.md](CREDITS.md) | GPLv3 и атрибуция |
