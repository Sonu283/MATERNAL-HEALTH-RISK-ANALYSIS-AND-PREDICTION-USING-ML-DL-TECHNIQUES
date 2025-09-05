
# import torch
# import torch.nn as nn
# from torchvision import models, transforms
# from fastapi import FastAPI, UploadFile, File, HTTPException
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from PIL import Image
# import numpy as np
# import cv2
# import io
# import base64

# # =============================
# # 1. Device
# # =============================
# device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# # =============================
# # 2. Model Definition
# # =============================
# model = models.resnet18(pretrained=False)
# model.conv1 = nn.Conv2d(1, 64, kernel_size=7, stride=2, padding=3, bias=False)
# model.fc = nn.Linear(model.fc.in_features, 4)
# model = model.to(device)

# # Load trained weights
# model.load_state_dict(torch.load("models/JNU-IFM_resnet18_model.pth", map_location=device))
# model.eval()

# # =============================
# # 3. Class Mapping & Colors
# # =============================
# class_mapping = {0:"None",1:"OnlySP",2:"OnlyHead",3:"SP+Head"}
# friendly_names = {
#     "None": "No Clear Structure",
#     "OnlySP": "Only Pubic Symphysis",
#     "OnlyHead": "Only Fetal Head",
#     "SP+Head": "Both Structures Visible"
# }
# class_colors = {
#     "None": (128,128,128),
#     "OnlySP": (0,255,0),
#     "OnlyHead": (0,0,255),
#     "SP+Head": (255,0,0)
# }

# # =============================
# # 4. Grad-CAM
# # =============================
# class GradCAM:
#     def __init__(self, model, target_layer):
#         self.model = model
#         self.model.eval()
#         self.target_layer = target_layer
#         self.gradients = None
#         self.activations = None
#         self.hook()

#     def hook(self):
#         def forward_hook(module, input, output):
#             self.activations = output.detach()
#         def backward_hook(module, grad_in, grad_out):
#             self.gradients = grad_out[0].detach()
#         self.target_layer.register_forward_hook(forward_hook)
#         self.target_layer.register_backward_hook(backward_hook)

#     def generate_cam(self, input_image, target_class):
#         input_image = input_image.unsqueeze(0)
#         output = self.model(input_image)
#         self.model.zero_grad()
#         one_hot = torch.zeros_like(output)
#         one_hot[0][target_class] = 1
#         output.backward(gradient=one_hot)
#         weights = self.gradients.mean(dim=(2,3), keepdim=True)
#         cam = (weights * self.activations).sum(dim=1, keepdim=True)
#         cam = torch.relu(cam)
#         cam = cam.squeeze().cpu().numpy()
#         cam = cv2.resize(cam, (224,224))
#         cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
#         return cam

# # Pick last conv layer for GradCAM
# target_layer = model.layer4[1].conv2
# grad_cam = GradCAM(model, target_layer)

# # =============================
# # 5. FastAPI Setup
# # =============================
# app = FastAPI(title="JNU-IFM Classification API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Transform
# transform_pred = transforms.Compose([
#     transforms.Resize((224,224)),
#     transforms.ToTensor(),
#     transforms.Normalize([0.5],[0.5])
# ])

# # =============================
# # 6. Prediction Endpoint
# # =============================
# @app.post("/JNUIFM-predict")
# async def predict(file: UploadFile = File(...)):
#     try:
#         img = Image.open(io.BytesIO(await file.read())).convert("L")
#     except:
#         raise HTTPException(status_code=400, detail="Invalid image file")

#     input_tensor = transform_pred(img).to(device)

#     # Prediction
#     with torch.no_grad():
#         outputs = model(input_tensor.unsqueeze(0))
#         pred_class_idx = outputs.argmax(1).item()
#     pred_class = class_mapping[pred_class_idx]

#     # Generate Grad-CAM heatmap
#     cam = grad_cam.generate_cam(input_tensor, pred_class_idx)
#     cam_uint8 = np.uint8(255 * cam)
#     heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
#     heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)

#     # Overlay heatmap on original image
#     img_rgb = np.array(img.resize((224,224)).convert("RGB"))
#     overlay = cv2.addWeighted(img_rgb, 0.6, heatmap, 0.4, 0)

#     # Encode overlay to base64
#     _, img_encoded = cv2.imencode('.png', cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
#     img_bytes = img_encoded.tobytes()
#     img_base64 = base64.b64encode(img_bytes).decode("utf-8")

#     # Return JSON response
#     result = {
#         "prediction": {
#             "class_id": pred_class_idx,
#             "class_name": pred_class,
#             "friendly_name": friendly_names[pred_class]
#         },
#         "overlay_image": img_base64  # base64 string of Grad-CAM overlay
#     }
#     return JSONResponse(content=result)




# import io
# import cv2
# import base64
# import torch
# import numpy as np
# import torch.nn as nn
# from PIL import Image
# from typing import Dict
# from torchvision import models, transforms
# from fastapi import FastAPI, File, UploadFile
# from fastapi.responses import JSONResponse

# app = FastAPI(title="Ultrasound Quality + GradCAM API")

# # ----------------------------
# # Class mapping and colors
# # ----------------------------
# class_mapping = {0: "None", 1: "OnlySP", 2: "OnlyHead", 3: "SP+Head"}
# friendly_names = {
#     "None": "No Clear Structure",
#     "OnlySP": "Only Pubic Symphysis",
#     "OnlyHead": "Only Fetal Head",
#     "SP+Head": "Both Structures Visible"
# }
# class_colors = {
#     "None": (128, 128, 128),
#     "OnlySP": (0, 255, 0),
#     "OnlyHead": (0, 0, 255),
#     "SP+Head": (255, 0, 0)
# }

# # ----------------------------
# # Device and model
# # ----------------------------
# device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# model = models.resnet18(weights=None)
# model.conv1 = nn.Conv2d(1, 64, kernel_size=7, stride=2, padding=3, bias=False)
# model.fc = nn.Linear(model.fc.in_features, 4)
# model.load_state_dict(torch.load("models/JNU-IFM_resnet18_model.pth", map_location=device))
# model.eval().to(device)

# # ----------------------------
# # Grad-CAM
# # ----------------------------
# class GradCAM:
#     def __init__(self, model, target_layer):
#         self.model = model
#         self.target_layer = target_layer
#         self.gradients = None
#         self.activations = None
#         self._register_hooks()

#     def _register_hooks(self):
#         def fwd_hook(module, inp, out):
#             self.activations = out.detach()

#         def bwd_hook(module, grad_in, grad_out):
#             # grad_out is a tuple -> take first element
#             self.gradients = grad_out[0].detach()

#         self.target_layer.register_forward_hook(fwd_hook)
#         # safer than register_backward_hook
#         self.target_layer.register_full_backward_hook(bwd_hook)

#     def __call__(self, input_tensor, target_index):
#         out = self.model(input_tensor)
#         self.model.zero_grad()
#         one_hot = torch.zeros_like(out)
#         one_hot[0, target_index] = 1.0
#         out.backward(gradient=one_hot, retain_graph=True)

#         weights = self.gradients.mean(dim=(2, 3), keepdim=True)
#         cam = (weights * self.activations).sum(dim=1, keepdim=True)
#         cam = torch.relu(cam)[0, 0].cpu().numpy()
#         cam = cv2.resize(cam, (224, 224))
#         cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
#         return cam

# _last_block = list(model.layer4.children())[-1]
# target_layer = _last_block.conv2
# grad_cam = GradCAM(model, target_layer)

# # ----------------------------
# # Preprocess
# # ----------------------------
# transform_pred = transforms.Compose([
#     transforms.Resize((224, 224)),
#     transforms.ToTensor(),
#     transforms.Normalize([0.5], [0.5])
# ])

# def _overlay_with_contours(img_gray_pil: Image.Image, cam: np.ndarray, pred_key: str) -> np.ndarray:
#     img_rgb = np.array(img_gray_pil.resize((224, 224)).convert("RGB"))
#     cam_uint8 = (cam * 255).astype(np.uint8)
#     heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
#     heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
#     overlay = cv2.addWeighted(img_rgb, 0.6, heatmap, 0.4, 0)

#     # contours from CAM threshold
#     thresh = (cam > 0.5).astype(np.uint8) * 255
#     contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     color = class_colors[pred_key]
#     for cnt in contours:
#         if cv2.contourArea(cnt) > 10:
#             cv2.drawContours(overlay, [cnt], -1, color, 2)

#     title = f"Predicted: {friendly_names[pred_key]}"
#     cv2.putText(overlay, title, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
#     return overlay

# def _png_base64(rgb: np.ndarray) -> str:
#     ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
#     if not ok:
#         raise RuntimeError("PNG encode failed")
#     return base64.b64encode(buf.tobytes()).decode("utf-8")

# # ----------------------------
# # Endpoint
# # ----------------------------
# @app.post("/predict")
# async def predict(file: UploadFile = File(...)) -> Dict:
#     content = await file.read()
#     pil = Image.open(io.BytesIO(content)).convert("L")

#     # Preprocess and predict
#     inp = transform_pred(pil).unsqueeze(0).to(device)
#     with torch.no_grad():
#         logits = model(inp)
#         pred_idx = int(torch.argmax(logits, dim=1).item())
#     pred_key = class_mapping[pred_idx]
#     pred_label = friendly_names[pred_key]

#     # Grad‑CAM + visualization
#     cam = grad_cam(inp, pred_idx)
#     overlay = _overlay_with_contours(pil, cam, pred_key)
#     image_b64 = _png_base64(overlay)

#     return JSONResponse({
#         "pred_index": pred_idx,
#         "pred_key": pred_key,
#         "pred_label": pred_label,
#         "image_png_base64": image_b64
#     })





import io
import cv2
import torch
import numpy as np
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import StreamingResponse

app = FastAPI(title="Ultrasound Quality + GradCAM API")

# ----------------------------
# Class mapping and colors
# ----------------------------
class_mapping = {0: "None", 1: "OnlySP", 2: "OnlyHead", 3: "SP+Head"}
friendly_names = {
    "None": "No Clear Structure",
    "OnlySP": "Only Pubic Symphysis",
    "OnlyHead": "Only Fetal Head",
    "SP+Head": "Both Structures Visible"
}
class_colors = {
    "None": (128, 128, 128),
    "OnlySP": (0, 255, 0),
    "OnlyHead": (0, 0, 255),
    "SP+Head": (255, 0, 0)
}

# ----------------------------
# Device and model
# ----------------------------
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = models.resnet18(weights=None)
model.conv1 = nn.Conv2d(1, 64, kernel_size=7, stride=2, padding=3, bias=False)
model.fc = nn.Linear(model.fc.in_features, 4)

# Load trained weights
model.load_state_dict(torch.load("models/JNU-IFM_resnet18_model.pth", map_location=device))
model.eval().to(device)

# ----------------------------
# Grad-CAM
# ----------------------------
class GradCAM:
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        self._register_hooks()

    def _register_hooks(self):
        def fwd_hook(module, inp, out):
            self.activations = out.detach()

        def bwd_hook(module, grad_in, grad_out):
            # grad_out is a tuple
            self.gradients = grad_out[0].detach()

        self.target_layer.register_forward_hook(fwd_hook)
        self.target_layer.register_full_backward_hook(bwd_hook)

    def __call__(self, input_tensor, target_index):
        out = self.model(input_tensor)
        self.model.zero_grad()
        one_hot = torch.zeros_like(out)
        one_hot[0, target_index] = 1.0
        out.backward(gradient=one_hot, retain_graph=True)

        weights = self.gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = torch.relu(cam)[0, 0].cpu().numpy()
        cam = cv2.resize(cam, (224, 224))
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        return cam

_last_block = list(model.layer4.children())[-1]
target_layer = _last_block.conv2
grad_cam = GradCAM(model, target_layer)

# ----------------------------
# Preprocess
# ----------------------------
transform_pred = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.5], [0.5])
])

def _overlay_with_contours(img_gray_pil: Image.Image, cam: np.ndarray, pred_key: str) -> np.ndarray:
    img_rgb = np.array(img_gray_pil.resize((224, 224)).convert("RGB"))
    cam_uint8 = (cam * 255).astype(np.uint8)
    heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    overlay = cv2.addWeighted(img_rgb, 0.6, heatmap, 0.4, 0)

    thresh = (cam > 0.5).astype(np.uint8) * 255
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    color = class_colors[pred_key]
    for cnt in contours:
        if cv2.contourArea(cnt) > 10:
            cv2.drawContours(overlay, [cnt], -1, color, 2)

    title = f"Predicted: {friendly_names[pred_key]}"
    cv2.putText(overlay, title, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
    return overlay

# ----------------------------
# API Endpoint - returns PNG directly
# ----------------------------
@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    content = await file.read()
    pil = Image.open(io.BytesIO(content)).convert("L")

    inp = transform_pred(pil).unsqueeze(0).to(device)
    with torch.no_grad():
        logits = model(inp)
        pred_idx = int(torch.argmax(logits, dim=1).item())
    pred_key = class_mapping[pred_idx]
    pred_label = friendly_names[pred_key]

    cam = grad_cam(inp, pred_idx)
    overlay = _overlay_with_contours(pil, cam, pred_key)

    # Encode to PNG
    _, png_bytes = cv2.imencode(".png", cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
    buf = io.BytesIO(png_bytes.tobytes())

    headers = {
        "X-Pred-Index": str(pred_idx),
        "X-Pred-Key": pred_key,
        "X-Pred-Label": pred_label
    }
    return StreamingResponse(buf, media_type="image/png", headers=headers)
