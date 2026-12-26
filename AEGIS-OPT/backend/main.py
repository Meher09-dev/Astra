import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from engine import Sim

app, sim = FastAPI(title="CRISISIQ"), Sim()
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS","http://localhost:3000").split(","), allow_methods=["*"], allow_headers=["*"])

class Action(BaseModel):
    type: str
    target: Optional[str] = None
    resource: Optional[str] = None
    value: Optional[float] = None

def safe(fn):
    try: return fn()
    except (ValueError, KeyError, StopIteration, TypeError) as e: raise HTTPException(400, str(e) or "Invalid target")

@app.get("/api/state")
def state(): return sim.view()
@app.post("/api/action")
def action(a: Action): return safe(lambda: sim.act(a.model_dump()))
@app.post("/api/whatif")
def whatif(a: list[Action]): return safe(lambda: sim.whatif([x.model_dump() for x in a]))
@app.get("/api/sitrep")
def sitrep(): return {"text": sim.sitrep()}
