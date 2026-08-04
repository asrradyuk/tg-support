from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, engine
from .routes import internal, operator

app = FastAPI(title="Support API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(internal.router)
app.include_router(operator.router)


@app.on_event("startup")
def setup():
    Base.metadata.create_all(engine)


@app.get("/health")
def health():
    return {"ok": True}
