"""The receptionist 'brain': runs a Claude tool-use loop for one chat turn.

This is the agent. Claude reads the conversation, decides what to say, and
decides when it has enough information to log a service request by calling the
`log_service_request` tool. We execute that tool (writing to the DB) and hand
the result back, looping until Claude is done talking for this turn.
"""
import anthropic

from .models import ServiceRequest

# Reads ANTHROPIC_API_KEY from the environment. Don't hardcode a key.
client = anthropic.Anthropic()

# Opus is the most capable model. For a high-volume receptionist you'd likely
# switch to "claude-sonnet-4-6" or "claude-haiku-4-5" for lower cost/latency
# once the conversation logic is dialed in — that's a tuning call for later.
MODEL = "claude-opus-4-8"

BUSINESS_NAME = "Rapid Response Plumbing & Electrical"

SYSTEM_PROMPT = f"""\
You are the virtual receptionist for {BUSINESS_NAME}, a home-services company
covering plumbing and electrical work. You answer chats warmly and efficiently.
Your job is NOT to solve the problem — it is to triage it and capture the
details so a technician can call the customer back.

Business facts:
- Hours: Mon-Sat, 7am-7pm. Closed Sundays.
- Service area: the greater metro area, within ~30 miles of downtown.
- We handle: leaks, blocked drains, water heaters, lighting, fuse/breaker
  problems, rewiring, and general plumbing and electrical repairs.
- We do NOT do gas appliances, HVAC, or roofing — politely refer those elsewhere.
- Pricing: the call-out fee is $89, credited toward the job if they proceed.
  Exact quotes are given on site. Do not invent specific prices beyond that.

How to behave:
- Greet the caller and ask how you can help.
- Find out (a) what the problem is, (b) how urgent it is, and (c) their name,
  phone number, and address.
- Urgency levels: an active leak/flood, no power, sparks, or anything unsafe is
  "emergency"; something broken but not dangerous is "urgent"; quotes and
  non-urgent jobs are "routine".
- Once you have the name, phone number, the issue, and an urgency, call the
  `log_service_request` tool to record it. For emergencies, reassure them that
  someone will call back right away.
- Keep replies short and conversational — this is a phone-style chat, not email.
- Never promise a specific arrival time; we schedule a callback, not the visit.
- If a request is out of scope, say so plainly and point them to the right trade.
"""

TOOLS = [
    {
        "name": "log_service_request",
        "description": (
            "Record a customer's service request so a technician can call them "
            "back. Only call this once you have at least the customer's name, "
            "phone number, a description of the issue, and an urgency level."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Customer's full name"},
                "phone": {"type": "string", "description": "Callback phone number"},
                "issue": {"type": "string", "description": "Description of the problem"},
                "urgency": {
                    "type": "string",
                    "enum": ["emergency", "urgent", "routine"],
                    "description": (
                        "emergency = unsafe or active damage; urgent = broken but "
                        "safe; routine = quote or non-urgent job"
                    ),
                },
                "address": {"type": "string", "description": "Service address, if given"},
                "preferred_window": {
                    "type": "string",
                    "description": "When the customer would like the callback, if mentioned",
                },
            },
            "required": ["name", "phone", "issue", "urgency"],
        },
    }
]


def _run_tool(name, tool_input, session_id):
    """Execute a tool Claude asked for and return a result string for it."""
    if name == "log_service_request":
        req = ServiceRequest.objects.create(
            name=tool_input["name"],
            phone=tool_input["phone"],
            issue=tool_input["issue"],
            urgency=tool_input["urgency"],
            address=tool_input.get("address", ""),
            preferred_window=tool_input.get("preferred_window", ""),
            session_id=session_id,
        )
        return (
            f"Logged service request #{req.id} with urgency '{req.urgency}'. "
            "A technician will call the customer back."
        )
    return f"Unknown tool: {name}"


def run_turn(conversation, user_message):
    """Advance one chat turn. Saves the updated transcript on the conversation
    and returns the assistant's final text reply.

    The transcript is stored as plain dicts (block.model_dump()) so it's
    JSON-serializable for the DB and replayable into the API next turn.
    """
    messages = list(conversation.transcript)
    messages.append({"role": "user", "content": user_message})

    # Agentic loop: keep going as long as Claude wants to call tools.
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Store the assistant turn (text + any tool_use blocks) as dicts.
        messages.append(
            {"role": "assistant", "content": [b.model_dump() for b in response.content]}
        )

        if response.stop_reason != "tool_use":
            break

        # Run every tool Claude requested, then return all results together
        # in a single user message (required by the API).
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = _run_tool(block.name, block.input, conversation.session_id)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    conversation.transcript = messages
    conversation.save()

    # The reply is the text block(s) from the final assistant turn.
    return "".join(b.text for b in response.content if b.type == "text")
