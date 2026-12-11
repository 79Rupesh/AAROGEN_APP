# Booking publication privacy

The sandbox computes one immutable publication per laboratory with branch rows. It groups the underlying bookings by status, method, completion and rescheduling, then counts distinct patients in each disjoint group. If any nonempty group has fewer than five distinct patients, every positive count for that branch is suppressed. Zero remains numeric. The API exposes no dynamic filters, totals across branches, historical comparisons or refresh operation.

The dedicated publisher in the disposable runner has no superuser or BYPASSRLS attribute. It invokes the procedure with a matching transaction-scoped tenant. The application role and PUBLIC lack execution privileges. Publication uses SECURITY INVOKER with an explicit search path. The publisher has SELECT and INSERT on the snapshot table and lacks UPDATE and DELETE.

Historical snapshots created before 0024 retain their original fields. New snapshots include no-shows. Slot utilization remains disabled because prior capacity and schedule edits are not preserved as reliable historical denominators.
