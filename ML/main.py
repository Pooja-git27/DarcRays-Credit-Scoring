import os
import sys
import numpy as np
import pandas as pd
import joblib
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import subprocess

# --- 1. Configuration ---
MODEL_PATH = "xgb_model.pkl"
SCALER_PATH = "scaler.pkl"
RAW_DATA_FILE = "data/raw_transactions.csv" # Fixed path to match generator
PROCESSED_DATA_FILE = "data/all_users.csv"

app = FastAPI(title="DarkRays AI Credit System")

# --- 2. Security (CORS) ---
# This fixes the "ERR_CONNECTION_REFUSED" and "Blocked by CORS" errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. Model Loading ---
MODEL = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None
SCALER = joblib.load(SCALER_PATH) if os.path.exists(SCALER_PATH) else None

# --- 4. API Endpoints for Dashboard ---

@app.get("/api/v1/dashboard")
def dashboard_stats():
    """Returns the top-level stats for the dashboard cards."""
    if os.path.exists(PROCESSED_DATA_FILE):
        df = pd.read_csv(PROCESSED_DATA_FILE)
        # Use 'credit_score' or 'score' column
        col = 'credit_score' if 'credit_score' in df.columns else 'score'
        scores = df[col]
        
        return {
            "total_users": len(df),
            "avg_credit_score": int(scores.mean()),
            "score_distribution": {
                "300-500 (Poor)": int(len(scores[scores < 500])),
                "501-700 (Average)": int(len(scores[(scores >= 500) & (scores < 700)])),
                "701-900 (Excellent)": int(len(scores[scores >= 700]))
            }
        }
    return {"total_users": 0, "avg_credit_score": 0}

@app.get("/api/v1/analytics/band-distribution")
def get_band_dist():
    df = pd.read_csv(PROCESSED_DATA_FILE)
    # Map Risk Bands A, B, C, D to readable names if needed
    dist = df['risk_band'].value_counts().sort_index().to_dict()
    return {"labels": list(dist.keys()), "values": list(dist.values())}

@app.get("/api/v1/analytics/user-type-breakdown")
def get_user_breakdown():
    df = pd.read_csv(PROCESSED_DATA_FILE)
    dist = df['user_type'].value_counts().to_dict()
    return {"labels": list(dist.keys()), "values": list(dist.values())}

@app.get("/api/v1/analytics/score-distribution")
def get_score_dist(bins: int = 24):
    df = pd.read_csv(PROCESSED_DATA_FILE)
    col = 'credit_score' if 'credit_score' in df.columns else 'score'
    counts, bin_edges = np.histogram(df[col], bins=bins)
    labels = [f"{int(bin_edges[i])}" for i in range(len(counts))]
    return {"labels": labels, "values": counts.tolist()}

@app.get("/api/v1/analytics/kyc-score-impact")
def get_kyc_impact():
    df = pd.read_csv(PROCESSED_DATA_FILE)
    col = 'credit_score' if 'credit_score' in df.columns else 'score'
    impact = df.groupby('kyc_status')[col].mean().to_dict()
    return {"labels": list(impact.keys()), "values": [round(v, 2) for v in impact.values()]}

# --- 5. Static Files & Frontend ---
# Make sure your frontend files are in a folder named 'static'
if os.path.exists("static"):
    app.mount("/assets", StaticFiles(directory="static/assets"), name="assets")

@app.get("/")
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str = ""):
    # If the path is an API call, don't serve index.html
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API route not found")
    return FileResponse("static/index.html")

# --- 6. Startup ---
if __name__ == "__main__":
    print("🚀 DARCRAYS AI System Launching on Port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)