"""Offline review of AAROGEN APK packaging. Outputs counts and sizes only."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]/"apps/android"
BT = Path(os.environ["LOCALAPPDATA"])/"Android/Sdk/build-tools/36.0.0"


def measure(path):
    def aapt(*args):
        return subprocess.check_output([BT/"aapt.exe","dump",args[0],path,*args[1:]],encoding="utf8",errors="replace")

    package = aapt("badging")
    manifest = aapt("xmltree","AndroidManifest.xml")
    perms = set(re.findall("uses-permission: name='([^']+)'",aapt("permissions")))
    if not package.startswith("package: name='com.aarogen.health'"):
        raise ValueError("Wrong application")
    debuggable = "application-debuggable" in package
    # Profile has debugger support, but must inherit the strict main network policy.
    profile = path.name.endswith("app-profile.apk")
    if path.name.endswith("app-release.apk"):
        assert not debuggable
    release = not debuggable
    assert not any(p.endswith(("ACCESS_FINE_LOCATION","ACCESS_COARSE_LOCATION","MANAGE_EXTERNAL_STORAGE")) for p in perms)
    assert re.search(r'android:allowBackup.*0x0\s',manifest)
    assert re.search(r'InboxEntryActivity[^\n]*\n\s*A: android:exported.*0x0\s',manifest)
    # The resource shrinker may shorten res/xml/... paths. Follow the compiled
    # manifest's resource id rather than trusting a source file name.
    binding = re.search(r"android:networkSecurityConfig\([^)]*\)=@(0x[0-9a-f]+)", manifest)
    assert binding
    resources = subprocess.check_output([BT/"aapt2.exe","dump","resources",path],
                                        encoding="utf8", errors="replace")
    compiled = re.search(r"resource "+binding[1]+r" xml/network_security_config\s+"
                         r"\(\) \(file\) (res/\S+\.xml) type=XML", resources)
    assert compiled
    network = aapt("xmltree", compiled[1])
    assert re.search(r"base-config [^\n]*\s+A: cleartextTrafficPermitted=\(type 0x12\)0x0\b", network)
    if release or profile:
        assert "0xffffffff" not in network and "domain-config" not in network
        if release:
            assert not re.search(r"android:debuggable.*0xffffffff", manifest)
    else:
        assert set(re.findall(r'C: "([^"]+)"', network)) == {"10.0.2.2", "127.0.0.1", "localhost"}
        assert network.count("0xffffffff") == 1
    sizes = Counter()
    forbidden = 0
    duplicates = 0
    seen = set()
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        for entry in archive.infolist():
            name = entry.filename
            content = archive.read(entry)
            # Do not print matching bytes, variable names or paths.
            if (re.search(r"(?i)(google-services\.json|\.jks|\.keystore|\.env|\.p12|\.key|\.symbols)$",name)
                    or re.search(rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|"type"\s*:\s*"service_account"',content)):
                forbidden += 1
            digest = sha256(content).digest()
            if entry.file_size>1024 and digest in seen:
                duplicates += entry.compress_size
            seen.add(digest)
            if name.startswith('lib/'):
                key = '/'.join(name.split('/')[:2])
            elif 'branding/' in name:
                key = "branding"
            elif '/fonts/' in name:
                key = 'fonts'
            elif name.endswith('.dex'):
                key = 'dex'
            else:
                key = name.split('/')[0] if '/' in name else 'misc'
            sizes[key]+=entry.compress_size
            if name.startswith('lib/'):
                sizes[name.split('/')[-1]]+=entry.compress_size
            if 'kernel_blob.bin' in name:
                sizes['debugKernel']+=entry.compress_size
    print(path.name,package.splitlines()[0][:72],"profile" if profile else "release" if release else "debug",
          'min',re.search("sdkVersion:'([0-9]+)'",package)[1],
          path.stat().st_size, "private signatures",forbidden, "duplicates", duplicates)
    print("APK buckets and native subtotals",json.dumps(sizes,sort_keys=True))
    print("Permissions", sorted(perms))
    if forbidden:
        raise ValueError("Review blocked material offline")


def inventory():
    # Inventory the resolved Dart packages without reading registry credentials.
    data = (ROOT/"pubspec.lock").read_text(encoding="utf8")
    components = []
    for name,block in re.findall(r'^  ([\w-]+):\n((?:    .*\n)+)',data,re.M):
        version = re.search(r'^    version: "?([^"\n]+)',block,re.M)
        if not version:
            continue
        c = {"type":"library","name":name,"version":version[1]}
        if "source: hosted" in block:
            c["purl"]="pkg:pub/"+name+"@"+version[1]
        digest = re.search(r'sha256: "?([\da-f]{64})',block)
        if digest:
            c["hashes"]=[{"alg":"SHA-256","content":digest[1]}]
        components.append(c)
    assert len(components)>20
    output=ROOT/"build/verified/AAROGEN-ANDROID-007-dart.cdx.json"
    payload={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":components}
    output.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf8")
    print("Dart lockfile components",len(components))


if __name__=="__main__":
    for value in sys.argv[1:]:
        measure(Path(value))
    inventory()
