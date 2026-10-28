# TeamFinder

Дипломный проект, вариант 3 (необходимые навыки у проектов и фильтр проектов по навыкам).
Django 5.2 + PostgreSQL в докере. Нужен Python 3.11 или новее.

## Как запустить

Создать и активировать виртуальное окружение, поставить зависимости:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Скопировать `.env_example` в `.env`.

Поднять базу (она будет на порту 5436, поэтому в docker-compose поменял порт на `5436:5432`):

```
docker compose up -d
```

Применить миграции, загрузить тестовые данные и запустить сервер:

```
python manage.py migrate
python manage.py loaddata fixtures/test_data.json
python manage.py runserver
```

Тесты запускаются так:

```
python manage.py test
```

## Тестовые пользователи

У всех пароль `password`, у каждого есть свой проект:
maria@yandex.ru, ivan@yandex.ru, anna@yandex.ru, dmitry@yandex.ru

Админ: admin@yandex.ru, пароль `admin`.

## Что сделал не совсем как в задании

- `skills` у проекта сделал через ManyToMany, потому что навыков у проекта может быть несколько.
- В ответе на добавление навыка кроме `skill_id`, `created` и `added` ещё отдаются `id` и `name`,
  без них skills.js не может сразу показать новый навык.
- С корня редирект идёт на `/projects/list/`, так как все ссылки в шаблонах ведут туда.

## Автор

GitHub: https://github.com/acepetin

Почта: acepetin@yandex.ru
