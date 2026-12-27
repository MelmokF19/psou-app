# -*- coding: utf-8 -*-
"""
Сервер для мини-приложения "Псоу — Граница".
Хранит content.json на диске и принимает файлы. Запуск:

    pip install fastapi uvicorn python-multipart
    set ADMIN_TOKEN=ваш-секретный-токен
    uvicorn backend:app --host 0.0.0.0 --port 8000

После запуска:
  приложение:  http://localhost:8000/          (index.html)
  админ-панель: http://localhost:8000/admin.html
"""
import json
import os
import secrets
import shutil
import uuid

from fastapi import FastAPI, Header, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

TOKEN = os.environ.get("ADMIN_TOKEN") or secrets.token_hex(16)
if not os.environ.get("ADMIN_TOKEN"):
    print("=" * 60)
    print("ADMIN_TOKEN не задан — сгенерирован временный:")
    print("ADMIN_TOKEN =", TOKEN)
    print("Сохраните его и укажите в настройках админ-панели.")
    print("=" * 60)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
CONTENT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.json")

app = FastAPI(title="Psou Granitsa CMS")


def check(token: str):
    if not token or not secrets.compare_digest(token, TOKEN):
        raise HTTPException(status_code=401, detail="Неверный токен")


@app.get("/api/content")
def get_content():
    with open(CONTENT_PATH, encoding="utf-8") as f:
        return json.load(f)


@app.put("/api/content")
def put_content(payload: dict, x_admin_token: str = Header(default="")):
    check(x_admin_token)
    tmp = CONTENT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    shutil.move(tmp, CONTENT_PATH)
    return {"ok": True}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...), x_admin_token: str = Header(default="")):
    check(x_admin_token)
    ext = os.path.splitext(file.filename)[1][:20] or ""
    name = uuid.uuid4().hex + ext
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return {"path": "/uploads/" + name, "name": file.filename}


@app.get("/uploads/{name}")
def uploads(name: str):
    safe = os.path.basename(name)
    path = os.path.join(UPLOAD_DIR, safe)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404)
    return FileResponse(path)


app.mount("/", StaticFiles(directory=os.path.dirname(os.path.abspath(__file__)), html=True), name="static")
