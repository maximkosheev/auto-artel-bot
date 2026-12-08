import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from models import LoggerableModel


class OrderItem(BaseModel):
    id: int
    article_number: str | None = None
    manufacture: str | None = None
    name: str | None = None
    price: Decimal | None = None


class Order(BaseModel):
    id: int | None = None
    client_status: str | None = "Новый"
    manager: str | None = "Не назначен"
    created: datetime.datetime | None = None
    initial_requirements: str
    order_item_list: list[OrderItem] | None = None


class CreateOrderRequest(LoggerableModel):
    client_id: int
    initial_requirements: str

    def get_log_str(self):
        return '{' + (f"\"client_id\": {self.client_id}, "
                      f"\"initial_requirements\": {self.initial_requirements}") + '}'
