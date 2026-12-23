# [AstraScout](https://artemdobry.github.io/AstraScout/)

Каталог студенческих соревнований. Избранное, статусы и заметки хранятся в браузере на устройстве. GitHub Actions ежедневно проверяет открытые источники в 06:27 МСК. Время запуска может сдвигаться. Ручной запуск доступен владельцу в Actions → AstraScout → Run workflow.

Для локальной сборки установите beautifulsoup4 в окружение Python 3.12 и выполните `python app/build.py`. Готовая страница появится в public/index.html. Флаг `--refresh` обновляет публичный каталог. Проверки запускаются через `python -m unittest discover -s app`.
