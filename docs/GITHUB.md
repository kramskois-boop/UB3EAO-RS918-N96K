# Публикация на GitHub (свой репозиторий + CI/Release)

**Репозиторий опубликован 2026-11-27:** <https://github.com/kramskois-boop/UB3EAO-RS918-N96K>
(public, ветка `main`). **Релиз v1.0:** annotated-тег **`v1.0`** на релизном коммите
(2026-11-28); прежние GCC15-теги `v1.0`/`v1.1`/`v1.2` **удалены**. CI (`host-tests` +
`docker-build`) прошёл вживую (исторически — GCC15), job `release` проверен на временном теге.
Ниже — как это устроено и как повторить для форка/переименования.

## 1. Параметры публикации (использованы)

| Параметр | Значение |
|---|---|
| GitHub-логин | **kramskois-boop** |
| Репозиторий | **UB3EAO-RS918-N96K** (public) |
| Способ входа | OAuth через GCM (браузер); токен хранится в Windows Credential Manager |
| Первый push | `main` + теги `v1.0`, `v1.1`, `v1.2` (2026-11-27; прежние GCC15) |
| Текущий тег | **annotated `v1.0`** (2026-11-28, UB3EAO); прежние GCC15-теги удалены |

Пароль от GitHub **не нужен**: используется OAuth-вход GCM (браузер или device-код), токен
хранится в Windows Credential Manager и никогда не попадает в файлы репозитория.

## 2. Создать пустой репозиторий на GitHub

> Для текущего продукта уже выполнено: репозиторий создан пустым и заполнен первым push.

1. <https://github.com/new> → Repository name: `UB3EAO-RS918-N96K`.
2. **Не** добавляйте README, .gitignore и лицензию — репозиторий должен быть пустым.
3. Public/Private — по желанию; для private также работают Actions (с лимитами минут).

## 3. Одна команда: настроить remote, проверить вход, запушить

> Для текущего продукта уже выполнено (origin = `https://github.com/kramskois-boop/UB3EAO-RS918-N96K.git`,
> `main` и теги запушены). Инструкция ниже — для повторной настройки/форка.

```powershell
powershell -ExecutionPolicy Bypass -File tools\github-setup.ps1 -User <ваш-логин>
```

Скрипт: проверит чистоту дерева, переименует legacy `origin` (df8oe/UHSDR) в `upstream`,
пропишет `origin = https://github.com/<логин>/UB3EAO-RS918-N96K.git`, проверит доступ
(`git ls-remote`) и **ничего не запушит** без `-Push`. После проверки доступа:

```powershell
powershell -ExecutionPolicy Bypass -File tools\github-setup.ps1 -User <ваш-логин> -Push
```

Скрипт запушит `main` и тег `v1.0` (прежние GCC15-теги `v1.0`–`v1.2` удалены;
остальные локальные теги — история upstream — остаются локальными). Первый push отправляет ~205 МБ упакованной истории,
это несколько минут; последующие — только новые коммиты.

### Вариант SSH (если предпочитаете ключи)

```powershell
ssh-keygen -t ed25519 -C "UB3EAO RS918 N96K"   # Enter, путь по умолчанию: %USERPROFILE%\.ssh\id_ed25519
Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub
```

Публичный ключ добавить: GitHub → Settings → SSH and GPG keys → New SSH key. Затем:

```powershell
powershell -ExecutionPolicy Bypass -File tools\github-setup.ps1 -User <ваш-логин> -Protocol ssh -Push
```

Если Windows-служба `ssh-agent` выключена (обычно так), хватает ключа без пароля; при желании
включить агент: `Set-Service ssh-agent -StartupType Manual` (нужны права администратора) —
`Start-Service ssh-agent` и `ssh-add`.

### Вариант PAT (если OAuth недоступен)

Создать fine-grained/classic token со scope `repo` (для push в приватный репозиторий — `repo`;
для правки `.github/workflows/**` — ещё `workflow`). При первом `git ls-remote`/`git push`
GCM спросит логин/пароль: в качестве пароля вставить токен. Токен сохранится в Windows
Credential Manager, не в git config.

## 4. После первого push (проверено)

1. **Actions**: <https://github.com/kramskois-boop/UB3EAO-RS918-N96K/actions> — прошли
   `host-tests` (17 с) и `docker-build` (5 мин 39 с, cold cache; далее быстрее за счёт кэша).
   Job `release` запускается только на тег `v*` и проверен на временном теге (релиз удалён).
2. **Settings → Actions → General**: разрешить Actions; для job `release` нужен доступ
   `contents: write` (уже прописан в workflow). Если организация/политика ограничивает
   token — разрешить «Read and write permissions» в Workflow permissions.
3. **Ветки/теги**: `main` защищать не обязательно, но полезно: запретить force-push и
   удаление тегов `v*` (Settings → Tags → защита тегов).
4. **Релиз**: изменения прошивки → новый тег, например:

   ```powershell
   git tag -a v1.1 -m "UB3EAO RS918 N96K v1.1: <краткий состав>"
   git push origin v1.1
   ```

   Job `release` соберёт артефакты (`tools/release.py`), проверит `SHA256SUMS.txt` и
   опубликует GitHub Release с файлами. Тело релиза — из `docs/release-notes/<tag>.md`,
   если файл есть, иначе из шаблона (шаблон содержит TODO — проверьте перед публикацией).

## 5. Безопасность

* Пароль GitHub и PAT **не** храните в файлах репозитория, remote-URL, чатах и логах.
  GCM хранит секреты в Windows Credential Manager; при компрометации — отозвать токен.
* Не добавляйте PAT в URL вида `https://user:TOKEN@github.com/...` — он попадёт в историю
  команд и `.git/config`.
* `release/`, `build/`, `*.log`, `artifacts/` уже в `.gitignore`; секретов в репозитории нет.
* Смена аккаунта: `git credential-manager github logout <account>` затем
  `git credential-manager github login`.

## 6. Проверка/диагностика

```powershell
git remote -v                          # origin -> ваш репозиторий, upstream -> df8oe/UHSDR
git credential-manager github list     # сохранённые аккаунты
git ls-remote origin | Select-Object -First 5
```

| Симптом | Причина/решение |
|---|---|
| `401/403` на `git ls-remote` | не выполнен вход: `git credential-manager github login` |
| `Repository not found` | опечатка в логине/имени или репозиторий не создан |
| `remote: Permission to ... denied` | нет прав у аккаунта; проверить `github login` |
| Push застрял на «Writing objects» | первый push большой (~205 МБ), это нормально |
| Actions не стартуют | Settings → Actions → General → Allow all actions |

## 7. Что уже сделано локально (этот коммит)

| Настройка | Значение |
|---|---|
| `remote.upstream` | `https://github.com/df8oe/UHSDR.git` (исходный проект, только для справки) |
| `remote.origin` | `https://github.com/kramskois-boop/UB3EAO-RS918-N96K.git` (настроен) |
| `user.name` / `user.email` | `UB3EAO N96K Maintainer` / `maintainer@n96k.pro` (для истории) |
| `core.autocrlf` / `core.longpaths` / `fetch.prune` | `false` / `true` / `true` |
| Credentials | Git Credential Manager 2.9.1 + Windows Credential Manager |
| Отправленные теги | действующий — `v1.0` (новый, 2026-11-28); прежние GCC15-теги v1.0–v1.2 удалены |
| Ветка | `main` (upstream `origin/main`) |
| CI | зелёный: `host-tests` + `docker-build`; `release` проверен на теге |

> Локальная настройка не меняет историю и не трогает исходную архив-папку. Скрипт можно
> запускать повторно; он идемпотентен (кроме первого переименования `origin` → `upstream`).

## 8. Текущий статус (2026-11-28, релиз v1.0)

| Пункт | Статус |
|---|---|
| Репозиторий | <https://github.com/kramskois-boop/UB3EAO-RS918-N96K> (public) |
| Ветка main | запушена (4120 коммитов истории) |
| Теги | новый annotated **v1.0** — действующий релиз; прежние GCC15-теги v1.0–v1.2 удалены |
| CI на main | **PASS**: host-tests (17 с) + docker-build (5 мин 39 с), бюджеты flash/CCM и SHA256SUMS проверены |
| Job release | **проверен** на временном теге v0.0.0-citest: артефакты + GitHub Release; тестовый релиз и тег удалены |
| Аутентификация | GCM OAuth, аккаунт kramskois-boop в Windows Credential Manager |
| Защита | рекомендуется включить защиту тегов v* и запрет force-push в main (Settings → Tags/Branches) |

