from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import text

from .contracts import Schedule, TimeSlot


async def rows(db, query, **params):
    return (await db.execute(text(query), params)).mappings().all()


async def one(db, query, **params):
    return (await db.execute(text(query), params)).mappings().one_or_none()


async def execute(db, query, **params):
    return await db.execute(text(query), params)


async def public_schedule(db, lab, site):
    row = await one(
        db,
        """SELECT profile FROM booking_sandbox.sites WHERE lab=:lab AND site=:site
        AND booking_sandbox.eligible(lab,site)""",
        lab=lab,
        site=site,
    )
    if not row:
        raise HTTPException(404, "Branch unavailable")
    return Schedule.model_validate(row["profile"])


async def catalog(db, lab, site, day):
    offers = await rows(
        db,
        """WITH dated AS (
        SELECT DISTINCT ON (o.code) o.*, c.name,c.component_codes,c.is_active
        FROM booking_sandbox.offers o JOIN public.test_catalog c ON (c.tenant_id,c.code)=(o.lab,o.code)
        WHERE o.lab=:lab AND o.site=:site AND o.effective<=:day ORDER BY o.code,o.effective DESC)
        SELECT code,name,price,home,per_slot,turnaround_hours,component_codes FROM dated
        WHERE active AND is_active ORDER BY name,code""",
        lab=lab,
        site=site,
        day=day,
    )
    by_code = {o["code"]: dict(o) for o in offers}
    for code, offer in list(by_code.items()):
        parts = offer["component_codes"] or []
        if any(
            part not in by_code or by_code[part]["component_codes"] for part in parts
        ):
            del by_code[code]
        elif parts:
            offer["home"] = offer["home"] and all(by_code[p]["home"] for p in parts)
    return by_code


def selection(catalog_items, codes, method, pin, schedule):
    if method == "HOME" and pin not in schedule.service_pins:
        raise HTTPException(409, "Home collection unavailable for this PIN")
    items, resources, leaves = [], {}, set()
    for code in codes:
        item = catalog_items.get(code)
        if not item or (method == "HOME" and not item["home"]):
            raise HTTPException(409, "Selected test or collection method unavailable")
        components = item["component_codes"] or [code]
        if leaves.intersection(components):
            raise HTTPException(422, "Selected tests and packages overlap")
        leaves.update(components)
        for resource in {code, *components}:
            resources[resource] = catalog_items[resource]["per_slot"]
        items.append(
            {
                "code": code,
                "name": item["name"],
                "price": str(item["price"]),
                "components": components,
            }
        )
    fee = schedule.collection_fee if method == "HOME" else Decimal("0")
    total = sum((Decimal(i["price"]) for i in items), fee)
    return items, resources, fee, total


def day_slots(schedule: Schedule, day: date, now: datetime):
    zone = ZoneInfo(schedule.timezone)
    if (
        schedule.closed
        or day in schedule.holidays
        or day.weekday() not in schedule.weekdays
    ):
        return []
    if not (
        now.astimezone(zone).date()
        <= day
        <= now.astimezone(zone).date() + timedelta(days=180)
    ):
        return []
    # Iterate real instants. Skip intervals crossing a clock change, retain both real repeated times.
    start = datetime.combine(day, schedule.opens, zone).astimezone(timezone.utc)
    end = datetime.combine(day, schedule.closes, zone).astimezone(timezone.utc)
    delta = timedelta(minutes=schedule.minutes)
    earliest = now + timedelta(minutes=schedule.cutoff_minutes)
    result = []
    while start + delta <= end:
        local = start.astimezone(zone)
        finish = (start + delta).astimezone(zone)
        if (
            start > earliest
            and local.time() >= schedule.opens
            and finish.time() <= schedule.closes
            and local.utcoffset() == finish.utcoffset()
        ):
            result.append(TimeSlot(starts=start, ends=start + delta))
        start += delta
    return result


async def available(db, lab, site, schedule, day, resources):
    times = day_slots(schedule, day, datetime.now(timezone.utc))
    if not times:
        return []
    occupancy = await rows(
        db,
        """SELECT starts,resource,used FROM booking_sandbox.slot_load
        WHERE lab=:lab AND site=:site AND starts BETWEEN :first AND :last""",
        lab=lab,
        site=site,
        first=times[0].starts,
        last=times[-1].starts,
    )
    used = {(r["starts"], r["resource"]): r["used"] for r in occupancy}
    limits = {"@": schedule.capacity, **resources}
    return [
        slot
        for slot in times
        if all(
            limit is None or used.get((slot.starts, code), 0) < limit
            for code, limit in limits.items()
        )
    ]


async def change_load(db, lab, site, starts, resources, delta):
    # Caller holds the same transaction-level lab lock as branch revocation and configuration.
    for resource in sorted({"@", *resources}):
        params = dict(lab=lab, site=site, starts=starts, resource=resource)
        if delta > 0:
            await execute(
                db,
                """INSERT INTO booking_sandbox.slot_load AS s(lab,site,starts,resource,used)
                VALUES (:lab,:site,:starts,:resource,1) ON CONFLICT(lab,site,starts,resource)
                DO UPDATE SET used=s.used+1""",
                **params,
            )
        else:
            result = await execute(
                db,
                """UPDATE booking_sandbox.slot_load SET used=used-1
                WHERE lab=:lab AND site=:site AND starts=:starts AND resource=:resource AND used>0""",
                **params,
            )
            if result.rowcount != 1:
                raise RuntimeError("Reservation capacity ledger mismatch")
