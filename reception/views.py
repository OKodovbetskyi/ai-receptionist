from django.shortcuts import render


def chat_page(request):
    """Serve the chat UI. All the conversation logic lives in the /api/chat
    endpoint (reception/api.py); this view just renders the page."""
    return render(request, "reception/chat.html")
