"""
WebSocket consumer — real-time bidirectional chat with typing indicators.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """
    Handles a single WebSocket connection for one chat session.
    Group name = session_<session_id> so agents can broadcast to the same session.
    """

    async def connect(self):
        self.session_id = self.scope["url_route"]["kwargs"]["session_id"]
        self.group_name = f"session_{self.session_id}"

        # Validate session exists
        session = await self._get_session(self.session_id)
        if session is None:
            await self.close(code=4004)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send online confirmation
        await self.send(json.dumps({"type": "connection_established", "session_id": str(self.session_id)}))
        logger.info("WebSocket connected: session=%s", self.session_id)

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        logger.info("WebSocket disconnected: session=%s code=%s", self.session_id, close_code)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "{}")
        except json.JSONDecodeError:
            await self._send_error("Invalid JSON payload.")
            return

        msg_type = data.get("type", "message")

        if msg_type == "message":
            await self._handle_message(data)
        elif msg_type == "typing":
            await self._handle_typing(data)
        elif msg_type == "ping":
            await self.send(json.dumps({"type": "pong"}))
        elif msg_type == "rate_session":
            await self._handle_rating(data)
        else:
            await self._send_error(f"Unknown message type: {msg_type}")

    # ── Incoming message ──────────────────────────────────────────────────────

    async def _handle_message(self, data: dict):
        user_text = str(data.get("text", "")).strip()
        if not user_text:
            return

        # Persist user message
        history = await self._get_history(self.session_id)
        await self._save_message(self.session_id, "user", user_text)

        # Broadcast typing indicator (bot is "thinking")
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "chat_typing", "sender": "bot", "is_typing": True},
        )

        # Run AI in thread pool (sync library call)
        from chat.ai_engine import chat as ai_chat
        from asgiref.sync import sync_to_async

        result = await sync_to_async(ai_chat)(
            user_message=user_text,
            history=history,
        )

        reply = result["reply"]
        sources = result["sources"]
        product_urls = result["product_urls"]
        tokens_used = result["tokens_used"]

        # Persist assistant message
        await self._save_message(
            self.session_id,
            "assistant",
            reply,
            tokens_used=tokens_used,
            sources=sources,
            product_urls=product_urls,
        )

        # Stop typing indicator
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "chat_typing", "sender": "bot", "is_typing": False},
        )

        # Send reply to group (all clients in this session)
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat_message",
                "role": "assistant",
                "text": reply,
                "product_urls": product_urls,
                "sources": [{"source": s["source"], "score": s["score"]} for s in sources],
            },
        )

    async def _handle_typing(self, data: dict):
        """Broadcast user typing indicator to other clients in session."""
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "chat_typing", "sender": "user", "is_typing": data.get("is_typing", False)},
        )

    async def _handle_rating(self, data: dict):
        rating = data.get("rating")
        comment = data.get("comment", "")
        if rating and 1 <= int(rating) <= 5:
            await self._save_rating(self.session_id, int(rating), comment)
            await self.send(json.dumps({"type": "rating_saved", "rating": rating}))

    # ── Group message handlers (sent FROM group TO this client) ───────────────

    async def chat_message(self, event: dict):
        await self.send(json.dumps({
            "type": "message",
            "role": event["role"],
            "text": event["text"],
            "product_urls": event.get("product_urls", []),
            "sources": event.get("sources", []),
        }))

    async def chat_typing(self, event: dict):
        await self.send(json.dumps({
            "type": "typing",
            "sender": event["sender"],
            "is_typing": event["is_typing"],
        }))

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _send_error(self, message: str):
        await self.send(json.dumps({"type": "error", "message": message}))

    @database_sync_to_async
    def _get_session(self, session_id: str):
        from chat.models import ChatSession
        try:
            return ChatSession.objects.get(id=session_id)
        except ChatSession.DoesNotExist:
            return None

    @database_sync_to_async
    def _get_history(self, session_id: str) -> list[dict]:
        from chat.models import Message
        messages = Message.objects.filter(
            session_id=session_id,
            role__in=["user", "assistant"],
        ).order_by("-created_at")[:20]
        return [{"role": m.role, "content": m.content} for m in reversed(messages)]

    @database_sync_to_async
    def _save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tokens_used: int = 0,
        sources: list | None = None,
        product_urls: list | None = None,
    ):
        from chat.models import Message
        Message.objects.create(
            session_id=session_id,
            role=role,
            content=content,
            tokens_used=tokens_used,
            sources=sources or [],
            product_urls=product_urls or [],
        )

    @database_sync_to_async
    def _save_rating(self, session_id: str, rating: int, comment: str):
        from chat.models import ChatSession
        ChatSession.objects.filter(id=session_id).update(
            rating=rating,
            rating_comment=comment,
        )
