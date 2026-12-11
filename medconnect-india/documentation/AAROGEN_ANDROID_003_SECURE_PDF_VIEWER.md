# AAROGEN ANDROID-003 secure PDF viewer

`private_pdf.dart` renders one page at a time using the platform `PdfRenderer` through `MainActivity.kt`. For reports the viewer receives verified bytes only after the owner-scoped report request and signature, recipient, version, AES-GCM and SHA-256 checks. PHR uses the existing one-use download authorization and only previews allowed content types after the server has authenticated storage and scan state.

Android opens the required seekable descriptors in private cache and unlinks the empty file before plaintext is written. Descriptors close on return, and the Dart widget releases its page cache and clears byte buffers on exit. Window `FLAG_SECURE` protects standard Android screenshots and task previews. Android and managed-runtime copies limit guaranteed erasure. The app exposes no PDF export. Past copies made elsewhere are outside its control. See [Android PdfRenderer](https://developer.android.com/reference/android/graphics/pdf/PdfRenderer).

