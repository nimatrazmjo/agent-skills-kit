from typing import Any, ClassVar

from django.contrib.auth.models import User
from django.db import models, transaction


class Order(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    objects: ClassVar[models.Manager["Order"]]
