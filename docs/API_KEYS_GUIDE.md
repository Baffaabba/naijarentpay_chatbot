# API Keys & Service URLs Guide

Everything you need to get NaijaRentPay Chatbot fully running.

---

## 1. OpenAI (GPT-4o-mini + Embeddings) ⭐ REQUIRED

| | |
|---|---|
| **Get API Key** | https://platform.openai.com/api-keys |
| **Pricing page** | https://openai.com/api/pricing |
| **GPT-4o-mini docs** | https://platform.openai.com/docs/models/gpt-4o-mini |
| **Embeddings docs** | https://platform.openai.com/docs/guides/embeddings |
| **Cookbook / examples** | https://cookbook.openai.com |
| **Usage dashboard** | https://platform.openai.com/usage |
| **Rate limits** | https://platform.openai.com/docs/guides/rate-limits |

**Models used in this project:**
- Chat: `gpt-4o-mini` — fast, cheap (~$0.15/1M input tokens)
- Embeddings: `text-embedding-3-small` — 1536 dims (~$0.02/1M tokens)

**Setup:**
1. Sign up at https://platform.openai.com
2. Add a payment method (required even for free tier)
3. Go to API Keys → Create new secret key
4. Copy the key into your `.env`: `OPENAI_API_KEY=sk-...`

---

## 2. Django Secret Key (auto-generate)

Generate a secure random key:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Paste into `.env`: `SECRET_KEY=...`

---

## 3. Redis (WebSocket Channel Layer)

Redis is required for production WebSockets (multi-server support).

### Option A — Upstash (free serverless Redis) ⭐ Recommended
| | |
|---|---|
| **Sign up** | https://upstash.com |
| **Console** | https://console.upstash.com |
| **Pricing** | https://upstash.com/pricing (free: 10K req/day) |
| **Django Channels guide** | https://upstash.com/docs/redis/integrations/django-channels |

After creating a database, copy the Redis URL:
```
REDIS_URL=rediss://default:<password>@<host>.upstash.io:6379
```

### Option B — Railway Redis
| | |
|---|---|
| **Deploy** | https://railway.app/new/template/redis |
| **Pricing** | https://railway.app/pricing (free $5/mo credit) |

---

## 4. PostgreSQL Database

### Option A — Neon (serverless Postgres, free tier) ⭐ Recommended
| | |
|---|---|
| **Sign up** | https://neon.tech |
| **Console** | https://console.neon.tech |
| **Pricing** | https://neon.tech/pricing (free: 0.5 GB) |
| **Django setup** | https://neon.tech/docs/guides/django |

```
DATABASE_URL=postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/neondb?sslmode=require
```

### Option B — Supabase
| | |
|---|---|
| **Sign up** | https://supabase.com |
| **Dashboard** | https://app.supabase.com |

### Option C — Railway Postgres
| | |
|---|---|
| **Deploy** | https://railway.app/new/template/postgresql |

---

## 5. Hosting (Deploy your Django app)

### Option A — Railway ⭐ Easiest
| | |
|---|---|
| **Sign up** | https://railway.app |
| **New project** | https://railway.app/new |
| **Django guide** | https://docs.railway.app/guides/django |
| **Pricing** | https://railway.app/pricing (free $5/mo, ~500hrs) |

Start command:
```
daphne -b 0.0.0.0 -p $PORT config.asgi:application
```

### Option B — Render
| | |
|---|---|
| **Sign up** | https://render.com |
| **Django guide** | https://render.com/docs/deploy-django |
| **Pricing** | https://render.com/pricing (free tier available) |

### Option C — DigitalOcean App Platform
| | |
|---|---|
| **Sign up** | https://www.digitalocean.com/products/app-platform |
| **Django guide** | https://docs.digitalocean.com/tutorials/app-deploy-django-gunicorn/ |

---

## 6. ChromaDB (Vector Database)

ChromaDB runs **locally** (no account needed) — data is persisted to disk.

| | |
|---|---|
| **Docs** | https://docs.trychroma.com |
| **GitHub** | https://github.com/chroma-core/chroma |
| **PyPI** | https://pypi.org/project/chromadb/ |

Set path in `.env`:
```
CHROMA_DB_PATH=./chroma_db
```

For production, use ChromaDB Cloud:
| | |
|---|---|
| **Cloud** | https://www.trychroma.com |

---

## 7. Key Reference Documents (PDFs / Guides)

### OpenAI
| Resource | URL |
|---|---|
| GPT-4o-mini model card | https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/ |
| Chat Completions API reference | https://platform.openai.com/docs/api-reference/chat |
| Function Calling guide | https://platform.openai.com/docs/guides/function-calling |
| Best practices for prompt engineering | https://help.openai.com/en/articles/6654000-best-practices-for-prompt-engineering |
| Tiktoken GitHub (tokenizer) | https://github.com/openai/tiktoken |

### Django Channels (WebSocket)
| Resource | URL |
|---|---|
| Official docs | https://channels.readthedocs.io/en/latest/ |
| Channels tutorial | https://channels.readthedocs.io/en/latest/tutorial/index.html |
| Daphne ASGI server | https://github.com/django/daphne |

### ChromaDB (RAG)
| Resource | URL |
|---|---|
| Getting started | https://docs.trychroma.com/getting-started |
| Usage guide | https://docs.trychroma.com/usage-guide |
| Embeddings | https://docs.trychroma.com/embeddings |

---

## 8. Optional Enhancements (API Keys)

### Email Notifications (for offline messages)
| Service | URL |
|---|---|
| Mailgun (Nigeria-friendly) | https://signup.mailgun.com |
| SendGrid | https://signup.sendgrid.com |
| Resend | https://resend.com/signup |

### SMS / WhatsApp (for Nigerian users)
| Service | URL |
|---|---|
| Termii (Nigerian SMS) | https://termii.com — sign up + get API key |
| Twilio | https://www.twilio.com/try-twilio |

### File Storage (for uploaded PDFs)
| Service | URL |
|---|---|
| Cloudinary | https://cloudinary.com/users/register/free |
| AWS S3 | https://aws.amazon.com/s3/ |
| Backblaze B2 | https://www.backblaze.com/b2/sign-up.htmls |

---

## Summary Checklist

- [ ] `OPENAI_API_KEY` — https://platform.openai.com/api-keys
- [ ] `SECRET_KEY` — generate with Django command above
- [ ] `DATABASE_URL` — https://neon.tech (free PostgreSQL)
- [ ] `REDIS_URL` — https://upstash.com (free serverless Redis)
- [ ] Deploy server — https://railway.app (easiest)
- [ ] `WIDGET_SITE_KEY` — any unique string for your site
