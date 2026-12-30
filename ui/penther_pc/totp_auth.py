"""
PENTHER PC — Google Authenticator (RFC 6238 TOTP) & QR Code Generator
Used by both mobile/server.py and PENTHER_PC Desktop Remote UI.
Secret is generated randomly on first use and stored locally in ~/.penther_pc/totp_secret.key.
"""

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time

DATA_DIR = os.path.join(os.path.expanduser("~"), ".penther_pc")
TOTP_SECRET_FILE = os.path.join(DATA_DIR, "totp_secret.key")
TOTP_QR_FILE = os.path.join(DATA_DIR, "penther_authenticator_qr.png")


def get_or_create_totp_secret() -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(TOTP_SECRET_FILE):
        try:
            with open(TOTP_SECRET_FILE, "r", encoding="utf-8") as f:
                s = f.read().strip()
            if len(s) >= 16:
                return s
        except Exception:
            pass
    return reset_totp_secret()


def reset_totp_secret() -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    raw = secrets.token_bytes(20)
    secret = base64.b32encode(raw).decode("ascii").rstrip("=")
    with open(TOTP_SECRET_FILE, "w", encoding="utf-8") as f:
        f.write(secret)
    return secret


def get_otpauth_uri(secret: str | None = None) -> str:
    sec = secret or get_or_create_totp_secret()
    return f"otpauth://totp/PENTHER_PC:Parth?secret={sec}&issuer=PENTHER_PC&digits=6&period=30"


def _totp_at(secret: str, counter: int) -> str:
    padded = secret + "=" * ((8 - len(secret) % 8) % 8)
    key = base64.b32decode(padded.upper(), casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code_int:06d}"


def verify_totp_code(code: str, secret: str | None = None) -> bool:
    clean = (code or "").strip().replace(" ", "")
    if len(clean) != 6 or not clean.isdigit():
        return False
    sec = secret or get_or_create_totp_secret()
    now_step = int(time.time() // 30)
    for delta in range(-3, 4):
        if hmac.compare_digest(_totp_at(sec, now_step + delta), clean):
            return True
    return False


def generate_qr_png(out_path: str = TOTP_QR_FILE) -> str:
    import qrcode
    uri = get_otpauth_uri()
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#05070A", back_color="#EAF6FF")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return out_path
