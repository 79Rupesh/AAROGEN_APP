# ANDROID-005 | Technician

A named, accepted PROCESS task determines the worklist. The screen cross-checks a scanned sample against that list. It supports laboratory receipt, reasoned rejection and backend-authorized result entry using the assigned parameter code, name, unit, barcode and result ID. Manual or analyzer-associated observations use the existing endpoint. No ranges or interpretations are generated. A saved observation must exist before technical review can be submitted. Staff cannot sign or release from this workspace.

Quality policy and lot information is retrieved from the selected lab and site. A QC observation is posted only for a returned lot. The server returns the disposition. Technical review does not establish final clinical authorization. See [QC](AAROGEN_ANDROID_005_QC_INTEGRATION.md).

Test roots are test_named_bench_processing, test_qc_policy_levels_warnings_intervals_and_supersession, lab005_test.dart and lab005_live.dart. No analyzer hardware, automatic import, printer or offline workflow was accepted.
