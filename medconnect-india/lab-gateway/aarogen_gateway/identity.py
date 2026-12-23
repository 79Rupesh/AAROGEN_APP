"""Current-user Windows DPAPI envelope for isolated gateway machine and queue keys."""
import ctypes
from ctypes import wintypes as win
from dataclasses import dataclass
import os
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .delivery import Scope


@dataclass(repr=False,frozen=True)
class Identity:
    key: Ed25519PrivateKey
    queue_key: bytes

    @classmethod
    def generate(cls):
        return cls(Ed25519PrivateKey.generate(),os.urandom(32))


class _Blob(ctypes.Structure):
    _fields_=[("size",win.DWORD),("data",ctypes.POINTER(ctypes.c_ubyte))]

    @classmethod
    def make(cls,source):
        return cls(len(source),(ctypes.c_ubyte*len(source)).from_buffer_copy(source))


def _crypt(raw,route,protect):
    if os.name!="nt":
        raise OSError("Current-user Windows DPAPI required")
    crypt=ctypes.WinDLL("crypt32",use_last_error=True)
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    fn=crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    pointer=ctypes.POINTER(_Blob)
    fn.argtypes=[pointer,ctypes.c_void_p,pointer,ctypes.c_void_p,ctypes.c_void_p,win.DWORD,pointer]
    fn.restype=win.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p]
    kernel.LocalFree.restype=ctypes.c_void_p
    source,entropy,output=_Blob.make(raw),_Blob.make(route.encode()),_Blob()
    try:
        if not fn(ctypes.byref(source),None,ctypes.byref(entropy),None,None,1,ctypes.byref(output)):
            raise OSError("Gateway key unavailable")
        return ctypes.string_at(output.data,output.size)
    finally:
        ctypes.memset(source.data,0,source.size)
        if output.data:
            ctypes.memset(output.data,0,output.size)
            kernel.LocalFree(output.data)


def _path(folder:Path, scope:Scope):
    if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
        raise ValueError("Unsafe key directory")
    target=folder/(str(scope.credential)+".dpapi")
    if target.is_symlink() or (target.exists() and (not target.is_file() or target.stat().st_nlink!=1)):
        raise ValueError("Unsafe key file")
    return target


def save(folder:Path,scope:Scope,identity:Identity):
    """Create once per credential generation. Never overwrite a prior key."""
    blob=_crypt(identity.key.private_bytes_raw()+identity.queue_key,scope.route+str(scope.credential),True)
    folder.mkdir(mode=0o700,exist_ok=True)
    with _path(folder,scope).open("xb") as stream:
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())


def load(folder:Path,scope:Scope):
    with _path(folder,scope).open("rb") as stream:
        blob=stream.read(4097)
    if not 0<len(blob)<=4096:
        raise ValueError("Invalid identity envelope")
    raw=_crypt(blob,scope.route+str(scope.credential),False)
    if len(raw)!=64:
        raise ValueError("Invalid identity")
    return Identity(Ed25519PrivateKey.from_private_bytes(raw[:32]),raw[32:])


def rotate(folder:Path, previous:Scope, current:Scope, new_key:Ed25519PrivateKey):
    """Preserve unacknowledged ciphertext across a server-approved key change."""
    if previous.route != current.route or previous.credential == current.credential:
        raise ValueError("Same registered device and new credential required")
    old=load(folder,previous)
    if old.key.public_key().public_bytes_raw()==new_key.public_key().public_bytes_raw():
        raise ValueError("New verification key required")
    save(folder,current,Identity(new_key,old.queue_key))
    return load(folder,current)
