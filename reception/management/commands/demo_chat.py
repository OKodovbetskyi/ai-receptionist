"""A scripted conversation runner, for fast iteration on the receptionist brain.

Run it with:  python manage.py demo_chat --reset

It plays the messages in SCRIPT through reception.brain.run_turn one at a time
(hitting the real Claude API, so ANTHROPIC_API_KEY must be set), prints each
reply, then shows what got logged to the database. Tweak SCRIPT, the system
prompt, or the tools and re-run to see the effect — no curl, no browser.
"""
from django.core.management.base import BaseCommand

from reception.brain import run_turn
from reception.models import Conversation, ServiceRequest

# The caller's side of a scripted conversation. Edit these to test new flows.
SCRIPT = [
    "hi, my kitchen sink is leaking and there's water all over the floor",
    "yeah it's really bad. I'm Alex, phone 07700900123, 14 Baker Street London",
]


class Command(BaseCommand):
    help = "Play a scripted conversation through the receptionist brain."

    def add_arguments(self, parser):
        parser.add_argument(
            "--session",
            default="demo-cli",
            help="Conversation session id to use (default: demo-cli).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete any existing conversation + requests for this session first.",
        )

    def handle(self, *args, **options):
        session = options["session"]

        if options["reset"]:
            Conversation.objects.filter(session_id=session).delete()
            ServiceRequest.objects.filter(session_id=session).delete()

        conversation, _ = Conversation.objects.get_or_create(session_id=session)

        for message in SCRIPT:
            self.stdout.write(self.style.HTTP_INFO(f"\nCALLER: {message}"))
            reply = run_turn(conversation, message)
            self.stdout.write(self.style.SUCCESS(f"BOT:    {reply}"))

        self.stdout.write("\n--- logged service requests ---")
        rows = ServiceRequest.objects.filter(session_id=session)
        if not rows:
            self.stdout.write("(none — the bot didn't log a request this run)")
        for r in rows:
            self.stdout.write(
                f"#{r.id} [{r.urgency}] {r.name} {r.phone} | {r.issue[:60]} | addr={r.address!r}"
            )
