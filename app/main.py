from fastapi import FastAPI
from app.database import Base, engine

from app.routes import auth, projects, snippets

app = FastAPI()

Base.metadata.create_all(bind=engine)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(snippets.router)