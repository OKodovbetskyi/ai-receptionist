from ninja import NinjaAPI, Schema

from .brain import run_turn
from .models import Conversation

api = NinjaAPI(title="AI Receptionist")


class ChatIn(Schema):
    session_id: str
    message: str


class ChatOut(Schema):
    reply: str


@api.post("/chat", response=ChatOut)
def chat(request, payload: ChatIn):
    """One chat turn. The client sends a session_id (any stable string for the
    conversation) and the caller's latest message; we return the reply."""
    conversation, _ = Conversation.objects.get_or_create(session_id=payload.session_id)
    reply = run_turn(conversation, payload.message)
    return {"reply": reply}
