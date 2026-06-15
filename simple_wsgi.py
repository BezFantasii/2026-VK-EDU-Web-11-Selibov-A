from urllib.parse import parse_qs

def simple_app(environ, start_response):
    status = "200 OK"
    response_headers = [("Content-Type", "text/html; charset=utf-8")]
    start_response(status, response_headers)
    
    method = environ.get("REQUEST_METHOD", "GET")
    query_string = environ.get("QUERY_STRING", "")
    get_params = parse_qs(query_string)
    
    content_length = int(environ.get("CONTENT_LENGTH", 0) or 0)
    post_params = {}
    if method == "POST" and content_length > 0:
        post_data = environ["wsgi.input"].read(content_length)
        post_params = parse_qs(post_data.decode("utf-8"))
    
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>WSGI Test</title></head>
<body>
<h1>WSGI Simple App</h1>
<p><strong>Method:</strong> {method}</p>
<p><strong>GET Parameters:</strong></p>
<ul>{"".join(f"<li>{k}: {v[0] if len(v)==1 else v}</li>" for k,v in get_params.items()) or "<li>none</li>"}</ul>
<p><strong>POST Parameters:</strong></p>
<ul>{"".join(f"<li>{k}: {v[0] if len(v)==1 else v}</li>" for k,v in post_params.items()) or "<li>none</li>"}</ul>
</body></html>"""
    
    return [html.encode("utf-8")]

application = simple_app