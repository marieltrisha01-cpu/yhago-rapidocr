# ─────── Created: 2026-12-06 | Purpose: Free Self-Hosted Non-AI RapidOCR Microservice for GCash/GoTyme Receipts (Render Free Tier 512MB) ───────
# Run with AI CLI: uvicorn main:app --host 0.0.0.0 --port 8000

import os
import hmac
import urllib.request
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from rapidocr_onnxruntime import RapidOCR

app = FastAPI(title="YHAGO RapidOCR Service", version="1.0.0")
ocr_engine = RapidOCR()
OCR_TOKEN = os.getenv("OCR_TOKEN", "").strip()


class OcrUrlRequest(BaseModel):
    imageUrl: str


@app.get("/health")
def health():
    return {"ok": True, "engine": "rapidocr-onnxruntime"}


@app.post("/ocr")
def ocr_from_url(req: OcrUrlRequest, x_ocr_token: str | None = Header(default=None)):
    if OCR_TOKEN:
        if not x_ocr_token or not hmac.compare_digest(x_ocr_token.strip(), OCR_TOKEN):
            raise HTTPException(status_code=401, detail="UNAUTHORIZED")

    url = (req.imageUrl or "").strip()
    if not url.startswith(("https://", "http://")):
        raise HTTPException(status_code=400, detail="INVALID_IMAGE_URL")

    try:
        http_req = urllib.request.Request(
            url,
            headers={"User-Agent": "YHAGO-RapidOCR/1.0"},
        )
        with urllib.request.urlopen(http_req, timeout=10) as resp:
            img_bytes = resp.read(5 * 1024 * 1024)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"IMAGE_FETCH_FAILED: {exc}")

    try:
        result, _ = ocr_engine(img_bytes)
        lines = [item[1] for item in (result or []) if len(item) >= 2 and item[1]]
        text = "\n".join(lines).strip()
        return {"ok": True, "text": text, "lineCount": len(lines)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"OCR_FAILED: {exc}")
