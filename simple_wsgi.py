# Простой WSGI-скрипт без Django
# Запуск: gunicorn -b 127.0.0.1:8081 wsgi_simple:application
# Открывает: http://localhost:8081

from urllib.parse import parse_qs


def application(environ, start_response):
    """WSGI-приложение: выводит GET и POST параметры"""
    
    # Парсим GET параметры из QUERY_STRING
    get_params = parse_qs(environ.get('QUERY_STRING', ''))
    
    # Парсим POST параметры из тела запроса
    post_params = {}
    try:
        content_length = int(environ.get('CONTENT_LENGTH', 0) or 0)
        if content_length > 0:
            body = environ['wsgi.input'].read(content_length).decode('utf-8')
            post_params = parse_qs(body)
    except (ValueError, KeyError):
        pass
    
    # Формируем HTML-ответ
    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>WSGI Simple App</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        table {{ border-collapse: collapse; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px 16px; }}
        th {{ background: #f5f5f5; }}
    </style>
</head>
<body>
    <h1>WSGI Simple Application</h1>
    <p><strong>Method:</strong> {environ.get('REQUEST_METHOD', 'GET')}</p>
    <p><strong>Path:</strong> {environ.get('PATH_INFO', '/')}</p>
    
    <h2>GET Parameters ({len(get_params)})</h2>
    {format_params(get_params)}
    
    <h2>POST Parameters ({len(post_params)})</h2>
    {format_params(post_params)}
    
    <h3>Test Links</h3>
    <p><a href="/?foo=bar&num=42">GET test: /?foo=bar&num=42</a></p>
    
    <form method="POST" action="/">
        <input type="text" name="username" value="test">
        <input type="text" name="email" value="test@example.com">
        <button type="submit">POST Test</button>
    </form>
</body>
</html>"""
    
    status = '200 OK'
    headers = [
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Content-Length', str(len(html.encode('utf-8')))),
    ]
    start_response(status, headers)
    return [html.encode('utf-8')]


def format_params(params):
    if not params:
        return '<p><em>No parameters</em></p>'
    rows = ''.join(f'<tr><td>{k}</td><td>{", ".join(v)}</td></tr>' for k, v in params.items())
    return f'<table><tr><th>Name</th><th>Value(s)</th></tr>{rows}</table>'