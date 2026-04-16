from app.db.init_db import init_db
from fastapi import FastAPI
from app.db.models import Base
from app.db.session import engine
from app.api.chat import router
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="HCP AI CRM Backend")

app.include_router(router, prefix="/v1")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],   # allows OPTIONS, POST, GET, etc.
    allow_headers=["*"],
)    
    
@app.get("/")
def health():
    return {"status": "ok"}