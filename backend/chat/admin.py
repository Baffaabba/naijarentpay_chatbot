"""
Admin registration for all chat models.
"""
from django.contrib import admin
from .models import (
    ChatSession,
    Message,
    OfflineMessage,
    KnowledgeDocument,
    CannedResponse,
    WidgetConfig,
)


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ["id", "role", "content", "tokens_used", "created_at"]
    fields = ["role", "content", "tokens_used", "created_at"]
    can_delete = False


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ["id", "visitor_name", "visitor_email", "status", "rating", "created_at"]
    list_filter = ["status", "site_key"]
    search_fields = ["visitor_name", "visitor_email", "id"]
    readonly_fields = ["id", "created_at", "updated_at", "ended_at"]
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["id", "session", "role", "content_preview", "tokens_used", "created_at"]
    list_filter = ["role"]
    search_fields = ["content"]
    readonly_fields = ["id", "session", "role", "content", "tokens_used", "sources", "product_urls", "created_at"]

    def content_preview(self, obj):
        return obj.content[:80]
    content_preview.short_description = "Content"


@admin.register(OfflineMessage)
class OfflineMessageAdmin(admin.ModelAdmin):
    list_display = ["visitor_email", "visitor_name", "subject", "is_resolved", "created_at"]
    list_filter = ["is_resolved"]
    actions = ["mark_resolved"]

    def mark_resolved(self, request, queryset):
        queryset.update(is_resolved=True)
    mark_resolved.short_description = "Mark selected as resolved"


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "doc_type", "is_indexed", "chunk_count", "created_at"]
    list_filter = ["doc_type", "is_indexed"]
    readonly_fields = ["is_indexed", "chunk_count", "created_at", "updated_at"]
    actions = ["reindex_documents"]

    def reindex_documents(self, request, queryset):
        from chat.views import _index_doc
        for doc in queryset:
            _index_doc(doc)
        self.message_user(request, f"Indexed {queryset.count()} document(s).")
    reindex_documents.short_description = "Re-index selected documents"


@admin.register(CannedResponse)
class CannedResponseAdmin(admin.ModelAdmin):
    list_display = ["shortcut", "message_preview", "is_active"]

    def message_preview(self, obj):
        return obj.message[:100]
    message_preview.short_description = "Message"


@admin.register(WidgetConfig)
class WidgetConfigAdmin(admin.ModelAdmin):
    list_display = ["site_key", "bot_name", "is_online", "primary_color"]
