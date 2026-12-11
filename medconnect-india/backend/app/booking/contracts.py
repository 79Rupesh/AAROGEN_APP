from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

Money = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Pin = Annotated[str, Field(pattern=r"^[1-9][0-9]{5}$")]
Code = Annotated[
    str, Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9][A-Z0-9_.-]*$")
]
Method = Literal["BRANCH", "HOME"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Schedule(Input):
    city: str = Field(min_length=1, max_length=100)
    district: str = Field(min_length=1, max_length=100)
    pin: Pin
    address: str = Field(min_length=3, max_length=220)
    contact: str = Field(min_length=3, max_length=40)
    email: str | None = Field(default=None, max_length=150)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str = "Asia/Kolkata"
    weekdays: set[Annotated[int, Field(ge=0, le=6)]] = Field(min_length=1)
    opens: time
    closes: time
    holidays: set[date] = Field(default_factory=set, max_length=366)
    minutes: int = Field(ge=5, le=240)
    capacity: int = Field(ge=1, le=1000)
    cutoff_minutes: int = Field(ge=0, le=10080)
    closed: bool = False
    service_pins: set[Pin] = Field(default_factory=set, max_length=200)
    collection_fee: Money = Decimal("0")

    @model_validator(mode="after")
    def valid_window(self):
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Unknown laboratory timezone") from None
        if self.opens >= self.closes or any(
            t.tzinfo or t.second or t.microsecond for t in (self.opens, self.closes)
        ):
            raise ValueError(
                "Use a same-day opening interval with local hour and minute"
            )
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both coordinates are required")
        return self


class Offer(Input):
    code: Code
    effective: date
    price: Money
    active: bool = True
    home: bool = False
    per_slot: int | None = Field(default=None, ge=1, le=1000)
    turnaround_hours: int | None = Field(default=None, ge=1, le=8760)


class Selection(Input):
    codes: list[Code] = Field(min_length=1, max_length=50)
    method: Method = "BRANCH"
    pin: Pin | None = None

    @field_validator("codes")
    @classmethod
    def distinct_codes(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Duplicate selection")
        return sorted(value)

    @model_validator(mode="after")
    def service_area(self):
        if (self.method == "HOME") != bool(self.pin):
            raise ValueError("Supply a service PIN for home collection only")
        return self


class Availability(Selection):
    day: date


class Reserve(Selection):
    request_id: UUID
    starts: AwareDatetime
    expected_total: Money
    address: str | None = Field(default=None, min_length=5, max_length=240)

    @model_validator(mode="after")
    def address_for_home_only(self):
        if (self.method == "HOME") != bool(self.address):
            raise ValueError(
                "A collection address is required for home collection only"
            )
        return self


class Reason(Input):
    reason: str = Field(min_length=3, max_length=180)


class Move(Reason):
    starts: AwareDatetime


class CheckIn(Input):
    health_id: str = Field(min_length=14, max_length=50)


class TimeSlot(BaseModel):
    starts: datetime
    ends: datetime


class Quote(BaseModel):
    timezone: str
    items: list[dict]
    fee: Decimal
    total: Decimal
    slots: list[TimeSlot]
