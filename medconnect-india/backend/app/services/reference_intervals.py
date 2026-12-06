from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Interval(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    low: float | None = None
    high: float | None = None
    panic_low: float | None = None
    panic_high: float | None = None
    min_age: int | None = Field(None, ge=0)
    max_age: int | None = Field(None, ge=0)
    gender: Literal["MALE", "FEMALE", "OTHER"] | None = None
    unit: str | None = Field(None, max_length=32)

    @model_validator(mode="after")
    def ordered(self):
        for low, high in [
            (self.low, self.high),
            (self.min_age, self.max_age),
            (self.panic_low, self.low),
            (self.high, self.panic_high),
            (self.panic_low, self.panic_high),
        ]:
            if low is not None and high is not None and low > high:
                raise ValueError("Lower limits must be at or below upper limits.")
        return self


def match_interval(config, demographics, on_date):
    if not config.get("strata"):
        return {
            key: config[key]
            for key in ("unit", "low", "high", "panic_low", "panic_high")
            if config.get(key) is not None
        }
    dob = demographics.get("dob")
    age = None
    if dob:
        born = date.fromisoformat(dob)
        age = (
            on_date.year
            - born.year
            - ((on_date.month, on_date.day) < (born.month, born.day))
        )
    matches = []
    for interval in config["strata"]:
        if interval.get("gender") and interval["gender"] != demographics.get("gender"):
            continue
        if interval.get("min_age") is not None and (
            age is None or age < interval["min_age"]
        ):
            continue
        if interval.get("max_age") is not None and (
            age is None or age > interval["max_age"]
        ):
            continue
        matches.append(interval)
    if len(matches) != 1:
        return {}
    return {**({"unit": config["unit"]} if config.get("unit") else {}), **matches[0]}
