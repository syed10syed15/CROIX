from datetime import datetime, timedelta, timezone
import base64, hashlib, hmac, json, secrets
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User

bearer = HTTPBearer(auto_error=False)
PBKDF2_ITERATIONS = 600_000


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()

def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + '=' * (-len(value) % 4))

def hash_password(value: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', value.encode(), salt, PBKDF2_ITERATIONS)
    return f'pbkdf2_sha256${PBKDF2_ITERATIONS}${_b64(salt)}${_b64(digest)}'

def verify_password(value: str, hashed: str) -> bool:
    try:
        algorithm, rounds, salt, expected = hashed.split('$', 3)
        if algorithm != 'pbkdf2_sha256': return False
        actual = hashlib.pbkdf2_hmac('sha256', value.encode(), _unb64(salt), int(rounds))
        return hmac.compare_digest(_b64(actual), expected)
    except Exception:
        return False

def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    header = {'alg':'HS256','typ':'JWT'}
    payload = {'sub':str(user_id),'iat':int(now.timestamp()),'exp':int((now+timedelta(minutes=settings.access_token_minutes)).timestamp())}
    signing = f"{_b64(json.dumps(header,separators=(',',':')).encode())}.{_b64(json.dumps(payload,separators=(',',':')).encode())}"
    sig = hmac.new(settings.jwt_secret.encode(), signing.encode(), hashlib.sha256).digest()
    return f'{signing}.{_b64(sig)}'

def new_opaque_token() -> str: return secrets.token_urlsafe(48)
def token_hash(token: str) -> str: return hashlib.sha256(token.encode()).hexdigest()

def decode_user_id(token: str) -> int:
    try:
        if len(token) > 4096: raise ValueError('size')
        head, body, signature = token.split('.')
        header = json.loads(_unb64(head))
        if header != {'alg': 'HS256', 'typ': 'JWT'}: raise ValueError('header')
        expected = hmac.new(settings.jwt_secret.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64(expected), signature): raise ValueError('signature')
        payload = json.loads(_unb64(body))
        if int(payload['exp']) <= int(datetime.now(timezone.utc).timestamp()): raise ValueError('expired')
        uid = int(payload['sub'])
        if uid <= 0: raise ValueError('subject')
        return uid
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or expired access token') from exc

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not credentials: raise HTTPException(status_code=401, detail='Authentication required')
    user = db.get(User, decode_user_id(credentials.credentials))
    if not user: raise HTTPException(status_code=401, detail='User not found')
    return user

def get_or_create_demo_user(db: Session) -> User:
    """Return the local presentation account without creating a reusable password.

    This helper is intentionally limited to non-production demo mode. The demo
    login endpoint can issue a normal refresh/access-token pair for judges while
    production deployments continue to require real accounts.
    """
    if not settings.allow_demo_user or settings.app_env == 'production':
        raise HTTPException(status_code=404, detail='Demo access is unavailable')
    user = db.query(User).filter(User.email == 'demo@xeno.local').first()
    if not user:
        user = User(
            email='demo@xeno.local',
            password_hash=hash_password(secrets.token_urlsafe(32)),
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    elif not user.is_verified:
        user.is_verified = True
        db.commit()
        db.refresh(user)
    return user


def current_user_or_demo(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials:
        user=db.get(User, decode_user_id(credentials.credentials))
        if user:
            if settings.app_env == 'production' and not user.is_verified:
                raise HTTPException(status_code=403, detail='Verify your email before using learning services')
            return user
        raise HTTPException(status_code=401, detail='User not found')
    if settings.allow_demo_user and settings.app_env != 'production':
        user = db.query(User).filter_by(email="demo@xeno.local").first()
        if user: return user
        raise HTTPException(status_code=503, detail="Demo account has not been initialized. Restart the API.")
    raise HTTPException(status_code=401,detail='Authentication required')
