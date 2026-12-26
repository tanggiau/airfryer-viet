from typing import Optional
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, rate_limiter
from app.models.entities import User


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"


def enforce_rate_limit(request: Request, bucket: str, max_requests: int = 30, window_seconds: int = 60) -> None:
    ip = get_client_ip(request)
    if not rate_limiter.allow(f"{bucket}:{ip}", max_requests=max_requests, window_seconds=window_seconds):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=" Quá nhiều yêu cầu trong thời gian ngắn. Vui lòng thử lại sau ít phút.",
        )


def get_current_user(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(default=None),
    afv_admin_token: Optional[str] = Cookie(default=None),
) -> User:
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif afv_admin_token:
        token = afv_admin_token.strip()

    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Vui lòng đăng nhập tài khoản quản trị.")

    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Phiên đăng nhập hết hạn hoặc không hợp lệ.")

    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tài khoản không tồn tại hoặc đã bị khóa.")
    return user


def require_editor_or_admin(current_user: User = Depends(get_current_user)) -> User:
    role_name = current_user.role.name if current_user.role else ""
    if role_name not in ("admin", "editor"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bạn không có quyền thực hiện thao tác này.")
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    role_name = current_user.role.name if current_user.role else ""
    if role_name != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Chỉ Quản trị viên (Admin) mới có quyền thực hiện thao tác này.")
    return current_user
