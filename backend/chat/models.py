"""
Chat models — sessions, messages, knowledge base, canned responses.
"""
import uuid
from django.db import models
from django.utils import timezone


class ChatSession(models.Model):
    """One continuous chat session per visitor."""

    STATUS_ACTIVE = "active"
    STATUS_CLOSED = "closed"
    STATUS_WAITING = "waiting"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_CLOSED, "Closed"),
        (STATUS_WAITING, "Waiting for agent"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    site_key = models.CharField(max_length=128, db_index=True)
    visitor_name = models.CharField(max_length=120, blank=True, default="Visitor")
    visitor_email = models.EmailField(blank=True)
    visitor_phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    page_url = models.URLField(blank=True, max_length=500)  # page where chat was opened
    user_agent = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)  # 1–5 stars
    rating_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Session {self.id} — {self.visitor_name}"

    def close(self):
        self.status = self.STATUS_CLOSED
        self.ended_at = timezone.now()
        self.save(update_fields=["status", "ended_at"])


class Message(models.Model):
    """A single chat message (user or bot)."""

    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"
    ROLE_SYSTEM = "system"
    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_ASSISTANT, "Assistant"),
        (ROLE_SYSTEM, "System"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    # Metadata
    tokens_used = models.PositiveIntegerField(default=0)
    sources = models.JSONField(default=list, blank=True)  # RAG source docs
    product_urls = models.JSONField(default=list, blank=True)  # top-5 product results
    is_offline = models.BooleanField(default=False)  # sent while bot was "offline"
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.role}] {self.content[:60]}"


class OfflineMessage(models.Model):
    """Message captured when bot/agent is offline (like tawk.to's offline form)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    site_key = models.CharField(max_length=128, db_index=True)
    visitor_name = models.CharField(max_length=120)
    visitor_email = models.EmailField()
    visitor_phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Offline: {self.visitor_email} — {self.subject}"


class KnowledgeDocument(models.Model):
    """An uploaded document used to build the RAG knowledge base."""

    TYPE_CHOICES = [
        ("pdf", "PDF"),
        ("txt", "Plain Text"),
        ("url", "Web URL"),
        ("manual", "Manual Entry"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    doc_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    content = models.TextField(blank=True)   # raw text
    source_url = models.URLField(blank=True)
    file = models.FileField(upload_to="knowledge/", null=True, blank=True)
    is_indexed = models.BooleanField(default=False)
    chunk_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class CannedResponse(models.Model):
    """Predefined quick replies (like tawk.to shortcuts)."""

    shortcut = models.CharField(max_length=50, unique=True)  # e.g. "#greeting"
    message = models.TextField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.shortcut


class WidgetConfig(models.Model):
    """Per-site widget configuration."""

    site_key = models.CharField(max_length=128, unique=True)
    bot_name = models.CharField(max_length=80, default="NaijaRentPay Assistant")
    welcome_message = models.TextField(
        default="Hi! 👋 How can I help you with your rent payment today?"
    )
    offline_message = models.TextField(
        default="We're currently offline. Leave a message and we'll get back to you!"
    )
    primary_color = models.CharField(max_length=7, default="#006400")  # brand green
    is_online = models.BooleanField(default=True)
    pre_chat_form = models.BooleanField(default=False)  # require name/email before chat
    show_branding = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Widget Config — {self.site_key}"
