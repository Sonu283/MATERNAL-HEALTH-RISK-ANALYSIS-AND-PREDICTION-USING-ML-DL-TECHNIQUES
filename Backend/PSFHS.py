
# import os
# import io
# import tempfile
# import base64
# from typing import Dict, Tuple

# import torch
# import numpy as np
# import cv2
# import segmentation_models_pytorch as smp
# import SimpleITK as sitk
# from PIL import Image

# from fastapi import FastAPI, UploadFile, File, HTTPException, Query
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware

# # ------------------- Config -------------------
# CLASSES = 3
# MODEL_PATH = "models/deeplabv3plus_best.pth"
# INPUT_SIZE = (256, 256)  # (W, H)

# CLASS_COLORS = {
#     0: (0, 0, 0),    # Background
#     1: (0, 255, 0),  # Pubic Symphysis
#     2: (0, 0, 255),  # Fetal Head
# }

# # ------------------- Device & Model -------------------
# device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# def load_model() -> torch.nn.Module:
#     if not os.path.exists(MODEL_PATH):
#         raise FileNotFoundError(f"Model checkpoint not found at '{MODEL_PATH}'.")
#     model = smp.DeepLabV3Plus(
#         encoder_name="resnet34",
#         encoder_weights=None,
#         in_channels=3,
#         classes=CLASSES,
#     )
#     state = torch.load(MODEL_PATH, map_location=device)
#     state_dict = state.get("state_dict", state)
#     model.load_state_dict(state_dict)
#     model.to(device).eval()
#     return model

# model = load_model()

# # ------------------- Utils -------------------
# IMG_EXTS_SITK = {".mha", ".mhd", ".nii", ".nii.gz"}
# IMG_EXTS_PIL  = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

# def _normalize_to_3ch(image_np: np.ndarray) -> np.ndarray:
#     """Ensure image is 3-channel (RGB)."""
#     if image_np.ndim == 2:
#         image_np = np.stack([image_np] * 3, axis=-1)
#     elif image_np.ndim == 3:
#         if image_np.shape[0] in (1, 3) and image_np.shape[0] < image_np.shape[2]:
#             c, h, w = image_np.shape
#             if h > 16 and w > 16:
#                 image_np = np.transpose(image_np, (1, 2, 0))
#         if image_np.shape[-1] > 3:
#             image_np = image_np[..., :3]
#         if image_np.shape[-1] == 1:
#             image_np = np.concatenate([image_np] * 3, axis=-1)
#     else:
#         raise ValueError(f"Unsupported image shape: {image_np.shape}")
#     return image_np

# def read_med_image_with_sitk_from_bytes(file_bytes: bytes) -> np.ndarray:
#     with tempfile.NamedTemporaryFile(delete=False, suffix=".mha") as tmp:
#         tmp.write(file_bytes)
#         tmp_path = tmp.name
#     try:
#         itk_img = sitk.ReadImage(tmp_path)
#         arr = sitk.GetArrayFromImage(itk_img).astype(np.float32)
#         if arr.ndim == 3 and arr.shape[0] > 1:
#             mid = arr.shape[0] // 2
#             arr = arr[mid]
#         return arr
#     finally:
#         os.remove(tmp_path)

# def read_standard_image_with_pil_from_bytes(file_bytes: bytes) -> np.ndarray:
#     try:
#         img = Image.open(io.BytesIO(file_bytes))
#         if img.mode not in ("RGB", "L"):
#             img = img.convert("RGB")
#         return np.array(img).astype(np.float32)
#     except Exception:
#         raise HTTPException(status_code=400, detail="Invalid image format.")

# def preprocess_image(file_bytes: bytes, filename: str) -> Tuple[torch.Tensor, np.ndarray]:
#     ext = os.path.splitext(filename.lower())[1]
#     if filename.lower().endswith(".nii.gz"):
#         ext = ".nii.gz"

#     if ext in IMG_EXTS_SITK:
#         image_np = read_med_image_with_sitk_from_bytes(file_bytes)
#     else:
#         image_np = read_standard_image_with_pil_from_bytes(file_bytes)

#     image_np = _normalize_to_3ch(image_np)
#     orig_img = cv2.resize(image_np, INPUT_SIZE, interpolation=cv2.INTER_LINEAR)

#     img_norm = orig_img / 255.0 if orig_img.max() > 1.5 else orig_img
#     tensor = torch.from_numpy(img_norm).float().permute(2, 0, 1).unsqueeze(0)
#     return tensor, orig_img

# def percentage_per_class(pred_mask: np.ndarray) -> Dict[str, float]:
#     total = pred_mask.size
#     class_map = {0: 'Background', 1: 'Pubic Symphysis', 2: 'Fetal Head'}
#     return {class_map[l]: round(100.0 * float((pred_mask == l).sum()) / total, 4) for l in class_map}

# def risk_level(percentages: Dict[str, float]):
#     fh = percentages.get('Fetal Head', 0.0)
#     ps = percentages.get('Pubic Symphysis', 0.0)
#     if fh > 30.0 or ps < 0.5:
#         return "High Risk", "Extensive fetal head descent or poorly detected pubic symphysis."
#     elif fh > 10.0:
#         return "Moderate Risk", "Significant fetal head descent."
#     elif fh > 0.1 and ps > 0.5:
#         return "Low Risk", "Fetal head present but not yet deeply descended."
#     else:
#         return "Uncertain", "Very little or no fetal head/symphysis detected."

# def create_color_overlay(pred_mask: np.ndarray, orig_img: np.ndarray) -> np.ndarray:
#     overlay = np.zeros_like(orig_img, dtype=np.uint8)
#     for cls, color in CLASS_COLORS.items():
#         overlay[pred_mask == cls] = color
#     return cv2.addWeighted(orig_img.astype(np.uint8), 0.6, overlay, 0.4, 0)

# def encode_image_to_base64(image_np: np.ndarray) -> str:
#     """Lossless PNG encoding to base64 (safe round-trip)."""
#     _, buffer = cv2.imencode(".png", cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR))
#     return base64.b64encode(buffer).decode("utf-8")

# # ------------------- FastAPI App -------------------
# app = FastAPI(title="Maternal Health Risk Segmentation API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# @app.get("/")
# def root():
#     return {"status": "ok", "model": "DeepLabV3Plus(resnet34)", "device": str(device)}

# # @app.post("/predict")
# # async def predict(
# #     file: UploadFile = File(...),
# #     return_overlay: bool = Query(True, description="Return base64 segmentation overlay image")
# # ):
# #     if not file.filename:
# #         raise HTTPException(status_code=400, detail="No filename provided.")
    
# #     contents = await file.read()
# #     if not contents:
# #         raise HTTPException(status_code=400, detail="Uploaded file is empty.")

# #     try:
# #         tensor, orig_img = preprocess_image(contents, file.filename)
# #         tensor = tensor.to(device)

# #         with torch.no_grad():
# #             output = model(tensor)
# #             if isinstance(output, dict) and "out" in output:
# #                 output = output["out"]
# #             pred_mask = torch.argmax(output, dim=1).squeeze().cpu().numpy()

# #         percentages = percentage_per_class(pred_mask)
# #         level, reason = risk_level(percentages)

# #         response = {
# #             "filename": file.filename,
# #             "percentages": percentages,
# #             "risk_level": level,
# #             "reason": reason
# #         }

# #         if return_overlay:
# #             overlay = create_color_overlay(pred_mask, orig_img)
# #             response["segmentation_overlay"] = encode_image_to_base64(overlay)

# #         return JSONResponse(content=response)

# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))
# from fastapi.responses import JSONResponse, StreamingResponse

# @app.post("/PSFHS-predict")
# async def predict(
#     file: UploadFile = File(...),
#     return_overlay: str = Query("json", description="Options: 'json' (default), 'image'")
# ):
#     if not file.filename:
#         raise HTTPException(status_code=400, detail="No filename provided.")
    
#     contents = await file.read()
#     if not contents:
#         raise HTTPException(status_code=400, detail="Uploaded file is empty.")

#     try:
#         tensor, orig_img = preprocess_image(contents, file.filename)
#         tensor = tensor.to(device)

#         with torch.no_grad():
#             output = model(tensor)
#             if isinstance(output, dict) and "out" in output:
#                 output = output["out"]
#             pred_mask = torch.argmax(output, dim=1).squeeze().cpu().numpy()

#         percentages = percentage_per_class(pred_mask)
#         level, reason = risk_level(percentages)

#         overlay = create_color_overlay(pred_mask, orig_img)

#         # ---------- Mode 1: Return JSON ----------
#         if return_overlay == "json":
#             response = {
#                 "filename": file.filename,
#                 "percentages": percentages,
#                 "risk_level": level,
#                 "reason": reason,
#                 "segmentation_overlay": encode_image_to_base64(overlay),
#             }
#             return JSONResponse(content=response)

#         # ---------- Mode 2: Return Image ----------
#         elif return_overlay == "image":
#             _, buffer = cv2.imencode(".png", cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
#             return StreamingResponse(io.BytesIO(buffer.tobytes()), media_type="image/png")

#         else:
#             raise HTTPException(status_code=400, detail="Invalid return_overlay option. Use 'json' or 'image'.")

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# # app.py
# import io
# import os
# import tempfile
# import base64
# from typing import Optional, Tuple

# import cv2
# import numpy as np
# import torch
# import SimpleITK as sitk
# import matplotlib

# matplotlib.use("Agg")
# import matplotlib.pyplot as plt
# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse, Response
# import segmentation_models_pytorch as smp

# # ---------------- Config ----------------
# WEIGHTS_PATH = os.getenv("WEIGHTS_PATH", "models/deeplabv3plus_best.pth")
# IMG_SIZE = int(os.getenv("IMG_SIZE", 256))
# CLASS_MAP = {0: "Background", 1: "Pubic Symphysis", 2: "Fetal Head"}
# STD_IMG_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
# META_IMG_EXTS = {".mha", ".mhd"}

# # ---------------- App ----------------
# app = FastAPI(
#     title="Fetal US Segmentation API",
#     description="Endpoints: /predict_image (PNG) and /predict_both (JSON + base64 PNG).",
#     version="1.0.0",
# )

# # ---------------- Model (lazy load) ----------------
# _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# _model: Optional[torch.nn.Module] = None


# def get_model():
#     """Lazy-loads the model and tolerates various checkpoint formats."""
#     global _model
#     if _model is None:
#         if not os.path.exists(WEIGHTS_PATH):
#             raise RuntimeError(f"Missing weights at {WEIGHTS_PATH}")
#         model = smp.DeepLabV3Plus(encoder_name="resnet34", encoder_weights=None, in_channels=3, classes=len(CLASS_MAP))
#         ckpt = torch.load(WEIGHTS_PATH, map_location=_device)

#         # Extract state dict in common patterns
#         if isinstance(ckpt, dict):
#             if "state_dict" in ckpt:
#                 sd = ckpt["state_dict"]
#             elif "model_state" in ckpt:
#                 sd = ckpt["model_state"]
#             elif "model" in ckpt:
#                 sd = ckpt["model"]
#             else:
#                 sd = ckpt
#         else:
#             sd = ckpt

#         # Try direct load, else strip module. prefix and retry
#         try:
#             model.load_state_dict(sd)
#         except Exception:
#             new_sd = {}
#             for k, v in sd.items():
#                 new_key = k.replace("module.", "") if k.startswith("module.") else k
#                 new_sd[new_key] = v
#             model.load_state_dict(new_sd)

#         model.to(_device).eval()
#         _model = model
#     return _model


# # ---------------- IO helpers ----------------
# def _ext_from_filename(filename: Optional[str]) -> Optional[str]:
#     if not filename:
#         return None
#     return os.path.splitext(filename)[1].lower()


# def _read_image_bytes(image_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
#     """
#     Return HxWx3 float32 RGB image scaled ~0..255 (not normalized).
#     Handles:
#       - standard images via OpenCV
#       - meta-image (.mha/.mhd) via SimpleITK (2D or 3D volumes -> middle slice)
#       - CHW/HWC channel layouts
#     """
#     data = np.frombuffer(image_bytes, np.uint8)
#     bgr = cv2.imdecode(data, cv2.IMREAD_ANYDEPTH | cv2.IMREAD_COLOR)
#     if bgr is not None:
#         arr = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
#     else:
#         # fallback: write to temp and read with SimpleITK
#         suffix = ".mha"
#         ext = _ext_from_filename(filename)
#         if ext in META_IMG_EXTS:
#             suffix = ext
#         with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
#             tmp.write(image_bytes)
#             tmp.flush()
#             tmp_path = tmp.name
#         try:
#             sitk_img = sitk.ReadImage(tmp_path)
#             arr = sitk.GetArrayFromImage(sitk_img).astype(np.float32)
#         finally:
#             try:
#                 os.remove(tmp_path)
#             except OSError:
#                 pass

#     # Normalize shape to HWC with 3 channels
#     if arr.ndim == 3:
#         # Cases: (H,W,C) where C==1 or 3 => OK
#         #        (C,H,W) where C==1 or 3 => transpose -> HWC
#         #        (Z,H,W) => volume -> select middle slice
#         #        (Z,H,W,C) => volume with channels -> select middle slice
#         if arr.shape[0] in (1, 3) and arr.shape[-1] not in (1, 3):
#             # CHW -> HWC
#             arr = np.transpose(arr, (1, 2, 0))
#         elif arr.shape[0] > 1 and arr.shape[1] != arr.shape[2] and arr.shape[-1] in (1,):
#             # ambiguous, treat first dim as Z -> take middle slice
#             mid = arr.shape[0] // 2
#             arr = arr[mid]
#         elif arr.shape[0] > 1 and arr.shape[-1] > 3 and arr.ndim == 4:
#             # (Z,H,W,C) -> take middle slice
#             mid = arr.shape[0] // 2
#             arr = arr[mid]
#         # else assume HWC already

#     if arr.ndim == 2:
#         arr = np.stack([arr, arr, arr], axis=-1).astype(np.float32)

#     if arr.ndim == 3 and arr.shape[-1] > 3:
#         arr = arr[:, :, :3]

#     if arr.ndim != 3 or arr.shape[-1] != 3:
#         raise ValueError(f"Unsupported image shape after reading: {arr.shape}")

#     # If values are not in 0-255 range, normalize to 0-255
#     if arr.max() > 255 or arr.min() < 0:
#         arr = 255.0 * (arr - arr.min()) / (arr.max() - arr.min() + 1e-8)

#     return arr.astype(np.float32)


# def _read_mask_bytes(mask_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
#     """
#     Return 2D integer mask (H,W).
#     Supports color or grayscale PNG/JPG masks or SimpleITK meta-images.
#     """
#     data = np.frombuffer(mask_bytes, np.uint8)
#     img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
#     if img is not None:
#         if img.ndim == 3:
#             # convert colored labels to single channel (assume integer encoded in color)
#             img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#         return img.astype(np.int64)

#     # fallback SimpleITK
#     suffix = ".mha"
#     ext = _ext_from_filename(filename)
#     if ext in META_IMG_EXTS:
#         suffix = ext
#     with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
#         tmp.write(mask_bytes)
#         tmp.flush()
#         tmp_path = tmp.name
#     try:
#         sitk_img = sitk.ReadImage(tmp_path)
#         arr = sitk.GetArrayFromImage(sitk_img).astype(np.int64)
#     finally:
#         try:
#             os.remove(tmp_path)
#         except OSError:
#             pass

#     # If 3D volume, take middle slice
#     if arr.ndim == 3 and arr.shape[0] > 1:
#         arr = arr[arr.shape[0] // 2]
#     if arr.ndim == 3 and arr.shape[-1] in (1,):
#         arr = arr[..., 0]
#     if arr.ndim != 2:
#         raise ValueError(f"Unsupported mask shape after reading: {arr.shape}")
#     return arr


# # ---------------- Preprocessing / metrics ----------------
# def _preprocess_image(img_hwc: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
#     img = cv2.resize(img_hwc, (size, size), interpolation=cv2.INTER_LINEAR)
#     img = (img / 255.0).astype(np.float32)
#     return torch.from_numpy(img).permute(2, 0, 1).unsqueeze(0)


# def _preprocess_mask(mask_hw: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
#     m = cv2.resize(mask_hw.astype(np.int64), (size, size), interpolation=cv2.INTER_NEAREST)
#     return torch.from_numpy(m).unsqueeze(0)


# def _percentages(pred_mask_hw: torch.Tensor) -> dict:
#     arr = pred_mask_hw.cpu().numpy()
#     total = arr.size
#     return {CLASS_MAP[c]: float((arr == c).sum() * 100.0 / total) for c in sorted(CLASS_MAP.keys())}


# def _classes_present(pred_mask_hw: torch.Tensor) -> list:
#     present = np.unique(pred_mask_hw.cpu().numpy()).tolist()
#     return [CLASS_MAP[c] for c in present if c in CLASS_MAP]


# def _risk_from_percentages(p: dict) -> Tuple[str, str]:
#     fh = p.get("Fetal Head", 0.0)
#     ps = p.get("Pubic Symphysis", 0.0)
#     if fh > 30.0 or ps < 0.5:
#         return "High Risk", "Extensive fetal head descent or poorly detected pubic symphysis."
#     elif fh > 10.0:
#         return "Moderate Risk", "Significant fetal head descent."
#     elif fh > 0.1 and ps > 0.5:
#         return "Low Risk", "Fetal head present but not yet deeply descended."
#     else:
#         return "Uncertain", "Very little or no fetal head/symphysis detected."


# # ---------------- Visualization ----------------
# def _compose_triptych_bytes(image_tensor: torch.Tensor, pred_mask: torch.Tensor, true_mask: Optional[torch.Tensor], title_text: Optional[str] = None) -> bytes:
#     """
#     Returns PNG bytes of a 3-panel figure (input | predicted | ground truth optional) with an optional title line.
#     """
#     img = image_tensor.squeeze(0).cpu().numpy().transpose(1, 2, 0)  # HWC scaled 0..1
#     img_show = (img * 255.0).clip(0, 255).astype(np.uint8)

#     pred = pred_mask.squeeze(0).cpu().numpy().astype(np.uint8)
#     has_gt = true_mask is not None
#     cols = 3 if has_gt else 2
#     fig = plt.figure(figsize=(4 * cols, 4))
#     ax1 = plt.subplot(1, cols, 1); ax1.imshow(img_show); ax1.set_title("Input Image"); ax1.axis("off")
#     ax2 = plt.subplot(1, cols, 2); ax2.imshow(pred, cmap="jet", vmin=0, vmax=len(CLASS_MAP)-1); ax2.set_title("Predicted Mask"); ax2.axis("off")
#     if has_gt:
#         gt = true_mask.squeeze(0).cpu().numpy().astype(np.uint8)
#         ax3 = plt.subplot(1, cols, 3); ax3.imshow(gt, cmap="jet", vmin=0, vmax=len(CLASS_MAP)-1); ax3.set_title("Ground Truth Mask"); ax3.axis("off")

#     if title_text:
#         plt.suptitle(title_text, y=0.98, fontsize=10)
#     plt.tight_layout(rect=[0, 0, 1, 0.95])
#     buf = io.BytesIO()
#     fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
#     plt.close(fig)
#     buf.seek(0)
#     return buf.read()


# # ---------------- Endpoints ----------------
# @app.get("/health")
# def health():
#     _ = get_model()
#     return {"status": "ok", "device": str(_device)}


# @app.post("/predict_image", responses={200: {"content": {"image/png": {}}}})
# async def predict_image(
#     image: UploadFile = File(..., description="Ultrasound image (.png/.jpg/.mha/.mhd)"),
#     mask: Optional[UploadFile] = File(None, description="Optional GT mask (.png/.mha/.mhd)")
# ) -> Response:
#     """
#     Returns a binary PNG (triptych) containing Input | Predicted | Ground Truth(optional).
#     """
#     try:
#         img_bytes = await image.read()
#         img = _read_image_bytes(img_bytes, image.filename)
#         img_t = _preprocess_image(img, IMG_SIZE)

#         true_mask_t = None
#         if mask is not None:
#             m_bytes = await mask.read()
#             m = _read_mask_bytes(m_bytes, mask.filename)
#             true_mask_t = _preprocess_mask(m, IMG_SIZE)

#         model = get_model()
#         with torch.inference_mode():
#             out = model(img_t.to(_device))
#             if isinstance(out, dict) and "out" in out:
#                 out = out["out"]
#             if not torch.is_tensor(out):
#                 raise RuntimeError("Model returned unexpected type")
#             pred = torch.argmax(out, dim=1)

#         pct = _percentages(pred)
#         present = _classes_present(pred)
#         risk_level, reason = _risk_from_percentages(pct)
#         title = f"Classes: {', '.join(present)} | Risk: {risk_level}"

#         png_bytes = _compose_triptych_bytes(img_t.cpu(), pred.cpu(), true_mask_t.cpu() if true_mask_t is not None else None, title_text=title)
#         return Response(content=png_bytes, media_type="image/png")
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=str(e))


# @app.post("/predict_both")
# async def predict_both(
#     image: UploadFile = File(..., description="Ultrasound image (.png/.jpg/.mha/.mhd)"),
#     mask: Optional[UploadFile] = File(None, description="Optional GT mask (.png/.mha/.mhd)")
# ) -> JSONResponse:
#     """
#     Returns JSON with:
#      - metrics: classes_present, percentages, risk_level, reason
#      - image_base64: PNG triptych encoded as base64 string
#     """
#     try:
#         img_bytes = await image.read()
#         img = _read_image_bytes(img_bytes, image.filename)
#         img_t = _preprocess_image(img, IMG_SIZE)

#         true_mask_t = None
#         if mask is not None:
#             m_bytes = await mask.read()
#             m = _read_mask_bytes(m_bytes, mask.filename)
#             true_mask_t = _preprocess_mask(m, IMG_SIZE)

#         model = get_model()
#         with torch.inference_mode():
#             out = model(img_t.to(_device))
#             if isinstance(out, dict) and "out" in out:
#                 out = out["out"]
#             if not torch.is_tensor(out):
#                 raise RuntimeError("Model returned unexpected type")
#             pred = torch.argmax(out, dim=1)

#         pct = _percentages(pred)
#         present = _classes_present(pred)
#         risk_level, reason = _risk_from_percentages(pct)
#         title = f"Classes: {', '.join(present)} | Risk: {risk_level}"

#         png_bytes = _compose_triptych_bytes(img_t.cpu(), pred.cpu(), true_mask_t.cpu() if true_mask_t is not None else None, title_text=title)
#         img_b64 = base64.b64encode(png_bytes).decode("utf-8")

#         payload = {
#             "metrics": {
#                 "classes_present": present,
#                 "percentages": pct,
#                 "risk_level": risk_level,
#                 "reason": reason
#             },
#             "image_base64": img_b64
#         }
#         return JSONResponse(content=payload)
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=str(e))


# # app.py
# import io, os, tempfile
# from typing import Optional, Tuple

# import cv2
# import numpy as np
# import torch
# import SimpleITK as sitk
# import matplotlib
# matplotlib.use("Agg")
# import matplotlib.pyplot as plt
# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import Response
# import segmentation_models_pytorch as smp

# # ---------------- Config ----------------
# WEIGHTS_PATH = os.getenv("WEIGHTS_PATH", "models/deeplabv3plus_best.pth")
# IMG_SIZE = int(os.getenv("IMG_SIZE", 256))
# CLASS_MAP = {0: "Background", 1: "Pubic Symphysis", 2: "Fetal Head"}
# META_IMG_EXTS = {".mha", ".mhd"}

# # ---------------- App ----------------
# app = FastAPI(
#     title="Fetal US Segmentation API",
#     description="Returns a PNG image with predictions + header text.",
#     version="1.0.0",
# )

# # ---------------- Model (lazy load) ----------------
# _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# _model: Optional[torch.nn.Module] = None

# def get_model():
#     global _model
#     if _model is None:
#         if not os.path.exists(WEIGHTS_PATH):
#             raise RuntimeError(f"Missing weights at {WEIGHTS_PATH}")
#         model = smp.DeepLabV3Plus(
#             encoder_name="resnet34", encoder_weights=None, in_channels=3, classes=len(CLASS_MAP)
#         )
#         ckpt = torch.load(WEIGHTS_PATH, map_location=_device)
#         if isinstance(ckpt, dict):
#             if "state_dict" in ckpt: sd = ckpt["state_dict"]
#             elif "model_state" in ckpt: sd = ckpt["model_state"]
#             elif "model" in ckpt: sd = ckpt["model"]
#             else: sd = ckpt
#         else:
#             sd = ckpt
#         try:
#             model.load_state_dict(sd)
#         except Exception:
#             # handle "module." prefixes
#             model.load_state_dict({k.replace("module.", ""): v for k, v in sd.items()})
#         model.to(_device).eval()
#         _model = model
#     return _model

# # ---------------- IO helpers ----------------
# def _ext_from_filename(filename: Optional[str]) -> Optional[str]:
#     return os.path.splitext(filename)[1].lower() if filename else None

# def _read_image_bytes(image_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
#     data = np.frombuffer(image_bytes, np.uint8)
#     bgr = cv2.imdecode(data, cv2.IMREAD_ANYDEPTH | cv2.IMREAD_COLOR)
#     if bgr is not None:
#         arr = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
#     else:
#         suffix = ".mha"
#         ext = _ext_from_filename(filename)
#         if ext in META_IMG_EXTS:
#             suffix = ext
#         with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
#             tmp.write(image_bytes)
#             tmp.flush()
#             tmp_path = tmp.name
#         try:
#             arr = sitk.GetArrayFromImage(sitk.ReadImage(tmp_path)).astype(np.float32)
#         finally:
#             try: os.remove(tmp_path)
#             except OSError: pass
#     if arr.ndim == 2:  # grayscale
#         arr = np.stack([arr] * 3, axis=-1)
#     elif arr.ndim == 3 and arr.shape[0] > 3:  # 3D volume
#         arr = arr[arr.shape[0] // 2]
#         arr = np.stack([arr] * 3, axis=-1)
#     elif arr.ndim == 3 and arr.shape[-1] not in (1, 3):  # channels first
#         arr = np.transpose(arr, (1, 2, 0))
#     if arr.ndim == 3 and arr.shape[-1] == 1:
#         arr = np.repeat(arr, 3, axis=-1)
#     if arr.ndim != 3 or arr.shape[-1] != 3:
#         raise ValueError(f"Unsupported image shape after reading: {arr.shape}")
#     # Normalize
#     if arr.max() > 255 or arr.min() < 0:
#         arr = 255.0 * (arr - arr.min()) / (arr.max() - arr.min() + 1e-8)
#     return arr.astype(np.float32)

# def _read_mask_bytes(mask_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
#     data = np.frombuffer(mask_bytes, np.uint8)
#     img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
#     if img is not None:
#         if img.ndim == 3:
#             img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#         return img.astype(np.int64)
#     suffix = ".mha"
#     ext = _ext_from_filename(filename)
#     if ext in META_IMG_EXTS:
#         suffix = ext
#     with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
#         tmp.write(mask_bytes)
#         tmp.flush()
#         tmp_path = tmp.name
#     try:
#         arr = sitk.GetArrayFromImage(sitk.ReadImage(tmp_path)).astype(np.int64)
#     finally:
#         try: os.remove(tmp_path)
#         except OSError: pass
#     if arr.ndim == 3:
#         arr = arr[arr.shape[0] // 2]
#     return arr

# # ---------------- Preprocess / metrics ----------------
# def _preprocess_image(img_hwc: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
#     img = cv2.resize(img_hwc, (size, size), interpolation=cv2.INTER_LINEAR)
#     img = (img / 255.0).astype(np.float32)
#     return torch.from_numpy(img).permute(2, 0, 1).unsqueeze(0)

# def _preprocess_mask(mask_hw: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
#     m = cv2.resize(mask_hw.astype(np.int64), (size, size), interpolation=cv2.INTER_NEAREST)
#     return torch.from_numpy(m).unsqueeze(0)

# def _percentages(pred_mask_hw: torch.Tensor) -> dict:
#     arr = pred_mask_hw.cpu().numpy()
#     total = arr.size
#     return {CLASS_MAP[c]: float((arr == c).sum() * 100.0 / total) for c in sorted(CLASS_MAP.keys())}

# def _classes_present(pred_mask_hw: torch.Tensor) -> list:
#     present = np.unique(pred_mask_hw.cpu().numpy()).tolist()
#     return [CLASS_MAP[c] for c in present if c in CLASS_MAP]

# def _risk_from_percentages(p: dict) -> Tuple[str, str]:
#     fh = p.get("Fetal Head", 0.0)
#     ps = p.get("Pubic Symphysis", 0.0)
#     if fh > 30.0 or ps < 0.5:
#         return "High Risk", "Extensive fetal head descent or poorly detected pubic symphysis."
#     elif fh > 10.0:
#         return "Moderate Risk", "Significant fetal head descent."
#     elif fh > 0.1 and ps > 0.5:
#         return "Low Risk", "Fetal head present but not yet deeply descended."
#     else:
#         return "Uncertain", "Very little or no fetal head/symphysis detected."

# # ---------------- Compose PNG with header ----------------
# def _compose_triptych_bytes(image_tensor: torch.Tensor,
#                             pred_mask: torch.Tensor,
#                             true_mask: Optional[torch.Tensor],
#                             header_lines: list[str]) -> bytes:
#     img = image_tensor.squeeze(0).cpu().numpy().transpose(1, 2, 0)  # HWC [0,1]
#     img_show = (img * 255.0).clip(0, 255).astype(np.uint8)
#     pred = pred_mask.squeeze(0).cpu().numpy().astype(np.uint8)
#     cols = 3 if true_mask is not None else 2

#     fig = plt.figure(figsize=(5 * cols, 6))
#     ax1 = plt.subplot(1, cols, 1)
#     ax1.imshow(img_show)
#     ax1.set_title("Input Image")
#     ax1.axis("off")

#     ax2 = plt.subplot(1, cols, 2)
#     ax2.imshow(pred, cmap="jet", vmin=0, vmax=len(CLASS_MAP) - 1)
#     ax2.set_title("Predicted Mask")
#     ax2.axis("off")

#     if true_mask is not None:
#         gt = true_mask.squeeze(0).cpu().numpy().astype(np.uint8)
#         ax3 = plt.subplot(1, cols, 3)
#         ax3.imshow(gt, cmap="jet", vmin=0, vmax=len(CLASS_MAP) - 1)
#         ax3.set_title("Ground Truth Mask")
#         ax3.axis("off")

#     # Add header
#     header_text = "\n".join(header_lines)
#     plt.suptitle(header_text, y=0.98, fontsize=10, ha="center")

#     plt.tight_layout(rect=[0, 0, 1, 0.90])
#     buf = io.BytesIO()
#     fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
#     plt.close(fig)
#     buf.seek(0)
#     return buf.read()

# # ---------------- Endpoint ----------------
# @app.post("/predict_both", responses={200: {"content": {"image/png": {}}}})
# async def predict_both(
#     image: UploadFile = File(..., description="Ultrasound image (.png/.jpg/.mha/.mhd)"),
#     mask: Optional[UploadFile] = File(None, description="Optional GT mask (.png/.mha/.mhd)"),
# ) -> Response:
#     try:
#         # Read inputs
#         img_bytes = await image.read()
#         img = _read_image_bytes(img_bytes, image.filename)
#         img_t = _preprocess_image(img, IMG_SIZE)

#         true_mask_t = None
#         if mask is not None:
#             m_bytes = await mask.read()
#             m = _read_mask_bytes(m_bytes, mask.filename)
#             true_mask_t = _preprocess_mask(m, IMG_SIZE)

#         # Inference
#         model = get_model()
#         with torch.inference_mode():
#             out = model(img_t.to(_device))
#             if isinstance(out, dict) and "out" in out:
#                 out = out["out"]
#             pred = torch.argmax(out, dim=1)

#         # Metrics
#         pct = _percentages(pred)
#         present = _classes_present(pred)
#         risk_level, reason = _risk_from_percentages(pct)

#         # Header
#         header_lines = [
#             f"Classes present in prediction: {', '.join(present)}",
#             "Predicted mask composition by percentage:",
#             f"  Background: {pct['Background']:.2f}%",
#             f"  Pubic Symphysis: {pct['Pubic Symphysis']:.2f}%",
#             f"  Fetal Head: {pct['Fetal Head']:.2f}%",
#             f"Risk Level: {risk_level}",
#             f"Reason: {reason}",
#         ]

#         # Return PNG
#         png_bytes = _compose_triptych_bytes(
#             img_t.cpu(), pred.cpu(), true_mask_t.cpu() if true_mask_t is not None else None, header_lines
#         )
#         return Response(content=png_bytes, media_type="image/png")
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=str(e))





# app.py
import io, os, tempfile
from typing import Optional, Tuple

import cv2
import numpy as np
import torch
import SimpleITK as sitk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import segmentation_models_pytorch as smp

# ---------------- Config ----------------
WEIGHTS_PATH = os.getenv("WEIGHTS_PATH", "models/deeplabv3plus_best.pth")
IMG_SIZE = int(os.getenv("IMG_SIZE", 256))
CLASS_MAP = {0: "Background", 1: "Pubic Symphysis", 2: "Fetal Head"}
META_IMG_EXTS = {".mha", ".mhd"}

# ---------------- App ----------------
app = FastAPI(
    title="Fetal US Segmentation API",
    description="Returns prediction PNG as body + details as headers",
    version="1.0.0",
)

# ---------------- Model (lazy load) ----------------
_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_model: Optional[torch.nn.Module] = None

def get_model():
    global _model
    if _model is None:
        if not os.path.exists(WEIGHTS_PATH):
            raise RuntimeError(f"Missing weights at {WEIGHTS_PATH}")
        model = smp.DeepLabV3Plus(
            encoder_name="resnet34", encoder_weights=None, in_channels=3, classes=len(CLASS_MAP)
        )
        ckpt = torch.load(WEIGHTS_PATH, map_location=_device)
        if isinstance(ckpt, dict):
            if "state_dict" in ckpt: sd = ckpt["state_dict"]
            elif "model_state" in ckpt: sd = ckpt["model_state"]
            elif "model" in ckpt: sd = ckpt["model"]
            else: sd = ckpt
        else:
            sd = ckpt
        try:
            model.load_state_dict(sd)
        except Exception:
            # handle "module." prefixes
            model.load_state_dict({k.replace("module.", ""): v for k, v in sd.items()})
        model.to(_device).eval()
        _model = model
    return _model

# ---------------- IO helpers ----------------
def _ext_from_filename(filename: Optional[str]) -> Optional[str]:
    return os.path.splitext(filename)[1].lower() if filename else None

def _read_image_bytes(image_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
    data = np.frombuffer(image_bytes, np.uint8)
    bgr = cv2.imdecode(data, cv2.IMREAD_ANYDEPTH | cv2.IMREAD_COLOR)
    if bgr is not None:
        arr = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    else:
        suffix = ".mha"
        ext = _ext_from_filename(filename)
        if ext in META_IMG_EXTS:
            suffix = ext
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(image_bytes)
            tmp.flush()
            tmp_path = tmp.name
        try:
            arr = sitk.GetArrayFromImage(sitk.ReadImage(tmp_path)).astype(np.float32)
        finally:
            try: os.remove(tmp_path)
            except OSError: pass
    if arr.ndim == 2:  # grayscale
        arr = np.stack([arr] * 3, axis=-1)
    elif arr.ndim == 3 and arr.shape[0] > 3:  # 3D volume
        arr = arr[arr.shape[0] // 2]
        arr = np.stack([arr] * 3, axis=-1)
    elif arr.ndim == 3 and arr.shape[-1] not in (1, 3):  # channels first
        arr = np.transpose(arr, (1, 2, 0))
    if arr.ndim == 3 and arr.shape[-1] == 1:
        arr = np.repeat(arr, 3, axis=-1)
    if arr.ndim != 3 or arr.shape[-1] != 3:
        raise ValueError(f"Unsupported image shape after reading: {arr.shape}")
    # Normalize
    if arr.max() > 255 or arr.min() < 0:
        arr = 255.0 * (arr - arr.min()) / (arr.max() - arr.min() + 1e-8)
    return arr.astype(np.float32)

def _read_mask_bytes(mask_bytes: bytes, filename: Optional[str] = None) -> np.ndarray:
    data = np.frombuffer(mask_bytes, np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
    if img is not None:
        if img.ndim == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return img.astype(np.int64)
    suffix = ".mha"
    ext = _ext_from_filename(filename)
    if ext in META_IMG_EXTS:
        suffix = ext
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(mask_bytes)
        tmp.flush()
        tmp_path = tmp.name
    try:
        arr = sitk.GetArrayFromImage(sitk.ReadImage(tmp_path)).astype(np.int64)
    finally:
        try: os.remove(tmp_path)
        except OSError: pass
    if arr.ndim == 3:
        arr = arr[arr.shape[0] // 2]
    return arr

# ---------------- Preprocess / metrics ----------------
def _preprocess_image(img_hwc: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
    img = cv2.resize(img_hwc, (size, size), interpolation=cv2.INTER_LINEAR)
    img = (img / 255.0).astype(np.float32)
    return torch.from_numpy(img).permute(2, 0, 1).unsqueeze(0)

def _preprocess_mask(mask_hw: np.ndarray, size: int = IMG_SIZE) -> torch.Tensor:
    m = cv2.resize(mask_hw.astype(np.int64), (size, size), interpolation=cv2.INTER_NEAREST)
    return torch.from_numpy(m).unsqueeze(0)

def _percentages(pred_mask_hw: torch.Tensor) -> dict:
    arr = pred_mask_hw.cpu().numpy()
    total = arr.size
    return {CLASS_MAP[c]: float((arr == c).sum() * 100.0 / total) for c in sorted(CLASS_MAP.keys())}

def _classes_present(pred_mask_hw: torch.Tensor) -> list:
    present = np.unique(pred_mask_hw.cpu().numpy()).tolist()
    return [CLASS_MAP[c] for c in present if c in CLASS_MAP]

def _risk_from_percentages(p: dict) -> Tuple[str, str]:
    fh = p.get("Fetal Head", 0.0)
    ps = p.get("Pubic Symphysis", 0.0)
    if fh > 30.0 or ps < 0.5:
        return "High Risk", "Extensive fetal head descent or poorly detected pubic symphysis."
    elif fh > 10.0:
        return "Moderate Risk", "Significant fetal head descent."
    elif fh > 0.1 and ps > 0.5:
        return "Low Risk", "Fetal head present but not yet deeply descended."
    else:
        return "Uncertain", "Very little or no fetal head/symphysis detected."

# ---------------- Compose PNG ----------------
def _compose_triptych_bytes(image_tensor: torch.Tensor,
                            pred_mask: torch.Tensor,
                            true_mask: Optional[torch.Tensor]) -> bytes:
    img = image_tensor.squeeze(0).cpu().numpy().transpose(1, 2, 0)
    img_show = (img * 255.0).clip(0, 255).astype(np.uint8)
    pred = pred_mask.squeeze(0).cpu().numpy().astype(np.uint8)
    cols = 3 if true_mask is not None else 2

    fig = plt.figure(figsize=(5 * cols, 5))
    ax1 = plt.subplot(1, cols, 1)
    ax1.imshow(img_show)
    ax1.set_title("Input Image")
    ax1.axis("off")

    ax2 = plt.subplot(1, cols, 2)
    ax2.imshow(pred, cmap="jet", vmin=0, vmax=len(CLASS_MAP) - 1)
    ax2.set_title("Predicted Mask")
    ax2.axis("off")

    if true_mask is not None:
        gt = true_mask.squeeze(0).cpu().numpy().astype(np.uint8)
        ax3 = plt.subplot(1, cols, 3)
        ax3.imshow(gt, cmap="jet", vmin=0, vmax=len(CLASS_MAP) - 1)
        ax3.set_title("Ground Truth Mask")
        ax3.axis("off")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.read()

# ---------------- Endpoint ----------------
@app.post("/predict", responses={200: {"content": {"image/png": {}}}})
async def predict_both(
    image: UploadFile = File(..., description="Ultrasound image (.png/.jpg/.mha/.mhd)"),
    mask: Optional[UploadFile] = File(None, description="Optional GT mask (.png/.mha/.mhd)"),
) -> Response:
    try:
        # Read inputs
        img_bytes = await image.read()
        img = _read_image_bytes(img_bytes, image.filename)
        img_t = _preprocess_image(img, IMG_SIZE)

        true_mask_t = None
        if mask is not None:
            m_bytes = await mask.read()
            m = _read_mask_bytes(m_bytes, mask.filename)
            true_mask_t = _preprocess_mask(m, IMG_SIZE)

        # Inference
        model = get_model()
        with torch.inference_mode():
            out = model(img_t.to(_device))
            if isinstance(out, dict) and "out" in out:
                out = out["out"]
            pred = torch.argmax(out, dim=1)

        # Metrics
        pct = _percentages(pred)
        present = _classes_present(pred)
        risk_level, reason = _risk_from_percentages(pct)

        # PNG
        png_bytes = _compose_triptych_bytes(img_t.cpu(), pred.cpu(), true_mask_t.cpu() if true_mask_t is not None else None)

        # Set headers
        headers = {
            "X-Classes-Present": ", ".join(present),
            "X-Background-%": f"{pct['Background']:.2f}%",
            "X-Pubic-Symphysis-%": f"{pct['Pubic Symphysis']:.2f}%",
            "X-Fetal-Head-%": f"{pct['Fetal Head']:.2f}%",
            "X-Risk-Level": risk_level,
            "X-Reason": reason,
        }

        return Response(content=png_bytes, media_type="image/png", headers=headers)

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
