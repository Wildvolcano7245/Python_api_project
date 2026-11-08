from fastapi import FastAPI
from darkui import dark_mode

# 1. Disable the default light docs
app = FastAPI(title="My API", docs_url=None)

# 2. Attach dark Swagger UI
dark_mode(app)


# 3. Your regular endpoints
@app.get("/")
def read_root():
    return {"status": "ok"}

