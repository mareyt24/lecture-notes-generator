from pathlib import Path
import sys

from fastapi import FastAPI

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api.routes import router  # noqa: E402


app = FastAPI(
    title="Lecture Notes Generator",
    description="Сервис для преобразования текста лекции в структурированный конспект",
    version="1.0.0",
)

app.include_router(router)


@app.get("/")
def root():
    """
    Корневой endpoint оставляем JSON-ответом.

    Почему так:
    - это удобная техническая проверка, что приложение поднялось;
    - старые тесты и внешние клиенты ожидают именно JSON;
    - UI вынесен отдельно на /ui, чтобы не ломать контракт /.
    """
    return {"message": "Lecture Notes Generator is running"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
