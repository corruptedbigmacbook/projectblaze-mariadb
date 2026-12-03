import json

from django.core.management.base import BaseCommand
from dashboard.models import Pole, Reading, Event, Alert


def handle_telemetry(data):

    pole = Pole.objects.get(
        pole_code=data["pole_code"]
    )

    Reading.objects.create(
        pole=pole,
        battery_level=data["battery_level"],
        led_status=data["led_status"]
    )



def handle_event(data):

    pole = Pole.objects.get(
        pole_code=data["pole_code"]
    )

    event, created = Event.objects.get_or_create(
        event_id=data["event_id"],
        defaults={
            "pole": pole,
            "event_type": data["type"],
            "occurred_at": data["timestamp"],
            "value": data.get("value"),
            "details": data.get("details", ""),
        }
    )

    if created:
        process_event(event)



def process_event(event):
    # Decide whether this event should create an alert
    if event.event_type == "collision":
        Alert.objects.create(
            pole=event.pole,
            event=event,
            message="Possible pole collision detected."
        )


class Command(BaseCommand):
    help = "Listen for MQTT messages from smart light poles"

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS("Starting MQTT listener...")
        )

        # MQTT setup would go here
        def on_message(client, userdata, msg):

            data = json.loads(
            msg.payload.decode()
            )

            if msg.topic.endswith("/telemetry"):
                handle_telemetry(data)

            elif msg.topic.endswith("/event"):
                handle_event(data)
