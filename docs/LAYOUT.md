# Структура проекта: состояние и план

**Дата:** 2026-11-28, релиз **v1.0** (код `ce4ee17b`, annotated-тег `v1.0`).
Источник: `_audit/dev/structure-review.md`.

## 1. Текущая структура (после B7, релиз v1.0)

```
UB3EAO_RS918_N96K/
  .github/          CI (build.yml), ISSUE_TEMPLATE.md (перенесён)
  docker/           verify_artifacts.py; Dockerfile — в корне (P2: перенести сюда)
  docs/             15 продуктовых .md (flat); generated/ игнорируется
  mchf-eclipse/     прошивка: drivers/, src/, hardware/, misc/, basesw/ (vendor F4/F7/H7),
                    useful_manuals/ (upstream PDF 12 МБ), support/ (hex2dfu, Eclipse, меню)
  tests/            host-тесты, golden EEPROM, build_config_known_breakage.txt
  tools/            build.py, release.py, check_*
  release/          ignored, релизный пакет v1.0 (не в git)
  README.md, PLAN-DEV.md, CONTRIBUTING.md, LICENCE.md, .gitignore, .gitattributes
```

**Решения:** `mchf-eclipse` **не переименовывать** (1 073 вхождения в 46 файлах, build.py, Docker,
Eclipse/upstream-диффы); `basesw` vendor F4 обязателен, F7/H7 (57 МБ) сохранён, сборка только F4;
`docs/` — продуктовые, upstream-документация остаётся в `mchf-eclipse/`.

## 2. Выполнено

- удалены `build-b7*` (569 МБ) и остальные `build-*`; канонический каталог — `build/` (build.py);
- удалены мёртвые `drivers/diag/{Trace.c,Trace.h,trace_impl.c}` и `i_tx_filter_wide_old.h`;
- удалены tracked-файлы `.settings/` (Eclipse) + `.settings/` в `.gitignore`;
- `.gitignore`: `*.dfu`, `.settings/`; `ISSUE_TEMPLATE.md` → `.github/`;
- `.git` ужат: 265 → 84,1 МБ (удалены устаревшие upstream remote-refs/теги после git gc);
- build-артефакты не попадают в git; `release/` ignored;
- рабочая папка: удалены `_tmp` (433 МБ), `_audit/venv` (450 МБ), старые build-* (2,7 ГБ);
- upstream-история 2.10–2.12 сохранена во внешнем bundle `_backup/uhsdr-upstream-all-2026-11-28.bundle` (200 МБ), восстанавливается при необходимости.

## 3. P2 (после B8, не ломая сборку)

| # | Изменение | Риск |
|---|---|---|
| 1 | `Dockerfile` → `docker/Dockerfile` + обновить 22 ссылки в 10 файлах/CI | S/M |
| 2 | `settings.xml` → `mchf-eclipse/support/eclipse/` + ссылка в README | S |
| 3 | `docs/release-notes/` для v1.1 | S |
| 4 | README: единая секция ограничений F7/H7 (исправлено частично) | S |
| 5 | `build-*/` в докerignore/CI кэше; канонический `build/` | S |
| 6 | удаление/архивация `useful_manuals/oldguides` (3,76 МБ), `support/python`, `support/ui-0405*` (0 ссылок) | S |
| 7 | `#if 0`-блоки (1 992 строки) и 21 неиспользуемая функция — только выборочно, с ревью | M |

## 4. Не делать

- Переименование `mchf-eclipse`, `basesw` → submodule, `filter-repo`/partial clone;
- удаление F7/H7 vendor до отдельного решения;
- массовое форматирование/переписывание Nizar-кода и объясняющих комментариев;
- сжатие README/дедупликация docs без необходимости.

## 5. Git-гигиена

- Только `main`; удалённые ветки не восстанавливать; remote только `main`;
- Крупные артефакты (`release/`, `build/`) — ignored;
- Тег **v1.0** — новый annotated (UB3EAO, 2026-11-28); прежние GCC15-теги v1.0–v1.2 удалены;
  следующий тег — v1.1 после стенда B8.
