"""
Chat REST API views.

Endpoints:
  POST   /api/sessions/                  — create a new session
  GET    /api/sessions/<id>/             — get session + history
  POST   /api/sessions/<id>/message/     — send message (REST fallback, no WS)
  POST   /api/sessions/<id>/rate/        — rate the chat
  POST   /api/sessions/<id>/close/       — close the session
  POST   /api/offline/                   — submit offline message
  GET    /api/canned/                    — list canned responses
  GET    /api/widget-config/<site_key>/  — get widget config (public)
  POST   /api/knowledge/upload/          — upload knowledge document (admin)
  POST   /api/knowledge/<id>/index/      — trigger re-indexing (admin)
"""
import logging
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import (
    ChatSession,
    Message,
    OfflineMessage,
    KnowledgeDocument,
    CannedResponse,
    WidgetConfig,
)
from .serializers import (
    ChatSessionSerializer,
    CreateSessionSerializer,
    SendMessageSerializer,
    OfflineMessageSerializer,
    KnowledgeDocumentSerializer,
    CannedResponseSerializer,
    WidgetConfigSerializer,
    RatingSerializer,
)

logger = logging.getLogger(__name__)


# ── Session ───────────────────────────────────────────────────────────────────

@api_view(["POST"])
def create_session(request):
    """Start a new chat session. Returns session_id for WebSocket connection."""
    ser = CreateSessionSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    data = ser.validated_data

    # Get real IP (handle proxied requests)
    ip = _get_client_ip(request)

    session = ChatSession.objects.create(
        site_key=data["site_key"],
        visitor_name=data["visitor_name"],
        visitor_email=data.get("visitor_email", ""),
        visitor_phone=data.get("visitor_phone", ""),
        page_url=data.get("page_url", ""),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
        ip_address=ip,
    )

    return Response(
        {
            "session_id": str(session.id),
            "ws_url": f"/ws/chat/{session.id}/",
            "status": session.status,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
def session_detail(request, session_id):
    """Get session metadata + chat history."""
    session = _get_session_or_404(session_id)
    return Response(ChatSessionSerializer(session).data)


@api_view(["POST"])
def send_message(request, session_id):
    """
    REST fallback for sending a message (when WebSocket is unavailable).
    Returns the AI reply synchronously.
    """
    session = _get_session_or_404(session_id)

    if session.status == ChatSession.STATUS_CLOSED:
        return Response({"error": "Session is closed."}, status=status.HTTP_400_BAD_REQUEST)

    # Rate limit: max messages per session
    msg_count = Message.objects.filter(session=session, role="user").count()
    if msg_count >= settings.MAX_MESSAGES_PER_SESSION:
        return Response({"error": "Message limit reached for this session."}, status=400)

    ser = SendMessageSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    user_text = ser.validated_data["text"]

    # Save user message
    Message.objects.create(session=session, role="user", content=user_text)

    # Get history for context
    history = list(
        Message.objects.filter(session=session, role__in=["user", "assistant"])
        .order_by("-created_at")[:20]
        .values("role", content=models_content("content"))
    )

    # Get widget config for bot name
    try:
        cfg = WidgetConfig.objects.get(site_key=session.site_key)
        bot_name = cfg.bot_name
    except WidgetConfig.DoesNotExist:
        bot_name = settings.WIDGET_BOT_NAME

    # Run AI
    from .ai_engine import chat as ai_chat

    result = ai_chat(
        user_message=user_text,
        history=[{"role": m.role, "content": m.content} for m in
                 Message.objects.filter(session=session, role__in=["user", "assistant"])
                 .order_by("-created_at")[:20]][::-1],
        bot_name=bot_name,
    )

    # Save assistant reply
    Message.objects.create(
        session=session,
        role="assistant",
        content=result["reply"],
        tokens_used=result["tokens_used"],
        sources=result["sources"],
        product_urls=result["product_urls"],
    )

    return Response(
        {
            "reply": result["reply"],
            "product_urls": result["product_urls"],
            "sources": [{"source": s["source"], "score": s["score"]} for s in result["sources"]],
            "tokens_used": result["tokens_used"],
        }
    )


@api_view(["POST"])
def close_session(request, session_id):
    session = _get_session_or_404(session_id)
    session.close()
    return Response({"status": "closed"})


@api_view(["POST"])
def rate_session(request, session_id):
    session = _get_session_or_404(session_id)
    ser = RatingSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    session.rating = ser.validated_data["rating"]
    session.rating_comment = ser.validated_data.get("comment", "")
    session.save(update_fields=["rating", "rating_comment"])
    return Response({"status": "rated", "rating": session.rating})


# ── Offline Messages ──────────────────────────────────────────────────────────

@api_view(["POST"])
def offline_message(request):
    """Submit a message when the bot/agent is offline."""
    ser = OfflineMessageSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    msg = ser.save()
    return Response(
        {"id": str(msg.id), "status": "received"},
        status=status.HTTP_201_CREATED,
    )


# ── Canned Responses ──────────────────────────────────────────────────────────

@api_view(["GET"])
def canned_responses(request):
    """Return all active canned responses (for widget quick-reply buttons)."""
    qs = CannedResponse.objects.filter(is_active=True).order_by("shortcut")
    return Response(CannedResponseSerializer(qs, many=True).data)


# ── Widget Config ─────────────────────────────────────────────────────────────

@api_view(["GET"])
def widget_config(request, site_key):
    """Return public widget configuration for a given site key."""
    try:
        cfg = WidgetConfig.objects.get(site_key=site_key)
    except WidgetConfig.DoesNotExist:
        # Return defaults
        return Response(
            {
                "site_key": site_key,
                "bot_name": settings.WIDGET_BOT_NAME,
                "welcome_message": "Hi! 👋 How can I help you today?",
                "offline_message": "We're currently offline. Leave a message!",
                "primary_color": "#006400",
                "is_online": True,
                "pre_chat_form": False,
                "show_branding": True,
            }
        )
    return Response(WidgetConfigSerializer(cfg).data)


# ── Knowledge Base ────────────────────────────────────────────────────────────

@api_view(["POST"])
def upload_knowledge(request):
    """
    Upload a text/PDF document to the knowledge base.
    Requires admin authentication.
    """
    if not request.user.is_staff:
        return Response({"error": "Admin required."}, status=status.HTTP_403_FORBIDDEN)

    ser = KnowledgeDocumentSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    doc = ser.save()

    # Auto-index text documents immediately
    if doc.doc_type in ("txt", "manual") and doc.content:
        _index_doc(doc)

    return Response(KnowledgeDocumentSerializer(doc).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def index_knowledge(request, doc_id):
    """Trigger (re-)indexing of a knowledge document."""
    if not request.user.is_staff:
        return Response({"error": "Admin required."}, status=status.HTTP_403_FORBIDDEN)

    try:
        doc = KnowledgeDocument.objects.get(id=doc_id)
    except KnowledgeDocument.DoesNotExist:
        return Response({"error": "Not found."}, status=404)

    chunk_count = _index_doc(doc)
    return Response({"status": "indexed", "chunk_count": chunk_count})


# ── Search (product URL retrieval) ────────────────────────────────────────────

@api_view(["GET"])
def search_products(request):
    """
    Semantic search over the knowledge base.
    Returns top-5 product URLs. Query param: ?q=<search term>
    """
    query = request.GET.get("q", "").strip()
    if not query:
        return Response({"error": "Query parameter 'q' is required."}, status=400)

    from .ai_engine import retrieve, extract_product_urls

    results = retrieve(query, n_results=10)
    product_urls = extract_product_urls(results)

    return Response(
        {
            "query": query,
            "product_urls": product_urls,
            "results": [
                {"text": r["text"][:200], "source": r["source"], "score": r["score"]}
                for r in results[:5]
            ],
        }
    )


# ── Internals ─────────────────────────────────────────────────────────────────

def _get_session_or_404(session_id: str) -> ChatSession:
    try:
        return ChatSession.objects.get(id=session_id)
    except (ChatSession.DoesNotExist, ValueError):
        from rest_framework.exceptions import NotFound
        raise NotFound("Chat session not found.")


def _get_client_ip(request) -> str | None:
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip or None


def _index_doc(doc: KnowledgeDocument) -> int:
    from .ai_engine import index_document

    text = doc.content
    if not text and doc.file:
        with doc.file.open("rb") as f:
            raw = f.read()
        from .chunker import chunk_pdf_bytes
        from .ai_engine import index_chunks
        chunks = chunk_pdf_bytes(raw, source=doc.title)
        count = index_chunks(chunks, doc_id=str(doc.id))
        doc.is_indexed = True
        doc.chunk_count = count
        doc.save(update_fields=["is_indexed", "chunk_count"])
        return count

    count = index_document(str(doc.id), text, source=doc.source_url or doc.title)
    doc.is_indexed = True
    doc.chunk_count = count
    doc.save(update_fields=["is_indexed", "chunk_count"])
    return count


# Fix: helper to support values() with renamed field
def models_content(field_name):
    """Workaround for using field name alias in values() call."""
    return field_name
