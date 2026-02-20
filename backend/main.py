from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

app = FastAPI()

# Request schema
class ChatRequest(BaseModel):
    query: str
    level: Literal["beginner", "intermediate", "advanced"]

# Response schema (optional but clean)
class ChatResponse(BaseModel):
    response: str

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(data: ChatRequest):
    
    # 🔹 Dummy logic (replace later with your real pipeline)
    dummy_reply = f"You asked: '{data.query}' | Difficulty level: {data.level}"

    return ChatResponse(response=dummy_reply)