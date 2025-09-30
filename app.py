import io, os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from PIL import Image, ImageDraw, ImageFont
from jose import jwt, JWTError

# === Config from env ===
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET", "change-me")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="GeoRoadScan Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

class Layer(BaseModel):
    src: Optional[str] = None
    x: int = 0
    y: int = 0
    w: Optional[int] = None
    h: Optional[int] = None
    opacity: float = 1.0

class ExportPayload(BaseModel):
    width: int = 1200
    height: int = 800
    layers: List[Layer] = []
    format: str = "PNG"
    add_watermark: bool = True

def verify_jwt(auth_header: str | None):
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = auth_header.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, SUPABASE_JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload

def load_image_safe(src_rel: str) -> Image.Image:
    # only allow files under ./assets
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "assets"))
    candidate = os.path.abspath(os.path.join(root, src_rel))
    if not candidate.startswith(root) or not os.path.exists(candidate):
        raise FileNotFoundError(src_rel)
    return Image.open(candidate).convert("RGBA")

@app.get("/api/health")
def health():
    return {"ok": True}

@app.post("/api/export")
def export_image(payload: ExportPayload, authorization: str = Header(None)):
    verify_jwt(authorization)

    W, H = max(1, payload.width), max(1, payload.height)
    canvas = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    draw = ImageDraw.Draw(canvas)

    for i, layer in enumerate(payload.layers or []):
        try:
            if layer.src:
                img = load_image_safe(layer.src)
                if layer.w and layer.h:
                    img = img.resize((layer.w, layer.h), Image.LANCZOS)
                if layer.opacity < 1.0:
                    a = img.getchannel("A").point(lambda p: int(p * layer.opacity))
                    img.putalpha(a)
                canvas.alpha_composite(img, (layer.x, layer.y))
            else:
                # placeholder rectangle if no src
                box = [layer.x, layer.y, layer.x + (layer.w or 120), layer.y + (layer.h or 120)]
                draw.rectangle(box, outline=(0,0,0,255), width=2)
        except FileNotFoundError:
            # draw placeholder with the missing src path
            box = [layer.x, layer.y, layer.x + (layer.w or 140), layer.y + (layer.h or 140)]
            draw.rectangle(box, outline=(200,0,0,255), width=3)
            draw.text((layer.x+6, layer.y+6), f"missing:\n{layer.src}", fill=(200,0,0,200))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Layer {i} error: {e}")

    if payload.add_watermark:
        wm = "© GeoRoadScan — SaaS export"
        draw.rectangle([6, H-28, 6+draw.textlength(wm)+10, H-6], fill=(255,255,255,160))
        draw.text((12, H-24), wm, fill=(0,0,0,200))

    out = io.BytesIO()
    fmt = (payload.format or "PNG").upper()
    if fmt == "PDF":
        canvas.convert("RGB").save(out, format="PDF")
        media = "application/pdf"
        fname = "export.pdf"
    else:
        canvas.save(out, format="PNG")
        media = "image/png"
        fname = "export.png"
    out.seek(0)
    return StreamingResponse(out, media_type=media, headers={"Content-Disposition": f'attachment; filename="{fname}"'})
