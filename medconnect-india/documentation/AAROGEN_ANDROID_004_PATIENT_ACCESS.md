# Patient access and medical timeline

The doctor can filter the active grant list from GET /api/v1/doctors/patients locally. A 14-digit Health ID is used to request consent at a specific laboratory. No directory or unrestricted Health ID lookup has been added. The existing MEDCONNECT_PATIENT_CARD resolver requires staff authorization. Doctor scanning and camera requests remain unavailable until a doctor-specific server permission and resolution contract are reviewed.

The summary displays the permitted identity, laboratory, scope and expiry. DoctorRepository.confirm checks the patient, consent, laboratory, clinical flag and scope again. The screen periodically rechecks the session, key and consent. On denial or a failed check the active view closes. Access already observed cannot be remotely erased.

The timeline merges distinct signed report IDs and clinical entry IDs, orders by date and supports type and date filters. Clinical pages request 20 entries at a time. The current laboratory metadata API returns a list, which the UI displays incrementally. Source, dates and unsigned status remain visible. Clinical history only includes records returned under that grant. Separate PHR authorizations, unverified uploads and extra demographic fields are not inferred from laboratory consent.
