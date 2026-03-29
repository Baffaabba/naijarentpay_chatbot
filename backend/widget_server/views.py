"""Widget server views — serves embeddable chat.js."""
import os
from django.conf import settings
from django.http import HttpResponse, Http404
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET


@require_GET
@cache_control(max_age=300, public=True)
def serve_widget_js(request):
    """GET /widget/chat.js?key=<site_key>"""
    site_key = request.GET.get("key", "")
    if not site_key:
        return HttpResponse("/* Missing site key */", content_type="application/javascript", status=400)
    js_path = os.path.join(settings.BASE_DIR, "static", "widget", "naijarentpay-chat.js")
    if not os.path.exists(js_path):
        raise Http404("Widget not found")
    with open(js_path, "r", encoding="utf-8") as f:
        js_content = f.read()
    scheme = "https" if request.is_secure() else "http"
    server_url = f"{scheme}://{request.get_host()}"
    # Escape braces for JS object literal inside f-string
    bootstrap = (
        "/* NaijaRentPay Chat Widget */\n"
        f"window.NRPChat = window.NRPChat || {{}};"
        f"window.NRPChat.siteKey = window.NRPChat.siteKey || \"{site_key}\";\n"
        f"window.NRPChat.serverUrl = window.NRPChat.serverUrl || \"{server_url}\";\n"
    )
    return HttpResponse(bootstrap + js_content, content_type="application/javascript; charset=utf-8")


@require_GET
def widget_demo(request):
    """GET /widget/demo/ — renders a demo page to test the widget."""
    site_key = request.GET.get("key", getattr(settings, "WIDGET_SITE_KEY", "demo"))
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NaijaRentPay Chat Demo</title>
  <style>
    body{{font-family:sans-serif;background:#f5f5f5;display:flex;align-items:center;
         justify-content:center;min-height:100vh;margin:0;flex-direction:column;gap:20px}}
    h1{{color:#006400}}
    .card{{background:#fff;padding:24px;border-radius:12px;box-shadow:0 2px 12px rgba(0,0,0,.08);max-width:600px;width:90%}}
    pre{{background:#1e1e1e;color:#d4d4d4;padding:16px;border-radius:10px;overflow-x:auto;font-size:13px;line-height:1.6}}
    code{{background:#f0f4f0;padding:2px 8px;border-radius:4px;font-size:13px}}
  </style>
</head>
<body>
  <div class="card">
    <h1>NaijaRentPay Chat Widget Demo</h1>
    <p>The chat widget should appear in the <strong>bottom-right corner</strong>.</p>
    <p><strong>Site Key:</strong> <code>{site_key}</code></p>
    <hr/>
    <h3>Paste this into any HTML page:</h3>
    <pre>&lt;script&gt;
(function(w,d,s,k,u){{
  w.NRPChat=w.NRPChat||{{}};
  w.NRPChat.siteKey=k;
  w.NRPChat.serverUrl=u;
  var t=d.createElement(s);t.async=1;
  t.src=u+'/widget/chat.js?key='+k;
  (d.head||d.body).appendChild(t);
}})(window,document,'script',
   '{site_key}',
   'https://YOUR-SERVER.com');
&lt;/script&gt;</pre>
  </div>
  <script>
    (function(w,d,s,k,u){{
      w.NRPChat=w.NRPChat||{{}};w.NRPChat.siteKey=k;w.NRPChat.serverUrl=u;
      var t=d.createElement(s);t.async=1;
      t.src=(u||'')+'/widget/chat.js?key='+k;
      (d.head||d.body).appendChild(t);
    }})(window,document,'script','{site_key}','');
  </script>
</body>
</html>"""
    return HttpResponse(html, content_type="text/html")
