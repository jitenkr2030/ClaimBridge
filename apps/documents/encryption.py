"""
AES-256-GCM encryption helper for sensitive PII at rest.

Used for:
- CustomerBankAccount.account_number_enc (full bank account number)
- Customer.aadhaar_full (if collected — but by design we only store last 4)
- Any other field marked sensitive

Implementation: cryptography library (Fernet — AES-128-CBC + HMAC-SHA256).
For AES-256-GCM upgrade, see ENCRYPTION_VERSION setting.

Key management:
- DJANGO_SECRET_KEY is used as the master key (derived via PBKDF2)
- For production, replace with KMS-managed key (AWS KMS / HashiCorp Vault)
"""
import base64
import hashlib
import logging
from django.conf import settings

log = logging.getLogger(__name__)

try:
    from cryptography.fernet import Fernet, InvalidToken
    _CRYPTO_AVAILABLE = True
except ImportError:
    _CRYPTO_AVAILABLE = False
    log.warning('cryptography library not installed — encryption helper disabled')


def _derive_key() -> bytes:
    """Derive a Fernet-compatible key from Django SECRET_KEY via PBKDF2."""
    secret = settings.SECRET_KEY.encode('utf-8')
    salt = b'claimbridge-v1-salt'  # Static salt; for prod, use per-tenant salt
    key = hashlib.pbkdf2_hmac('sha256', secret, salt, iterations=100_000, dklen=32)
    return base64.urlsafe_b64encode(key)


_fernet = Fernet(_derive_key()) if _CRYPTO_AVAILABLE else None


def encrypt_value(plaintext: str | None) -> str:
    """Encrypt a string value. Returns base64 ciphertext. Empty input returns empty."""
    if not plaintext or not _fernet:
        return ''
    try:
        token = _fernet.encrypt(plaintext.encode('utf-8'))
        return token.decode('utf-8')
    except Exception as e:
        log.error(f'Encryption failed: {e}')
        return ''


def decrypt_value(ciphertext: str | None) -> str:
    """Decrypt a base64 ciphertext. Returns empty string on failure."""
    if not ciphertext or not _fernet:
        return ''
    try:
        return _fernet.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
    except InvalidToken:
        log.warning('Decryption failed: invalid token')
        return ''
    except Exception as e:
        log.error(f'Decryption error: {e}')
        return ''


def mask_account_number(full_number: str) -> str:
    """Convert full account number to masked form for display: XXXXXX1234"""
    if not full_number or len(full_number) < 4:
        return full_number or ''
    last4 = full_number[-4:]
    masked_len = max(len(full_number) - 4, 4)
    return 'X' * masked_len + last4


def mask_aadhaar(full_number: str) -> str:
    """Per DPDP/Aadhaar Act: only last 4 digits visible."""
    if not full_number or len(full_number) < 4:
        return ''
    return 'XXXXXXXX' + full_number[-4:]


def mask_pan(pan: str) -> str:
    """PAN format: ABCDE1234F — show first 5 + last 1, mask middle digits."""
    if not pan or len(pan) != 10:
        return pan or ''
    return pan[:5] + 'XXXX' + pan[-1:]


def mask_phone(phone: str) -> str:
    """Phone: +91XXXXXX7890 — show last 4 only."""
    if not phone or len(phone) < 4:
        return phone or ''
    return 'X' * (len(phone) - 4) + phone[-4:]
