# Doctor ordering and report sharing

The Doctor Portal submits patient-authorized orders against the selected eligible branch and available tests. The browser acceptance checks a separate clinical order and its pending status through real endpoints.

For report sharing, the doctor enrolls a key using the existing proof-of-possession challenge. The patient rewraps the report DEK in the browser with consent-, patient-, doctor-, report- and key-version-specific AAD. The doctor must present a current report consent and matching capsule. Revocation prevents new retrieval through the server.
