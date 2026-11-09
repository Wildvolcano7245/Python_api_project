from fastapi import FastAPI
from darkui import dark_mode

app = FastAPI(title="My API", docs_url=None)

dark_mode(app)




