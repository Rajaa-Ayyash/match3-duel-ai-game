from fastapi import FastAPI

app = FastAPI(title="Match-3 Duel AI API")

@app.get("/health")
def health():
    return {"status": "ok"}
