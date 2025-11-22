from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, EmailStr
from sqlmodel import SQLModel, Field, Session, create_engine, select
from passlib.context import CryptContext
from datetime import datetime
import google.generativeai as genai
from fpdf import FPDF
import requests
from bs4 import BeautifulSoup
import os
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware

# ====================
# CONFIG / KEYS
# ====================
genai.configure(api_key="AIzaSyAiCAY9tsi9H5VpivDYsMxMZ_peJJj4vpo")
model = genai.GenerativeModel("gemini-2.0-flash")

INDIAN_KANOON_TOKEN = "7e9ee726df246c94ed0a3864c9e95c7eb471369d"
INDIAN_KANOON_SEARCH_URL = "https://www.indiankanoon.org/search/"

# ====================
# FASTAPI APP
# ====================
app = FastAPI(title="ChatGPT + Legal Assistant API (React Only)")

# 🔥 FIXED: CORS MUST COME IMMEDIATELY AFTER app CREATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================
# DATABASE MODELS
# ====================
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str

class Chat(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int
    title: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed: bool = Field(default=False)

class Message(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    chat_id: int
    sender: str
    text: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# ====================
# REQUEST MODELS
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
# MYSQL SETUP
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
# PASSWORD HASHING
# ====================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(pwd: str) -> str:
    return pwd_context.hash(pwd)

def verify_password(pwd: str, hashed: str) -> bool:
    return pwd_context.verify(pwd, hashed)

# ====================
# HELPER FUNCTIONS
# ====================
def search_similar_cases(summary: str):
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Authorization": f"Token {INDIAN_KANOON_TOKEN}"
    }
    params = {"formInput": summary, "doctypes": "judgments"}

    try:
        response = requests.get(INDIAN_KANOON_SEARCH_URL, params=params, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')

        cases = []
        for result in soup.select(".result_title")[:3]:
            title = result.get_text(strip=True)
            link = "https://www.indiankanoon.org" + result.find("a")["href"]
            cases.append(f"{title} - {link}")

        return cases
    except:
        return []

def get_chat_messages(session: Session, chat_id: int):
    return session.exec(
        select(Message).where(Message.chat_id == chat_id).order_by(Message.timestamp)
    ).all()

def generate_bot_reply(conversation_so_far: list, last_user_msg: str) -> str:
    prompt = f"""
You are a legal assistant helping someone describe a legal incident.

Your task:
1. Ask ONLY ONE follow-up question.
2. Ask the MOST important missing detail.
3. Continue until you say "I have everything I need to prepare your report."

Conversation so far:
{conversation_so_far}

User said: "{last_user_msg}"

Respond with ONE question only.
"""
    try:
        return model.generate_content(prompt).text.strip()
    except:
        return "Error contacting AI model."

def build_pdf(session: Session, chat_id: int):
    messages = get_chat_messages(session, chat_id)
    conv = [{"user": m.text} if m.sender == "user" else {"bot": m.text} for m in messages]

    try:
        summary = model.generate_content(f"Summarize legally + list IPC sections:\n{conv}").text.strip()
    except:
        summary = "Summary error"

    try:
        ipc = model.generate_content(f"List IPC sections for:\n{summary}").text.strip().split("\n")
    except:
        ipc = []

    similar = search_similar_cases(summary)

    try:
        evidence = model.generate_content(f"What evidence is useful:\n{summary}").text.strip().split("\n")
    except:
        evidence = []

    pdf_name = f"incident_summary_chat_{chat_id}.pdf"
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Incident Summary", ln=True)
    pdf.set_font("Arial", "", 12)

    pdf.multi_cell(0, 8, summary)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "IPC Sections", ln=True)
    pdf.set_font("Arial", "", 12)
    for sec in ipc:
        pdf.multi_cell(0, 8, sec)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Similar Cases", ln=True)
    pdf.set_font("Arial", "", 12)
    for case in similar:
        pdf.multi_cell(0, 8, case)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Suggested Evidence", ln=True)
    pdf.set_font("Arial", "", 12)
    for e in evidence:
        pdf.multi_cell(0, 8, e)

    pdf.output(pdf_name)
    return pdf_name

# ====================
# AUTH API
# ====================
@app.post("/signup")
def signup(payload: SignupRequest):
    with Session(engine) as session:
        if session.exec(select(User).where(User.email == payload.email)).first():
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
            raise HTTPException(401, "Invalid credentials")
        return LoginResponse(id=user.id, email=user.email, message="Login successful")

# ====================
# CHAT API
# ====================
@app.post("/chat/new")
def create_chat(payload: CreateChatRequest):
    with Session(engine) as session:
        chat = Chat(user_id=payload.user_id, title=payload.title, completed=False)
        session.add(chat)
        session.commit()
        session.refresh(chat)
        return {"chat_id": chat.id, "title": chat.title}

@app.get("/chat/list/{user_id}")
def list_chats(user_id: int):
    with Session(engine) as session:
        return session.exec(
            select(Chat).where(Chat.user_id == user_id).order_by(Chat.created_at.desc())
        ).all()

@app.post("/chat/send")
def send_message(payload: SendMessageRequest):
    with Session(engine) as session:
        chat = session.get(Chat, payload.chat_id)
        if not chat:
            raise HTTPException(404, "Chat not found")

        if chat.completed:
            return JSONResponse(
                {"detail": "Chat completed. Start a new chat."}, status_code=400
            )

        user_msg = Message(chat_id=chat.id, sender="user", text=payload.text)
        session.add(user_msg)
        session.commit()

        msgs = get_chat_messages(session, chat.id)
        conv = [{"user": m.text} if m.sender == "user" else {"bot": m.text} for m in msgs]

        bot_text = generate_bot_reply(conv, payload.text)
        bot_msg = Message(chat_id=chat.id, sender="bot", text=bot_text)
        session.add(bot_msg)
        session.commit()

        pdf_path = None
        if "I have everything I need to prepare your report." in bot_text:
            pdf_path = build_pdf(session, chat.id)
            chat.completed = True
            session.add(chat)
            session.commit()

        return {
            "user_message": user_msg,
            "bot_message": bot_msg,
            "completed": chat.completed,
            "pdf_path": pdf_path,
        }

@app.get("/chat/messages/{chat_id}")
def get_messages(chat_id: int):
    with Session(engine) as session:
        return get_chat_messages(session, chat_id)

@app.post("/chat/reset/{chat_id}")
def reset_chat(chat_id: int):
    with Session(engine) as session:
        chat = session.get(Chat, chat_id)
        if not chat:
            raise HTTPException(404, "Chat not found")

        msgs = session.exec(select(Message).where(Message.chat_id == chat_id)).all()
        for m in msgs:
            session.delete(m)

        chat.completed = False
        session.add(chat)
        session.commit()

        pdf_path = f"incident_summary_chat_{chat_id}.pdf"
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

        return {"message": "Chat reset"}

@app.get("/download/{chat_id}")
def download(chat_id: int):
    path = f"incident_summary_chat_{chat_id}.pdf"
    if not os.path.exists(path):
        raise HTTPException(404, "PDF not found")
    return FileResponse(path)

# ====================
# HEALTH CHECK
# ====================
@app.get("/health")
def health():
    return {"status": "ok"}
