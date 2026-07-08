from fastapi import FastAPI
from src.api.event_routes import router as event_router

app = FastAPI(
  title="Cortado Smarty",
)

app.include_router(event_router)

@app.get("/")
def root():
  return {"message": "Welcome to Cortado Smarty!"}