from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import models
from database import get_db, engine
from routers import users, books, ingredients, recipes, instructions, auth
from dotenv import load_dotenv

load_dotenv()
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Recipe Book API", version="2.0.0")

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Tu frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]  # Importante para tokens
)

# app.include_router(users.router)
# app.include_router(books.router)
# app.include_router(recipes.router)
app.include_router(ingredients.router)
# app.include_router(instructions.router)
app.include_router(auth.router)

@app.get("/")
def read_root():
    return {"message": "Recipe Book API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)