from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html


def dark_mode(app: FastAPI, path: str = "/docs") -> None:
    """Mounts a dark-mode Swagger UI endpoint to the given FastAPI application."""

    @app.get(path, include_in_schema=False)
    async def custom_swagger_ui_html():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title=f"{app.title} - Swagger UI (Dark)",
            swagger_css_url="https://cdn.jsdelivr.net/gh/Itz-fork/Fastapi-Swagger-UI-Dark/assets/swagger_ui_dark.min.css",
            swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        )