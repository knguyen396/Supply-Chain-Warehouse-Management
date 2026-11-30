from datetime import date, datetime
from decimal import Decimal
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10, pattern=r"^[A-Za-z0-9_-]+$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
MAX_INPUT_QUANTITY = 100_000
PositiveInt = Annotated[int, Field(gt=0, le=MAX_INPUT_QUANTITY)]
OrderQuantity = Annotated[int, Field(strict=True, ge=1, le=10_000)]
NonnegativeInt = Annotated[int, Field(ge=0, le=MAX_INPUT_QUANTITY)]
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BomComponent(Payload):
    child_component_id: Identifier
    quantity_required: Annotated[int, Field(strict=True, ge=1, le=MAX_INPUT_QUANTITY)]


class Warehouse(Payload):
    warehouse_id: Identifier
    warehouse_name: Name
    location_address: str = Field(min_length=1, max_length=4000)
    capacity: PositiveInt


class WarehouseCreate(Warehouse):
    @field_validator("warehouse_id")
    @classmethod
    def uppercase_id(cls, value: str) -> str:
        return value.upper()


class Product(Payload):
    product_id: Identifier
    product_name: Name
    unit: str = Field(min_length=1, max_length=20)
    min_reorder_level: NonnegativeInt
    unit_price: Price


class Supplier(Payload):
    supplier_id: Identifier
    supplier_name: Name
    contact_email: str = Field(min_length=1, max_length=100)
    phone_number: str = Field(min_length=1, max_length=16)
    address: str = Field(min_length=1, max_length=4000)

    @field_validator("contact_email")
    @classmethod
    def check_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^\s@]+@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}", value):
            raise ValueError("Email không đúng định dạng.")
        return value

    @field_validator("phone_number", mode="before")
    @classmethod
    def check_phone(cls, value):
        if not isinstance(value, str) or not value.strip():
            return value
        normalized = value.strip().replace(" ", "").replace("-", "")
        if not re.fullmatch(r"\+?[0-9]{10,15}", normalized):
            raise ValueError("Số điện thoại phải có 10–15 chữ số; dấu + chỉ được đặt ở đầu.")
        return normalized


class Stock(Payload):
    quantity_on_hand: NonnegativeInt


class Order(Payload):
    order_id: Identifier
    supplier_id: Identifier
    order_date: date


class Shipment(Payload):
    shipment_id: Identifier
    tracking_number: str = Field(min_length=1, max_length=50)
    source_warehouse_id: Identifier
    dest_warehouse_id: Identifier
    dispatch_date: datetime
    estimated_arrival: datetime

    @model_validator(mode="after")
    def check_route(self):
        if self.source_warehouse_id.lower() == self.dest_warehouse_id.lower():
            raise ValueError("Kho nguồn và kho đích phải khác nhau")
        if self.dispatch_date.tzinfo is not None or self.estimated_arrival.tzinfo is not None:
            raise ValueError("Sử dụng giờ địa phương cho chuyến hàng")
        if self.estimated_arrival < self.dispatch_date:
            raise ValueError("Ngày đến dự kiến phải sau hoặc bằng ngày đi")
        return self


class OrderLine(Payload):
    order_quantity: OrderQuantity
    unit_price: Price


class ShipmentLine(Payload):
    shipped_quantity: PositiveInt


class OrderStatus(Payload):
    status: Literal["Completed", "Canceled"]


class ShipmentStatus(Payload):
    status: Literal["In-Transit", "Completed", "Canceled"]
