from bson import ObjectId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.errors import EmailAlreadyExistsError, NotFoundError
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


class SignupRequest(BaseModel):
    username: str = Field(min_length=1)
    emailId: str = Field(min_length=3)
    password: str = Field(min_length=1)


class LoginRequest(BaseModel):
    emailId: str
    password: str


class UserResponse(BaseModel):
    userId: str
    username: str
    emailId: str


def _response(u) -> UserResponse:
    return UserResponse(userId=str(u.id), username=u.username, emailId=u.emailId)


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(body: SignupRequest):
    try:
        u = user_service.create_user(body.username, body.emailId, body.password)
    except EmailAlreadyExistsError:
        raise HTTPException(409, "Email already registered")
    return _response(u)


@router.post("/login", response_model=UserResponse)
def login(body: LoginRequest):
    try:
        u = user_service.get_user_by_email(body.emailId)
    except NotFoundError:
        raise HTTPException(401, "Invalid email or password")
    if not user_service.verify_password(u, body.password):
        raise HTTPException(401, "Invalid email or password")
    return _response(u)
