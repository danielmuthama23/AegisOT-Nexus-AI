import os, httpx
from mcp.server.fastmcp import FastMCP
API=os.getenv("AEGISOT_API_URL","http://localhost:8000").rstrip("/")
mcp=FastMCP("AegisOT Nexus AI")
async def get(path):
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.get(API+path);r.raise_for_status();return r.json()
@mcp.tool()
async def get_asset_inventory()->dict:
    """Read the registered synthetic OT asset inventory."""
    return {"assets":await get("/api/v1/assets")}
@mcp.tool()
async def get_live_telemetry()->dict:
    """Read the isolated digital twin state and latest telemetry."""
    return await get("/api/v1/telemetry/live")
@mcp.tool()
async def get_security_alerts()->dict:
    """Read recorded OT security alerts."""
    return {"alerts":await get("/api/v1/alerts")}
@mcp.tool()
async def get_incidents()->dict:
    """Read AI investigation incident records."""
    return {"incidents":await get("/api/v1/incidents")}
@mcp.tool()
async def get_operational_health()->dict:
    """Read API database and provider health for the isolated environment."""
    return await get("/health")
@mcp.tool()
async def search_knowledge(question:str)->dict:
    """Search indexed OT documentation using lexical RAG retrieval."""
    async with httpx.AsyncClient(timeout=30) as c:
        r=await c.post(API+"/api/v1/knowledge/query",json={"question":question});r.raise_for_status();return r.json()
@mcp.tool()
async def resolve_security_alert(alert_id:str)->dict:
    """Resolve an existing alert in the local AegisOT database."""
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.post(API+f"/api/v1/alerts/{alert_id}/resolve");r.raise_for_status();return r.json()
@mcp.tool()
async def simulate_scenario(scenario:str)->dict:
    """Run an allowlisted scenario against the local synthetic digital twin only."""
    if scenario not in {"sensor_spoofing","dosing_anomaly","reset"}: return {"error":"Allowed: sensor_spoofing, dosing_anomaly, reset"}
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.post(API+"/api/v1/simulation/scenario",json={"scenario":scenario});r.raise_for_status();return r.json()
if __name__=="__main__": mcp.run(transport="stdio")
