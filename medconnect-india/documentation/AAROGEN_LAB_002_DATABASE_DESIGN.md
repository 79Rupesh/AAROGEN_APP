# LAB-002 · database design

Revision 0021_lab_booking_sandbox follows the verified 0020_branch_sandbox_schema head. It creates verified_labs, sites, offers, slot_load, bookings, collections and events. The verification register is read-only to the application. The other six relations force RLS.

Composite foreign keys tie profiles to branch and laboratory, offerings to tenant catalog code and collection/history rows to their booking and branch. A trigger checks order attribution against the lab registration and central patient. Confirmed monetary and identity fields are immutable. Timestamps use timestamptz, prices use numeric, and the request key is unique per patient. A second reference is unique for reception searches.

The upgrade, empty-schema downgrade and second upgrade executed on PostgreSQL 18.4. Downgrade checks for appointments and refuses if any exist. Config-only rollback can remove sandbox settings. Back up the isolated settings before such a downgrade. No clinical table was rewritten by 0021.
