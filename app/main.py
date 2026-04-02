from fastapi import FastAPI
from routes import auth, projects, snippets
import firebase_admin
from dotenv import load_dotenv
import pathlib

basedir = pathlib.Path(__file__).parents[1]
load_dotenv(basedir / ".env")
app = FastAPI()
app.include_router(router)
firebase_admin.initialize_app()

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(snippets.router)

# https://medium.com/@gabriel.cournelle/firebase-authentication-in-the-backend-with-fastapi-4ff3d5db55ca