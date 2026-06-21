# Конфигурация gunicorn для Django приложения
# Запуск: gunicorn -c gunicorn_conf.py Web11Project.wsgi:application

# На каком адресе и порту слушать
bind = "0.0.0.0:8000"

# Количество воркеров (по заданию — 2)
workers = 2

# Тип воркера: sync — синхронные (подходит для Django)
worker_class = "sync"

# Максимум подключений на воркер
worker_connections = 1000

# Таймаут (секунды)
timeout = 30

# Keep-alive соединения
keepalive = 2

# Логирование
accesslog = "-"      # "-" = stdout (видно в docker logs)
errorlog = "-"
loglevel = "info"

# Имя процесса
proc_name = "askpupkin"

# Не демонизировать (важно для Docker)
daemon = False