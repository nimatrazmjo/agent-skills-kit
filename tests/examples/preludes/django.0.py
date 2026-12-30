from dataclasses import dataclass
from functools import partial
from typing import ClassVar

from django.contrib.auth.models import User
from django.db import models, transaction


class Order(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    sku = models.CharField(max_length=64)
    objects: ClassVar[models.Manager["Order"]]


class Stock(models.Model):
    sku = models.CharField(max_length=64, unique=True)
    quantity = models.PositiveIntegerField()
    objects: ClassVar[models.Manager["Stock"]]


class OutOfStockError(Exception):
    pass


def send_confirmation(order_id: int) -> None:
    raise NotImplementedError
