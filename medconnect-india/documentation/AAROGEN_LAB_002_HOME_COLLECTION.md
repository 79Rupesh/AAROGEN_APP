# LAB-002 · home collection

Home collection requires an explicitly supported test and branch service PIN. Package components must also support home collection. The quote includes the configured branch fee. A booking stores a booking-bound encrypted address. An assigned receptionist can nominate a collector. The server verifies live phlebotomist membership, branch assignment and independent unexpired HOME_COLLECTION evidence. The address endpoint checks the named collector again. Moving or cancelling the visit clears the assignment.

The phlebotomist's assigned visit screen supports authorized address access, patient Health ID verification, sample collection, failed visit recording and custody handoff. Collection requires the appointment window and creates the order and samples in one transaction. The technician can receive specimens after handoff. Cancellation, no-show and rescheduling clear the collector's address access.

The disposable PostgreSQL acceptance suite checks failed visits, retries, assignment, rescheduling, cancellation, duplicate collection prevention and bench receipt. Field events and addresses are synthetic. External dispatch-provider delivery and validation with actual field operations remain outside this sandbox.
