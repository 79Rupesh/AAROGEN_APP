# LAB-002 · appointment slots

The branch profile stores working weekdays, a local opening interval, IANA timezone, holidays, slot length, capacity, cutoff and temporary closure. The booking horizon is 180 days. Occupancy tracks the branch slot, selected tests and package components. The API regenerates eligibility, prices and capacity inside the mutation transaction. The branch governance lab lock serializes booking, movement, cancellation and operational changes. Unrelated labs can progress independently. Active future reservations prevent time-grid changes that could overlap previously confirmed slots.

The concurrent acceptance test uses two patients requesting the last slot. It requires one success and one conflict. Home rescheduling moves occupancy atomically and clears the old staff assignment. An operational closure prevents new bookings. Existing reservations require reconciliation when the lab closes.
