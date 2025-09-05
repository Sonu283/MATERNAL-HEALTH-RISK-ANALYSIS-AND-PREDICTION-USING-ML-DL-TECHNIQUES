
# # main.py
# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware

# # Import your apps
# from PSFHS import app as psfhs_app
# from JNUIFM import app as jnuifm_app
# from FPUS23 import app as fpus23_app
# from UCI import app as maternal_app   # <-- import your api.py app

# # Create super app
# app = FastAPI(title="Maternal Health Multi-Model API")

# # Enable CORS globally
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Mount sub-apps
# app.mount("/psfhs", psfhs_app)
# app.mount("/jnuifm", jnuifm_app)
# app.mount("/fpus23", fpus23_app)
# app.mount("/maternal", maternal_app)  

# # Root route
# @app.get("/")
# def root():
#     return {
#         "status": "ok",
#         "message": "Maternal Health API Hub",
#         "available_endpoints": {
#             "PSFHS": "/psfhs/PSFHS-predict",
#             "JNUIFM": "/jnuifm/JNUIFM-predict",
#             "FPUS23": "/fpus23/FPUS23-predict",
#             "Maternal Health": "/maternal/RISK-predict"   
#         }
#     }



# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware

# # Import the apps from your files
# import PSFHS
# import JNUIFM
# import FPUS23

# app = FastAPI(title="Fetal Ultrasound API", version="1.0.0")

# # Allow CORS if you’ll call from browser / other servers
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # You can restrict this later
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Mount each sub-API under a prefix
# app.mount("/segmentation", PSFHS.app)
# app.mount("/frame-classification", JNUIFM.app)
# app.mount("/plane-classification", FPUS23.app)

# @app.get("/")
# def root():
#     return {
#         "message": "Welcome to the Fetal Ultrasound API 🚀",
#         "endpoints": {
#             "segmentation": "/segmentation/docs",
#             "frame-classification": "/frame-classification/docs",
#             "plane-classification": "/plane-classification/docs",
#         },
#     }


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import the apps from your files
import PSFHS
import JNUIFM
import FPUS23
import UCI

app = FastAPI(title="Fetal Ultrasound & Maternal Health API", version="1.0.0")

# Allow CORS if you’ll call from browser / other servers
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # You can restrict this later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount each sub-API under a prefix
app.mount("/segmentation", PSFHS.app)
app.mount("/frame-classification", JNUIFM.app)
app.mount("/plane-classification", FPUS23.app)
app.mount("/maternal-health", UCI.app)

@app.get("/")
def root():
    return {
        "message": "Welcome to the Combined Ultrasound & Maternal Health API 🚀",
        "endpoints": {
            "segmentation": "/segmentation/docs",
            "frame-classification": "/frame-classification/docs",
            "plane-classification": "/plane-classification/docs",
            "maternal-health": "/maternal-health/docs",
        },
    }
