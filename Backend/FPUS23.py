

# import io
# import torch
# import torch.nn as nn
# from torchvision import models, transforms
# from fastapi import FastAPI, UploadFile, File, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import JSONResponse
# import numpy as np
# import cv2
# from PIL import Image
# import base64

# # =========================
# # Config
# # =========================
# IMG_SIZE = 224
# device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# MODEL_PATH = "models/fpus23-model_resnet.pth"   # <-- adjust path to your .pth file

# # =========================
# # FastAPI App
# # =========================
# app = FastAPI()

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # =========================
# # Preprocessing
# # =========================
# transform = transforms.Compose([
#     transforms.Resize((IMG_SIZE, IMG_SIZE)),
#     transforms.ToTensor(),
#     transforms.Normalize([0.485, 0.456, 0.406],
#                          [0.229, 0.224, 0.225])
# ])

# # =========================
# # Utility Functions
# # =========================
# def image_to_base64(img: np.ndarray) -> str:
#     """Convert numpy image (RGB) to base64 string."""
#     _, buffer = cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
#     return base64.b64encode(buffer).decode("utf-8")


# def blend_with_mask(base_img_uint8, overlay_color_bgr_uint8, mask_bool, alpha=0.4):
#     """Blend colored mask with base image."""
#     base = base_img_uint8.astype(np.float32)
#     color = np.array(overlay_color_bgr_uint8, dtype=np.float32).reshape(1, 1, 3)
#     mask3 = np.stack([mask_bool] * 3, axis=-1)
#     blended = np.where(mask3, base * (1.0 - alpha) + color * alpha, base)
#     blended = np.clip(blended, 0, 255).astype(np.uint8)
#     return blended


# # =========================
# # Grad-CAM + Visual Overlay
# # =========================
# def gradcam_overlay(img: Image.Image, model, class_names,
#                     struct_thresh=0.5, orient_thresh=0.5):
#     model.eval()
#     img_t = transform(img).unsqueeze(0).to(device)

#     # Hook to capture activations
#     activations = {}
#     def hook_fn(m, i, o): activations['value'] = o
#     layer = dict([*model.named_modules()])["layer4"]
#     handle = layer.register_forward_hook(hook_fn)

#     outputs = model(img_t)
#     handle.remove()

#     pred_class = outputs.argmax().item()
#     pred_label = class_names[pred_class]
#     pred_prob = torch.softmax(outputs, dim=1)[0, pred_class].item()

#     # Backward for Grad-CAM
#     model.zero_grad()
#     outputs[0, pred_class].backward()

#     fmap = activations['value'][0].detach().cpu().numpy()  # (C,H,W)
#     cam = np.mean(fmap, axis=0)
#     cam = np.maximum(cam, 0)
#     cam = cv2.resize(cam, (IMG_SIZE, IMG_SIZE))
#     cam = cam / cam.max() if cam.max() > 0 else np.zeros_like(cam, dtype=np.float32)

#     # Base image (BGR for OpenCV)
#     img_cv = np.array(img.resize((IMG_SIZE, IMG_SIZE)))[:, :, ::-1].astype(np.uint8)
#     overlay_img = img_cv.copy()

#     # Structure mask (green)
#     struct_mask = cam > struct_thresh
#     overlay_img = blend_with_mask(overlay_img, (0, 255, 0), struct_mask, 0.4)

#     # Orientation mask (red)
#     orient_mask = cam > orient_thresh
#     overlay_img = blend_with_mask(overlay_img, (0, 0, 255), orient_mask, 0.4)

#     # Draw contours
#     struct_cnts, _ = cv2.findContours(struct_mask.astype(np.uint8),
#                                       cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     for c in struct_cnts:
#         cv2.drawContours(overlay_img, [c], -1, (0, 180, 0), 2)

#     orient_cnts, _ = cv2.findContours(orient_mask.astype(np.uint8),
#                                       cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     for c in orient_cnts:
#         cv2.drawContours(overlay_img, [c], -1, (0, 0, 180), 2)

#     # Orientation arrow
#     if orient_mask.any():
#         ys, xs = np.where(orient_mask)
#         cx, cy = int(xs.mean()), int(ys.mean())
#         gx, gy = np.gradient(cam, axis=1), np.gradient(cam, axis=0)
#         dx, dy = gx[cy, cx], gy[cy, cx]
#         if abs(dx) + abs(dy) < 1e-6:
#             dx, dy = 1.0, -0.5
#         length = 40
#         x2, y2 = int(cx + length * dx), int(cy + length * dy)
#         cv2.arrowedLine(overlay_img, (cx, cy), (x2, y2),
#                         (0, 0, 255), 3, tipLength=0.3)

#     # Convert back to RGB for API response
#     orig_rgb = img_cv[:, :, ::-1]
#     overlay_rgb = overlay_img[:, :, ::-1]

#     return pred_class, pred_label, pred_prob, orig_rgb, overlay_rgb


# # =========================
# # Load Saved Model
# # =========================
# def load_model(model_path, device):
#     checkpoint = torch.load(model_path, map_location=device)
#     class_names = checkpoint.get("class_names", None)

#     model = models.resnet18(pretrained=False)
#     model.fc = nn.Linear(model.fc.in_features, len(class_names))
#     model.load_state_dict(checkpoint["model_state_dict"])
#     model.to(device)
#     model.eval()
#     return model, class_names


# model, class_names = load_model(MODEL_PATH, device)


# # =========================
# # API Endpoint
# # =========================
# @app.post("/FPUS23-predict")
# async def predict(file: UploadFile = File(...)):
#     try:
#         contents = await file.read()
#         img = Image.open(io.BytesIO(contents)).convert("RGB")

#         pred_class, pred_label, pred_prob, orig, overlay = gradcam_overlay(
#             img, model, class_names
#         )

#         return JSONResponse({
#             "prediction": pred_label,
#             "probability": round(pred_prob, 4),
#             "original_image": image_to_base64(orig),
#             "gradcam_image": image_to_base64(overlay)
#         })

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))



# import io
# import os
# from typing import Tuple, List

# import numpy as np
# import cv2
# from PIL import Image

# import torch
# import torch.nn as nn
# from torchvision import transforms, models

# from fastapi import FastAPI, UploadFile, File, HTTPException, Query
# from fastapi.responses import JSONResponse, Response

# # =========================
# # Config
# # =========================
# IMG_SIZE = 224
# DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# CHECKPOINT_PATH = os.environ.get("FPUS23_CHECKPOINT", "models/fpus23-model_resnet.pth")
# STRUCT_THRESH_DEFAULT = 0.4
# ORIENT_THRESH_DEFAULT = 0.6

# # =========================
# # Transforms (match training)
# # =========================
# transform = transforms.Compose([
#     transforms.Resize((IMG_SIZE, IMG_SIZE)),
#     transforms.ToTensor(),
#     transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
# ])

# # =========================
# # Utilities
# # =========================
# def blend_with_mask(base_img_uint8: np.ndarray,
#                     overlay_color_bgr_uint8: Tuple[int, int, int],
#                     mask_bool: np.ndarray,
#                     alpha: float = 0.4) -> np.ndarray:
#     """Blend a solid BGR color onto the base image wherever mask is True."""
#     base = np.asarray(base_img_uint8)
#     if base.ndim == 2:
#         base = cv2.cvtColor(base, cv2.COLOR_GRAY2BGR)
#     if base.ndim != 3 or base.shape[2] not in (3, 4):
#         raise ValueError(f"Expected base image with 2D or 3/4 channels, got shape {base.shape}")
#     if base.shape[2] == 4:  # RGBA -> RGB/BGR (drop alpha)
#         base = base[:, :, :3]

#     # Ensure mask is 2D boolean (H, W)
#     mask = np.asarray(mask_bool).astype(bool)
#     if mask.ndim > 2:
#         mask = mask.squeeze()
#     if mask.ndim > 2:
#         mask = mask.any(axis=-1)
#     if mask.shape[:2] != base.shape[:2]:
#         mask = cv2.resize(mask.astype(np.uint8),
#                           (base.shape[1], base.shape[0]),
#                           interpolation=cv2.INTER_NEAREST).astype(bool)

#     base = base.astype(np.float32)
#     color = np.array(overlay_color_bgr_uint8, dtype=np.float32).reshape(1, 1, 3)

#     mask3 = np.repeat(mask[:, :, None], 3, axis=2)
#     blended = np.where(mask3, base * (1.0 - alpha) + color * alpha, base)

#     return np.clip(blended, 0, 255).astype(np.uint8)

# def _get_named_layer(model: nn.Module, name: str) -> nn.Module:
#     modules = dict(model.named_modules())
#     if name not in modules:
#         sample = list(modules.keys())[:25]
#         raise ValueError(f"Target layer '{name}' not found. Sample keys: {sample}")
#     return modules[name]

# # =========================
# # Strict checkpoint-driven load
# # =========================
# def load_from_checkpoint_exact(path: str):
#     if not os.path.exists(path):
#         raise FileNotFoundError(f"Checkpoint not found at '{path}'")
#     ckpt = torch.load(path, map_location=DEVICE)
#     if "model_state_dict" not in ckpt:
#         raise RuntimeError("Checkpoint missing 'model_state_dict'.")
#     if "class_names" not in ckpt:
#         raise RuntimeError("Checkpoint missing 'class_names'; re-save with class_names included.")

#     class_names: List[str] = list(ckpt["class_names"])
#     num_classes = len(class_names)

#     model = models.resnet18(pretrained=False)
#     num_ftrs = model.fc.in_features
#     model.fc = nn.Linear(num_ftrs, num_classes)
#     model.to(DEVICE)
#     model.load_state_dict(ckpt["model_state_dict"])
#     model.eval()
#     return model, class_names

# # =========================
# # Grad-CAM-ish overlay (avg activation map)
# # =========================
# def make_gradcam_overlay(
#     img_pil: Image.Image,
#     model: torch.nn.Module,
#     class_names: List[str],
#     target_layer_name: str = "layer4",
#     struct_thresh: float = 0.4,
#     orient_thresh: float = 0.6,
# ):
#     # Force RGB (drop alpha)
#     img_pil = img_pil.convert("RGB")
#     img_t = transform(img_pil).unsqueeze(0).to(DEVICE)

#     # Validate target layer and capture activations
#     layer = _get_named_layer(model, target_layer_name)
#     activations = {"value": None}

#     def hook_fn(_m, _i, o):
#         if not torch.is_tensor(o):
#             raise TypeError(f"Hook output from '{target_layer_name}' is not a Tensor (got {type(o)})")
#         activations["value"] = o

#     handle = layer.register_forward_hook(hook_fn)
#     with torch.inference_mode():
#         outputs = model(img_t)
#     handle.remove()

#     if activations["value"] is None:
#         raise RuntimeError(f"No activations captured from '{target_layer_name}'. Check the layer name.")

#     # Check model output shape
#     if outputs.ndim != 2 or outputs.shape != (1, len(class_names)):
#         raise RuntimeError(
#             f"Unexpected model output shape {tuple(outputs.shape)}; expected (1, {len(class_names)})."
#         )

#     # Prediction
#     probs = torch.softmax(outputs, dim=1)
#     pred_idx = int(torch.argmax(probs, dim=1).item())
#     pred_label = class_names[pred_idx]
#     pred_prob = float(probs[0, pred_idx].item())

#     # Activation fmap: (B, C, H, W) -> (C, H, W)
#     fmap = activations["value"]
#     if fmap.ndim != 4:
#         raise RuntimeError(f"Activation shape {tuple(fmap.shape)} invalid; expected (B, C, H, W).")
#     fmap = fmap[0].detach().cpu().numpy()  # (C, H, W)
#     if fmap.ndim != 3 or fmap.size == 0:
#         raise RuntimeError(f"Activation fmap invalid: {tuple(fmap.shape)}.")

#     # Simple CAM: channel-wise mean, ReLU, normalize
#     cam = np.maximum(np.mean(fmap, axis=0), 0)  # (H, W)
#     if cam.ndim != 2:
#         raise RuntimeError(f"CAM shape invalid: {tuple(cam.shape)}.")
#     cam = cv2.resize(cam, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
#     cam = cam / cam.max() if cam.max() > 0 else np.zeros((IMG_SIZE, IMG_SIZE), dtype=np.float32)

#     # Base image for drawing (BGR, 3-ch)
#     img_resized = img_pil.resize((IMG_SIZE, IMG_SIZE))
#     img_cv = np.array(img_resized)[:, :, ::-1].astype(np.uint8)  # RGB -> BGR
#     if img_cv.ndim != 3 or img_cv.shape[2] < 3:
#         raise RuntimeError(f"Input image array has invalid shape {tuple(img_cv.shape)}.")
#     img_cv = img_cv[:, :, :3]
#     overlay_img = img_cv.copy()

#     # Masks and overlays
#     struct_mask = cam > struct_thresh
#     orient_mask = cam > orient_thresh
#     overlay_img = blend_with_mask(overlay_img, (0, 255, 0), struct_mask, 0.4)   # green
#     overlay_img = blend_with_mask(overlay_img, (0, 0, 255), orient_mask, 0.4)   # red

#     # Orientation arrow from gradient of CAM at the mean high-activation location
#     if orient_mask.any():
#         ys, xs = np.where(orient_mask)
#         cx, cy = int(xs.mean()), int(ys.mean())
#         gx = np.gradient(cam, axis=1)
#         gy = np.gradient(cam, axis=0)
#         dx, dy = float(gx[cy, cx]), float(gy[cy, cx])
#         # Fallback direction if gradient is near-zero
#         if abs(dx) + abs(dy) < 1e-6:
#             dx, dy = 1.0, -0.5
#         length = 40
#         x2, y2 = int(cx + length * dx), int(cy + length * dy)
#         cv2.arrowedLine(overlay_img, (cx, cy), (x2, y2), (0, 0, 255), 3, tipLength=0.3)

#     # Contours
#     struct_cnts = cv2.findContours(struct_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     struct_cnts = struct_cnts[0] if len(struct_cnts) == 2 else struct_cnts[1]
#     for c in struct_cnts:
#         cv2.drawContours(overlay_img, [c], -1, (0, 180, 0), 2)
#     orient_cnts = cv2.findContours(orient_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     orient_cnts = orient_cnts[0] if len(orient_cnts) == 2 else orient_cnts[1]
#     for c in orient_cnts:
#         cv2.drawContours(overlay_img, [c], -1, (0, 0, 180), 2)

#     overlay_rgb = overlay_img[:, :, ::-1]  # BGR -> RGB for return
#     return pred_label, pred_prob, overlay_rgb

# # =========================
# # FastAPI app
# # =========================
# app = FastAPI(title="FPUS23 Plane Classifier with Grad-CAM")

# # Load strictly from checkpoint (prevents class-count mismatch)
# try:
#     model, class_names = load_from_checkpoint_exact(CHECKPOINT_PATH)
# except Exception as e:
#     # Raise on startup so /health also reflects a failure to load
#     raise RuntimeError(f"Failed to load model from '{CHECKPOINT_PATH}': {e}")

# @app.get("/health")
# def health():
#     return {
#         "status": "ok",
#         "classes": class_names,
#         "num_classes": len(class_names),
#         "device": str(DEVICE),
#         "checkpoint": CHECKPOINT_PATH,
#     }

# @app.post(
#     "/predict",
#     responses={200: {"content": {"image/png": {}}}},  # document PNG in OpenAPI
# )
# async def predict(
#     file: UploadFile = File(...),
#     return_image: bool = Query(True, description="Return PNG overlay if true, else JSON"),
#     struct_thresh: float = Query(STRUCT_THRESH_DEFAULT, ge=0.0, le=1.0),
#     orient_thresh: float = Query(ORIENT_THRESH_DEFAULT, ge=0.0, le=1.0),
# ):
#     # Load input image
#     try:
#         data = await file.read()
#         img = Image.open(io.BytesIO(data)).convert("RGB")
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"Invalid image: {e}")

#     # Compute overlay + prediction
#     try:
#         label, prob, overlay_rgb = make_gradcam_overlay(
#             img, model, class_names,
#             target_layer_name="layer4",
#             struct_thresh=struct_thresh,
#             orient_thresh=orient_thresh,
#         )
#     except ValueError as e:
#         raise HTTPException(status_code=400, detail=str(e))
#     except (TypeError, RuntimeError) as e:
#         raise HTTPException(status_code=400, detail=str(e))
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")

#     if not return_image:
#         return JSONResponse({"predicted_class": label, "probability": prob})

#     # Encode PNG (expects BGR input)
#     bgr = overlay_rgb[:, :, ::-1]
#     ok, png = cv2.imencode(".png", bgr)
#     if not ok:
#         raise HTTPException(status_code=500, detail="Failed to encode overlay image")
#     headers = {"X-Predicted-Class": label, "X-Probability": f"{prob:.6f}"}
#     return Response(content=png.tobytes(), media_type="image/png", headers=headers)






import io
import os
from typing import Tuple, List

import numpy as np
import cv2
from PIL import Image

import torch
import torch.nn as nn
from torchvision import transforms, models

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse, Response

# =========================
# Config
# =========================
IMG_SIZE = 224
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
CHECKPOINT_PATH = os.environ.get("FPUS23_CHECKPOINT", "models/fpus23-model_resnet.pth")
STRUCT_THRESH_DEFAULT = 0.4
ORIENT_THRESH_DEFAULT = 0.6

# =========================
# Transforms (match training)
# =========================
transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])

# =========================
# Utilities
# =========================
def blend_with_mask(base_img_uint8: np.ndarray,
                    overlay_color_bgr_uint8: Tuple[int, int, int],
                    mask_bool: np.ndarray,
                    alpha: float = 0.4) -> np.ndarray:
    """Blend a solid BGR color onto the base image wherever mask is True."""
    base = np.asarray(base_img_uint8)
    if base.ndim == 2:
        base = cv2.cvtColor(base, cv2.COLOR_GRAY2BGR)
    if base.ndim != 3 or base.shape[2] not in (3, 4):
        raise ValueError(f"Expected base image with 2D or 3/4 channels, got shape {base.shape}")
    if base.shape[2] == 4:  # RGBA -> RGB/BGR (drop alpha)
        base = base[:, :, :3]

    # Ensure mask is 2D boolean (H, W)
    mask = np.asarray(mask_bool).astype(bool)
    if mask.ndim > 2:
        mask = mask.squeeze()
    if mask.ndim > 2:
        mask = mask.any(axis=-1)
    if mask.shape[:2] != base.shape[:2]:
        mask = cv2.resize(mask.astype(np.uint8),
                          (base.shape[1], base.shape[0]),
                          interpolation=cv2.INTER_NEAREST).astype(bool)

    base = base.astype(np.float32)
    color = np.array(overlay_color_bgr_uint8, dtype=np.float32).reshape(1, 1, 3)

    mask3 = np.repeat(mask[:, :, None], 3, axis=2)
    blended = np.where(mask3, base * (1.0 - alpha) + color * alpha, base)

    return np.clip(blended, 0, 255).astype(np.uint8)

def _get_named_layer(model: nn.Module, name: str) -> nn.Module:
    modules = dict(model.named_modules())
    if name not in modules:
        sample = list(modules.keys())[:25]
        raise ValueError(f"Target layer '{name}' not found. Sample keys: {sample}")
    return modules[name]

# =========================
# Strict checkpoint-driven load
# =========================
def load_from_checkpoint_exact(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Checkpoint not found at '{path}'")
    ckpt = torch.load(path, map_location=DEVICE)
    if "model_state_dict" not in ckpt:
        raise RuntimeError("Checkpoint missing 'model_state_dict'.")
    if "class_names" not in ckpt:
        raise RuntimeError("Checkpoint missing 'class_names'; re-save with class_names included.")

    class_names: List[str] = list(ckpt["class_names"])
    num_classes = len(class_names)

    model = models.resnet18(pretrained=False)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, num_classes)
    model.to(DEVICE)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model, class_names

# =========================
# Grad-CAM-ish overlay (avg activation map)
# =========================
def make_gradcam_overlay(
    img_pil: Image.Image,
    model: torch.nn.Module,
    class_names: List[str],
    target_layer_name: str = "layer4",
    struct_thresh: float = 0.4,
    orient_thresh: float = 0.6,
):
    # Force RGB (drop alpha)
    img_pil = img_pil.convert("RGB")
    img_t = transform(img_pil).unsqueeze(0).to(DEVICE)

    # Validate target layer and capture activations
    layer = _get_named_layer(model, target_layer_name)
    activations = {"value": None}

    def hook_fn(_m, _i, o):
        if not torch.is_tensor(o):
            raise TypeError(f"Hook output from '{target_layer_name}' is not a Tensor (got {type(o)})")
        activations["value"] = o

    handle = layer.register_forward_hook(hook_fn)
    with torch.inference_mode():
        outputs = model(img_t)
    handle.remove()

    if activations["value"] is None:
        raise RuntimeError(f"No activations captured from '{target_layer_name}'. Check the layer name.")

    # Check model output shape
    if outputs.ndim != 2 or outputs.shape != (1, len(class_names)):
        raise RuntimeError(
            f"Unexpected model output shape {tuple(outputs.shape)}; expected (1, {len(class_names)})."
        )

    # Prediction
    probs = torch.softmax(outputs, dim=1)
    pred_idx = int(torch.argmax(probs, dim=1).item())
    pred_label = class_names[pred_idx]
    pred_prob = float(probs[0, pred_idx].item())

    # Activation fmap: (B, C, H, W) -> (C, H, W)
    fmap = activations["value"]
    if fmap.ndim != 4:
        raise RuntimeError(f"Activation shape {tuple(fmap.shape)} invalid; expected (B, C, H, W).")
    fmap = fmap[0].detach().cpu().numpy()  # (C, H, W)
    if fmap.ndim != 3 or fmap.size == 0:
        raise RuntimeError(f"Activation fmap invalid: {tuple(fmap.shape)}.")

    # Simple CAM: channel-wise mean, ReLU, normalize
    cam = np.maximum(np.mean(fmap, axis=0), 0)  # (H, W)
    if cam.ndim != 2:
        raise RuntimeError(f"CAM shape invalid: {tuple(cam.shape)}.")
    cam = cv2.resize(cam, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
    cam = cam / cam.max() if cam.max() > 0 else np.zeros((IMG_SIZE, IMG_SIZE), dtype=np.float32)

    # Base image for drawing (BGR, 3-ch)
    img_resized = img_pil.resize((IMG_SIZE, IMG_SIZE))
    img_cv = np.array(img_resized)[:, :, ::-1].astype(np.uint8)  # RGB -> BGR
    if img_cv.ndim != 3 or img_cv.shape[2] < 3:
        raise RuntimeError(f"Input image array has invalid shape {tuple(img_cv.shape)}.")
    img_cv = img_cv[:, :, :3]
    overlay_img = img_cv.copy()

    # Masks and overlays
    struct_mask = cam > struct_thresh
    orient_mask = cam > orient_thresh
    overlay_img = blend_with_mask(overlay_img, (0, 255, 0), struct_mask, 0.4)   # green
    overlay_img = blend_with_mask(overlay_img, (0, 0, 255), orient_mask, 0.4)   # red

    # Orientation arrow
    if orient_mask.any():
        ys, xs = np.where(orient_mask)
        cx, cy = int(xs.mean()), int(ys.mean())
        gx = np.gradient(cam, axis=1)
        gy = np.gradient(cam, axis=0)
        dx, dy = float(gx[cy, cx]), float(gy[cy, cx])
        if abs(dx) + abs(dy) < 1e-6:
            dx, dy = 1.0, -0.5
        length = 40
        x2, y2 = int(cx + length * dx), int(cy + length * dy)
        cv2.arrowedLine(overlay_img, (cx, cy), (x2, y2), (0, 0, 255), 3, tipLength=0.3)

    # Contours
    struct_cnts = cv2.findContours(struct_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    struct_cnts = struct_cnts[0] if len(struct_cnts) == 2 else struct_cnts[1]
    for c in struct_cnts:
        cv2.drawContours(overlay_img, [c], -1, (0, 180, 0), 2)
    orient_cnts = cv2.findContours(orient_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    orient_cnts = orient_cnts[0] if len(orient_cnts) == 2 else orient_cnts[1]
    for c in orient_cnts:
        cv2.drawContours(overlay_img, [c], -1, (0, 0, 180), 2)

    overlay_rgb = overlay_img[:, :, ::-1]  # BGR -> RGB for return
    return pred_label, pred_prob, overlay_rgb

# =========================
# FastAPI app
# =========================
app = FastAPI(title="FPUS23 Plane Classifier with Grad-CAM")

# Load strictly from checkpoint
try:
    model, class_names = load_from_checkpoint_exact(CHECKPOINT_PATH)
except Exception as e:
    raise RuntimeError(f"Failed to load model from '{CHECKPOINT_PATH}': {e}")

COLOR_LEGEND = {
    "green": "Structural region (general high-activation area)",
    "red": "Orientation/critical focus region (higher activation)",
}

@app.get("/health")
def health():
    return {
        "status": "ok",
        "classes": class_names,
        "num_classes": len(class_names),
        "device": str(DEVICE),
        "checkpoint": CHECKPOINT_PATH,
        "color_legend": COLOR_LEGEND,
    }

@app.post(
    "/predict",
    responses={200: {"content": {"image/png": {}}}},
)
async def predict(
    file: UploadFile = File(...),
    return_image: bool = Query(True, description="Return PNG overlay if true, else JSON"),
    struct_thresh: float = Query(STRUCT_THRESH_DEFAULT, ge=0.0, le=1.0),
    orient_thresh: float = Query(ORIENT_THRESH_DEFAULT, ge=0.0, le=1.0),
):
    try:
        data = await file.read()
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image: {e}")

    try:
        label, prob, overlay_rgb = make_gradcam_overlay(
            img, model, class_names,
            target_layer_name="layer4",
            struct_thresh=struct_thresh,
            orient_thresh=orient_thresh,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except (TypeError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")

    if not return_image:
        return JSONResponse({
            "predicted_class": label,
            "probability": prob,
            "available_classes": class_names,
            "color_legend": COLOR_LEGEND,
        })

    bgr = overlay_rgb[:, :, ::-1]
    ok, png = cv2.imencode(".png", bgr)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to encode overlay image")

    headers = {
        "X-Predicted-Class": label,
        "X-Probability": f"{prob:.6f}",
        "X-Classes": ",".join(class_names),
        "X-Color-Legend": "green=structure, red=orientation",
    }
    return Response(content=png.tobytes(), media_type="image/png", headers=headers)
