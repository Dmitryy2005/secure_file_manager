# Secure File Manager

Консольный файловый менеджер на Python с использованием SQLite и механизмами защиты от распространённых угроз безопасности.

## 1. Возможности проекта

- Регистрация и авторизация пользователей.
- Создание, чтение и удаление файлов.
- Экспорт и импорт данных в формате JSON.
- Создание и распаковка ZIP-архивов.
- Защита от Path Traversal.
- Защита от SQL Injection.
- Защита от Zip Slip и Zip Bomb.

## 2. Используемые технологии

- Python 3.12
- SQLite
- pytest
- Docker
- Git
- GitHub Actions
- Semgrep

## 3. Установка проекта

Клонирование репозитория:

```bash
git clone https://github.com/Dmitryy2005/secure_file_manager.git
cd secure_file_manager
```

Создание виртуального окружения:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Установка зависимостей:

```bash
pip install -r requirements-dev.txt
```

## 4. Запуск приложения

```bash
python main.py
```

## 5. Запуск тестов

```bash
python -m pytest tests -v
```

Для формирования отчёта:

```bash
mkdir -p reports
python -m pytest tests -v --junitxml=reports/junit-report.xml
```

## 6. Сборка Docker-образа

```bash
docker build -t secure-file-manager:latest .
```

Запуск контейнера:

```bash
docker run --rm -it secure-file-manager:latest
```

## 7. CI/CD

В проекте настроен конвейер CI/CD на основе GitHub Actions.

Конфигурация находится в файле `.github/workflows/main.yml`.

Конвейер включает четыре этапа:

1. Build — проверка синтаксиса и подготовка сборки.
2. Test — автоматический запуск тестов с помощью pytest.
3. SAST — статический анализ безопасности с помощью Semgrep.
4. Deploy — сборка, проверка и сохранение Docker-образа.

Для локального запуска конвейера используется инструмент act.

## 8. Результаты проверки

При локальном запуске CI/CD успешно выполнены все четыре этапа. Автоматизированные тесты завершились с результатом 13 passed. Статический анализ Semgrep не обнаружил блокирующих замечаний в рамках использованного набора правил.

## 9. Репозиторий

Исходный код проекта:

https://github.com/Dmitryy2005/secure_file_manager
