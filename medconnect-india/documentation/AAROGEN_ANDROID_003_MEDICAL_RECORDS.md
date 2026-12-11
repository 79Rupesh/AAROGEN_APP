# AAROGEN ANDROID-003 medical records

`medical_records.dart` combines released reports and doctor-authored clinical entries by stable IDs. It supports client-side date, category and search filters and pages the result in memory. Clinician entries show original consultation, note, diagnosis and prescription details including recorded dosage and instructions. Reports show the server status and available branch, pathologist and version metadata.

The Historical documents screen is reachable with the separate PHR origin. It uses a patient-scoped paginated metadata list, Android scoped selection and explicit upload. Download requires a current bearer token, fresh one-use grant and a clean scan. Patient uploads use the service's UNVERIFIED status until separately verified. PHR documents remain in their dedicated list. Unified cross-service filtering and native full-stack upload and download evidence are still pending.

