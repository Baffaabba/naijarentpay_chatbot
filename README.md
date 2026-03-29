# NaijaRentPay Chatbot

AI-powered embeddable chat widget for NaijaRentPay.

## Quick Start

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env — add OPENAI_API_KEY
python manage.py migrate
python manage.py createsuperuser
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

## Embed in any HTML page

```html
<script>
  (function(w,d,s,k,u){
    w.NRPChat=w.NRPChat||{};w.NRPChat.siteKey=k;w.NRPChat.serverUrl=u;
    var t=d.createElement(s);t.async=1;
    t.src=u+'/widget/chat.js?key='+k;
    (d.head||d.body).appendChild(t);
  })(window,document,'script','YOUR_SITE_KEY','https://your-server.com');
</script>
```

## See docs/API_KEYS_GUIDE.md for all service URLs and API keys.
