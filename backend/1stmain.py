# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from sqlmodel import SQLModel, Field, Session, create_engine, select
from fastapi.middleware.cors import CORSMiddleware
from passlib.context import CryptContext
from datetime import datetime

# ====================
# Database Models
# ====================

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str


class Chat(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int
    title: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    chat_id: int
    sender: str   # "user" or "bot"
    text: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ====================
# Request Models
# ====================

class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    id: int
    email: EmailStr
    message: str


class CreateChatRequest(BaseModel):
    user_id: int
    title: str


class SendMessageRequest(BaseModel):
    chat_id: int
    sender: str
    text: str


# ====================
# App Initialization
# ====================

app = FastAPI(title="ChatGPT Clone API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================
# MySQL Setup
# ====================

MYSQL_USER = "root"
MYSQL_PASSWORD = "root"
MYSQL_HOST = "localhost"
MYSQL_PORT = "3306"
MYSQL_DB = "auth_db"

DATABASE_URL = (
    f"mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
)

engine = create_engine(DATABASE_URL, echo=True)

def create_tables():
    SQLModel.metadata.create_all(engine)

create_tables()

# ====================
# Password Hashing
# ====================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(pwd):
    return pwd_context.hash(pwd)


def verify_password(pwd, hashed):
    return pwd_context.verify(pwd, hashed)


# ====================
# Auth Routes
# ====================

@app.post("/signup")
def signup(payload: SignupRequest):
    with Session(engine) as session:
        existing = session.exec(select(User).where(User.email == payload.email)).first()
        if existing:
            raise HTTPException(400, "Email already registered")

        user = User(email=payload.email, hashed_password=hash_password(payload.password))
        session.add(user)
        session.commit()
        session.refresh(user)

        return {"id": user.id, "email": user.email, "message": "User created"}


@app.post("/login")
def login(payload: LoginRequest):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == payload.email)).first()
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(401, "Invalid email or password")

        return LoginResponse(id=user.id, email=user.email, message="Login successful")


# ====================
# Chat APIs
# ====================

# Create New Chat
@app.post("/chat/new")
def create_chat(payload: CreateChatRequest):
    with Session(engine) as session:
        chat = Chat(user_id=payload.user_id, title=payload.title)
        session.add(chat)
        session.commit()
        session.refresh(chat)
        return {"chat_id": chat.id, "title": chat.title}


# Get All Chats For Sidebar
@app.get("/chat/list/{user_id}")
def list_chats(user_id: int):
    with Session(engine) as session:
        chats = session.exec(select(Chat).where(Chat.user_id == user_id)).all()
        return chats


# Delete Chat
@app.delete("/chat/{chat_id}")
def delete_chat(chat_id: int):
    with Session(engine) as session:
        chat = session.get(Chat, chat_id)
        if not chat:
            raise HTTPException(404, "Chat not found")

        session.delete(chat)
        session.commit()
        return {"message": "Chat deleted"}


# ====================
# Message APIs
# ====================

@app.post("/chat/send")
def send_message(payload: SendMessageRequest):
    with Session(engine) as session:
        # Save user message
        user_msg = Message(chat_id=payload.chat_id, sender="user", text=payload.text)
        session.add(user_msg)

        # Bot reply (dummy logic)
        bot_reply = Message(
            chat_id=payload.chat_id,
            sender="bot",
            text=f"Echo: {payload.text}"
        )
        session.add(bot_reply)

        session.commit()

        return {"user_message": user_msg, "bot_reply": bot_reply}


# Get all messages of a chat window
@app.get("/chat/messages/{chat_id}")
def get_messages(chat_id: int):
    with Session(engine) as session:
        msgs = session.exec(select(Message).where(Message.chat_id == chat_id)).all()
        return msgs


# Root
@app.get("/")
def root():
    return {"message": "ChatGPT Backend Running!"}
