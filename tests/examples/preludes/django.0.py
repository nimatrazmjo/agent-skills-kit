from dataclasses import dataclass
from typing import ClassVar

from django.contrib.auth.models import User
from django.db import models, transaction


class Order(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    sku = models.CharField(max_length=64)
    objects: ClassVar[models.Manager["Order"]]
