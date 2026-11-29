import os
import asyncio
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from metaapi_cloud_sdk import MetaApi

TOKEN = os.getenv("METAAPI_TOKEN", "").strip()
ACCOUNT_ID = os.getenv("METAAPI_ACCOUNT_ID", "").strip()
APP_ACCESS_KEY = os.getenv("APP_ACCESS_KEY", "").strip()
api: Optional[MetaApi] = None
account = None
connection = None
connect_lock = asyncio.Lock()

@asynccontextmanager
async def lifespan(app: FastAPI):
    global api, account, connection
    if not TOKEN or not ACCOUNT_ID or not APP_ACCESS_KEY:
        print("Missing METAAPI_TOKEN, METAAPI_ACCOUNT_ID or APP_ACCESS_KEY; configure Render environment variables.")
    else:
        api = MetaApi(TOKEN)
        account = await api.metatrader_account_api.get_account(ACCOUNT_ID)
        if account.state != "DEPLOYED":
            await account.deploy()
        if account.connection_status != "CONNECTED":
            await account.wait_connected()
        connection = account.get_rpc_connection()
        await connection.connect()
        await connection.wait_synchronized()
        # Fail closed: this cloud release is demo-account-only.
        # MetaApi returns tradeMode in account information (DEMO or REAL).
        account_info = await connection.get_account_information()
        trade_mode = str(account_info.get("tradeMode", "")).upper()
        if trade_mode != "DEMO":
            await connection.close()
            connection = None
            raise RuntimeError(
                "DEMO-ONLY SAFETY BLOCK: connected MT5 account is not confirmed as DEMO. "
                "Use an MT5 demo account; REAL or unknown trade mode is rejected."
            )
        print("Demo MT5 account connected and synchronized. Trading endpoints are disabled.")
    yield
    if connection:
        try:
            await connection.close()
        except Exception:
            pass

app = FastAPI(title="MT5 Phone Cloud Gateway", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

def authorize(authorization: Optional[str]):
    if not APP_ACCESS_KEY:
        raise HTTPException(503, "Server access key is not configured.")
    expected = f"Bearer {APP_ACCESS_KEY}"
    if authorization != expected:
        raise HTTPException(401, "Invalid app access key.")

def require_connection():
    if connection is None:
        raise HTTPException(503, "MT5 cloud connection is not ready. Check Render logs and MetaApi account deployment.")
    return connection

@app.get("/")
async def home():
    return FileResponse("static/index.html")

@app.get("/api/health")
async def health():
    return {"ok": True, "mt5_connected": connection is not None}

@app.get("/api/account")
async def account_info(authorization: Optional[str] = Header(default=None)):
    authorize(authorization)
    c = require_connection()
    try:
        info = await c.get_account_information()
        positions = await c.get_positions()
        orders = await c.get_orders()
        return {"account": info, "positions": positions, "orders": orders}
    except Exception as exc:
        raise HTTPException(502, f"MetaApi request failed: {str(exc)[:300]}")

@app.get("/api/positions")
async def positions(authorization: Optional[str] = Header(default=None)):
    authorize(authorization)
    try:
        return {"positions": await require_connection().get_positions()}
    except Exception as exc:
        raise HTTPException(502, f"Could not load positions: {str(exc)[:300]}")

@app.get("/api/market/{symbol}")
async def market(symbol: str, authorization: Optional[str] = Header(default=None)):
    authorize(authorization)
    try:
        c = require_connection()
        price = await c.get_symbol_price(symbol.upper())
        return {"symbol": symbol.upper(), "price": price}
    except Exception as exc:
        raise HTTPException(502, f"Could not load quote: {str(exc)[:300]}")

@app.get("/api/status")
async def status(authorization: Optional[str] = Header(default=None)):
    authorize(authorization)
    if account is None or connection is None:
        return {"connected": False, "state": getattr(account, "state", "NOT_CONFIGURED")}
    return {
        "connected": bool(connection),
        "state": account.state,
        "connection_status": account.connection_status,
        "platform": account.platform,
        "login": account.login,
        "server": account.server
    }
