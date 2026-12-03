from django.contrib.gis.db import models

# Create your models here.

class Pole(models.Model):
    pole_code = models.CharField(
        max_length=50,
        unique=True
    )

    location = models.ForeignKey(
        "Location",
        on_delete=models.PROTECT,
        related_name="poles"
    )

    position = models.PointField(
            srid=4326
            )
    status = models.CharField(
        max_length=20,
        default="offline"
    )

    installed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    last_seen_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.pole_code



class Reading(models.Model):
    pole = models.ForeignKey(
        Pole,
        on_delete=models.CASCADE,
        related_name="readings"
    )

    timestamp = models.DateTimeField(auto_now_add=True)

    battery_level = models.FloatField()

    led_status = models.BooleanField()

    battery_voltage_v = models.FloatField(
    null=True,
    blank=True
)
    lamp_power_w = models.FloatField(
    null=True,
    blank=True
)
    solar_input_w = models.FloatField(
    null=True,
    blank=True
)

    ambient_light_lux = models.FloatField(
    null=True,
    blank=True
)

    controller_temp_c = models.FloatField(
    null=True,
    blank=True
)

class Event(models.Model):
    pole = models.ForeignKey(
        Pole,
        on_delete=models.CASCADE,
        related_name="events"
    )


    event_id = models.CharField(
        max_length=100,
        unique=True
    )


    event_type = models.CharField(max_length=50)


    occurred_at = models.DateTimeField()

    received_at = models.DateTimeField(
        auto_now_add=True
    )


    details = models.TextField(
        blank=True
    )



class Alert(models.Model):
    pole = models.ForeignKey(
        Pole,
        on_delete=models.CASCADE,
        related_name="alerts"
    )

    alert_type = models.CharField(max_length=50)

    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    resolved = models.BooleanField(default=False)


class Location(models.Model):
    city = models.CharField(max_length=100)
    street = models.CharField(max_length=200)


    def __str__(self):
        return f"{self.street}, {self.city}"
