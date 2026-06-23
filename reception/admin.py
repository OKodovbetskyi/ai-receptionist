from django.contrib import admin

from .models import Conversation, ServiceRequest


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "urgency", "issue", "preferred_window", "created_at")
    list_filter = ("urgency", "created_at")
    search_fields = ("name", "phone", "issue")


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("session_id", "created_at", "updated_at")
    readonly_fields = ("transcript", "created_at", "updated_at")
