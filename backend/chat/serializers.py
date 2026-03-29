"""
DRF serializers for chat models.
"""
from rest_framework import serializers
from .models import (
    ChatSession,
    Message,
    OfflineMessage,
    KnowledgeDocument,
    CannedResponse,
    WidgetConfig,
)


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "product_urls", "sources", "created_at"]
        read_only_fields = fields


class ChatSessionSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatSession
        fields = [
            "id",
            "visitor_name",
            "visitor_email",
            "visitor_phone",
            "status",
            "page_url",
            "rating",
            "rating_comment",
            "created_at",
            "messages",
        ]
        read_only_fields = ["id", "status", "created_at"]


class CreateSessionSerializer(serializers.Serializer):
    site_key = serializers.CharField(max_length=128)
    visitor_name = serializers.CharField(max_length=120, default="Visitor")
    visitor_email = serializers.EmailField(required=False, default="")
    visitor_phone = serializers.CharField(max_length=20, required=False, default="")
    page_url = serializers.URLField(required=False, default="", max_length=500)


class SendMessageSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=2000)


class OfflineMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfflineMessage
        fields = [
            "id",
            "visitor_name",
            "visitor_email",
            "visitor_phone",
            "subject",
            "message",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class KnowledgeDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeDocument
        fields = [
            "id",
            "title",
            "doc_type",
            "content",
            "source_url",
            "file",
            "is_indexed",
            "chunk_count",
            "created_at",
        ]
        read_only_fields = ["id", "is_indexed", "chunk_count", "created_at"]


class CannedResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = CannedResponse
        fields = ["id", "shortcut", "message", "is_active"]


class WidgetConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = WidgetConfig
        fields = [
            "site_key",
            "bot_name",
            "welcome_message",
            "offline_message",
            "primary_color",
            "is_online",
            "pre_chat_form",
            "show_branding",
        ]


class RatingSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=500, required=False, default="")
