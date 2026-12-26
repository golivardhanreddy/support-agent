from fastapi import FastAPI
from pydantic import BaseModel, Field
from src.agent import ask

app = FastAPI(title="Docs Support Agent")

class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)

@app.post("/chat")
def chat(q: Question):
    return ask(q.question)
