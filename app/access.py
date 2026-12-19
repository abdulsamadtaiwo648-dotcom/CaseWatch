"""Who may open a case. Nothing here is sent to the AI.

- Each browser makes a random device key the first time it opens the app. The server keeps only a
  SHA-256 hash of it, and a case records the hash of the device that created it.
- A case has a PIN (4 to 6 digits). The server keeps only a salted PBKDF2 hash of it.
- Another device opens a case by its code and PIN. That device is then added to the case.
- Sample cases (is_sample, no owner) are shared demo data and can be opened by any device.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

DEVICE_HEADER = "X-Device-Key"
PIN_PATTERN = r"^\d{4,6}$"
# A case refuses every PIN for this long after this many wrong tries in a row.
PIN_MAX_FAILURES = 5
PIN_LOCK_MINUTES = 15
_PIN_RE = re.compile(PIN_PATTERN)
_PBKDF2_ITERATIONS = 200_000


def device_hash(device_key: str) -> str:
    return hashlib.sha256(device_key.encode("utf-8")).hexdigest()


def hash_pin(pin: str) -> str:
    if not _PIN_RE.match(pin):
        raise ValueError("the PIN must be 4 to 6 digits")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def check_pin(pin: str, stored: str | None) -> bool:
    if not stored or not _PIN_RE.match(pin or ""):
        return False
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS).hex()
    return hmac.compare_digest(candidate, digest)
