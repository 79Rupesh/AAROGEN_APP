"""TEST ONLY. Summarize Android's retained synthetic ANR traces without saving raw logs."""
import json
import re

from android007_measure import adb, shell, PACKAGE


def summarize(raw):
    for item in re.split(r'(?=\d{4}-\d{2}-\d{2} [0-9:]+ data_app_anr)', raw):
        if not re.search(r'^Process: '+re.escape(PACKAGE)+r'\s*$', item, re.M):
            continue
        main = re.search(r'^"main"[^\n]*\n(?: [^\n]*\n)+', item, re.M)
        header = re.match(r'[0-9: -]{19}', item)
        frames = main[0] if main else ''
        def number(pattern):
            m = re.search(pattern, item)
            return int(m[1]) if m else None
        yield {
            "time": header[0] if header else None,
            "focus_ms": number(r'Subject: .*?(\d+)ms for FocusEvent'),
            "focus": bool(re.search("Subject: .*FocusEvent", item)),
            "total_cpu": number(r'(\d+)% TOTAL:'),
            "engine": "libflutter.so" in frames, "dart": "[anon:dart-code]" in frames,
            "malloc": "malloc" in frames, "jni_wait": "WaitHoldingLocks" in frames,
            "main": bool(main), "raster_threads": len(re.findall(r'^"\d+\.raster"',item,re.M)),
        }


if __name__ == "__main__":
    if "AAROGEN_TEST_ONLY_API30" not in adb("emu", "avd", "name"):
        raise RuntimeError("Synthetic test emulator required")
    for result in summarize(shell("dumpsys","dropbox","--print","data_app_anr")):
        print(json.dumps(result))
