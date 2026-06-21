# Используем официальный Python образ
FROM python:3.11-slim

# Системные зависимости для PostgreSQL
# libpq-dev — клиентская библиотека PostgreSQL
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Рабочая директория внутри контейнера
WORKDIR /app

# Устанавливаем Python зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код проекта
COPY . .

# Собираем статику (игнорируем ошибки, если БД ещё нет)
RUN python manage.py collectstatic --noinput || true

# Создаём непривилегированного пользователя (безопасность)
RUN useradd -m -r appuser && chown -R appuser:appuser /app
USER appuser

# Открываем порт для gunicorn
EXPOSE 8000

# Команда по умолчанию при запуске контейнера
CMD ["gunicorn", "-c", "gunicorn_conf.py", "Web11Project.wsgi:application", "--bind", "0.0.0.0:8000"]