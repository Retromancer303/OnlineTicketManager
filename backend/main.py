from fastapi import FastAPI

app = FastAPI(title="OnlineTicketManager")


@app.get("/api/health")
def health():
    return {"status": "ok"}