from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from bson.objectid import ObjectId
from passlib.context import CryptContext
from database import users_collection
from models import UserRegister, UserLogin, PasswordChange, UserUpdate

app = FastAPI(title="Auth Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def serialize_user(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "email": user["email"],
        "is_active": user.get("is_active", True),
    }


@app.get("/")
async def root():
    return {"message": "Auth Service is running", "service": "fastapi-auth-service"}


@app.post("/auth/register", status_code=201)
async def register(user: UserRegister):
    existing = await users_collection.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    new_user = {
        "username": user.username,
        "email": user.email,
        "password": hash_password(user.password),
        "is_active": True,
    }
    result = await users_collection.insert_one(new_user)
    new_user["_id"] = result.inserted_id
    return serialize_user(new_user)


@app.post("/auth/login")
async def login(credentials: UserLogin):
    user = await users_collection.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account is deactivated")
    return {"message": "Login successful", "user": serialize_user(user)}


@app.get("/auth/users")
async def get_all_users():
    users = await users_collection.find().to_list(length=100)
    return [serialize_user(u) for u in users]


@app.get("/auth/users/{user_id}")
async def get_user(user_id: str):
    try:
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return serialize_user(user)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")


@app.put("/auth/users/{user_id}")
async def update_user(user_id: str, data: UserUpdate):
    try:
        update_fields = {k: v for k, v in data.model_dump().items() if v is not None}
        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)}, {"$set": update_fields}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        return serialize_user(user)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")


@app.delete("/auth/users/{user_id}")
async def delete_user(user_id: str):
    try:
        result = await users_collection.delete_one({"_id": ObjectId(user_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        return {"message": "User deleted successfully"}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")


@app.post("/auth/change-password")
async def change_password(data: PasswordChange):
    user = await users_collection.find_one({"email": data.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not verify_password(data.old_password, user["password"]):
        raise HTTPException(status_code=401, detail="Old password is incorrect")
    await users_collection.update_one(
        {"email": data.email},
        {"$set": {"password": hash_password(data.new_password)}},
    )
    return {"message": "Password changed successfully"}


@app.patch("/auth/users/{user_id}/deactivate")
async def deactivate_user(user_id: str):
    try:
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)}, {"$set": {"is_active": False}}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        return {"message": "User deactivated successfully"}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
