import asyncio, uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from .db import Base,engine,Session as DB,get_db
from .models import Asset,Telemetry,Alert,Incident,Audit,Document
from .config import settings
from .simulator import plant
from .detection import detect,risk
from .knowledge import seed,ingest,search
from .agents import run_investigation
from .schemas import Scenario,Question

ASSETS=[
("WATER-PLC-01","Water tower PLC","PLC","Control Zone",95,"Modbus TCP"),
("DOSING-PLC-01","Chemical dosing PLC","PLC","Treatment Zone",100,"Modbus TCP"),
("LEVEL-SENSOR-01","Water level float","Sensor","Field Zone",95,"Simulated I/O"),
("DOSING-SENSOR-01","Chemical concentration sensor","Sensor","Field Zone",100,"Simulated I/O"),
("PUMP-01","Main filling pump","Pump","Field Zone",90,"Simulated I/O"),
("HMI-01","Operator HMI","HMI","Operations Zone",85,"HTTP/Simulated")]
def audit(db,action,detail):
    db.add(Audit(action=action,detail=detail));db.commit()
def save_state(db,s):
    vals=[("LEVEL-SENSOR-01","water_level",s["level_percent"],"%"),("PUMP-01","pump_running",int(s["pump_running"]),"bool"),
    ("LEVEL-SENSOR-01","float_state_high",int(s["float_state"]=="HIGH"),"bool"),("DOSING-PLC-01","dosing_duration",s["dosing_seconds"],"seconds"),
    ("DOSING-SENSOR-01","chemical_concentration",s["chemical_concentration"],"relative")]
    for aid,m,v,u in vals: db.add(Telemetry(asset_id=aid,metric=m,value=v,unit=u))
    for sev,title,desc,aid,evidence in detect(s):
        if not db.query(Alert).filter(Alert.status=="open",Alert.title==title).first():
            db.add(Alert(id="AEG-ALT-"+uuid.uuid4().hex[:8].upper(),severity=sev,title=title,description=desc,asset_id=aid,evidence=evidence))
    db.commit()
def setup():
    Base.metadata.create_all(engine);db=DB()
    for row in ASSETS:
        if not db.get(Asset,row[0]): db.add(Asset(id=row[0],name=row[1],kind=row[2],zone=row[3],criticality=row[4],protocol=row[5]))
    db.commit();seed(db);db.close()
async def tick_loop():
    while True:
        db=DB()
        try: save_state(db,plant.step())
        except Exception: db.rollback()
        finally: db.close()
        await asyncio.sleep(max(.5,settings.interval))
@asynccontextmanager
async def lifespan(app):
    setup();task=asyncio.create_task(tick_loop());yield;task.cancel()
    try: await task
    except asyncio.CancelledError: pass
app=FastAPI(title="AegisOT Nexus AI",version="0.1.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",")],allow_methods=["*"],allow_headers=["*"])
def state(): return plant.state()
@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "llm_provider": settings.llm_provider,
        "environment": "isolated_synthetic_twin",
    }
@app.get("/api/v1/overview")
def overview(db:Session=Depends(get_db)):
    s=state();alerts=db.query(Alert).filter(Alert.status=="open").all();assets=db.query(Asset).all()
    return {"plant":s,"asset_count":len(assets),"online_assets":sum(a.status=="online" for a in assets),"open_alerts":len(alerts),"critical_alerts":sum(a.severity=="critical" for a in alerts),"risk_score":risk(s)}
@app.get("/api/v1/assets")
def assets(db:Session=Depends(get_db)):
    return [{"id":a.id,"name":a.name,"kind":a.kind,"zone":a.zone,"criticality":a.criticality,"status":a.status,"protocol":a.protocol} for a in db.query(Asset).all()]
@app.get("/api/v1/telemetry/live")
def live(db:Session=Depends(get_db)):
    rows=db.query(Telemetry).order_by(Telemetry.id.desc()).limit(40).all()
    return {"plant":state(),"telemetry":[{"timestamp":x.timestamp.isoformat(),"asset_id":x.asset_id,"metric":x.metric,"value":x.value,"unit":x.unit} for x in reversed(rows)]}
@app.get("/api/v1/telemetry/history")
def history(limit:int=100,db:Session=Depends(get_db)):
    rows=db.query(Telemetry).order_by(Telemetry.id.desc()).limit(min(max(limit,1),1000)).all()
    return [{"timestamp":x.timestamp.isoformat(),"asset_id":x.asset_id,"metric":x.metric,"value":x.value,"unit":x.unit} for x in reversed(rows)]
@app.get("/api/v1/alerts")
def alerts(db:Session=Depends(get_db)):
    return [{"id":a.id,"timestamp":a.timestamp.isoformat(),"severity":a.severity,"title":a.title,"description":a.description,"asset_id":a.asset_id,"status":a.status,"evidence":a.evidence} for a in db.query(Alert).order_by(Alert.timestamp.desc()).limit(100).all()]
@app.get("/api/v1/incidents")
def incidents(db:Session=Depends(get_db)):
    return [{"id":i.id,"created_at":i.created_at.isoformat(),"title":i.title,"severity":i.severity,"risk_score":i.risk_score,"summary":i.summary,"evidence":i.evidence} for i in db.query(Incident).order_by(Incident.created_at.desc()).limit(100).all()]
@app.get("/api/v1/audit")
def audit_list(db:Session=Depends(get_db)):
    return [{"id":x.id,"timestamp":x.timestamp.isoformat(),"action":x.action,"detail":x.detail} for x in db.query(Audit).order_by(Audit.id.desc()).limit(100).all()]
@app.post("/api/v1/simulation/scenario")
def scenario(req:Scenario,db:Session=Depends(get_db)):
    plant.set_scenario(req.scenario);audit(db,"simulation_scenario_changed",{"scenario":req.scenario});save_state(db,state())
    return {"message":"Scenario applied to isolated digital twin","plant":state()}
@app.post("/api/v1/ai/investigate")
async def investigate(req:Question,db:Session=Depends(get_db)):
    s=state();ar=db.query(Alert).filter(Alert.status=="open").all()
    aa=[{"title":a.title,"description":a.description,"severity":a.severity,"asset_id":a.asset_id,"evidence":a.evidence} for a in ar]
    ass=[{"id":a.id,"name":a.name,"kind":a.kind,"zone":a.zone,"criticality":a.criticality} for a in db.query(Asset).all()]
    result=await run_investigation(db,req.question,s,aa,ass)
    db.add(Incident(id=result["investigation_id"],title="AI investigation: "+req.question[:100],severity="critical" if result["risk_score"]>=75 else "high" if result["risk_score"]>=45 else "low",risk_score=result["risk_score"],summary=result["answer"],evidence={"agent_trace":result["agent_trace"],"citations":result["citations"]}))
    audit(db,"ai_investigation_completed",{"id":result["investigation_id"],"risk_score":result["risk_score"]});db.commit()
    return result
@app.post("/api/v1/knowledge/ingest")
async def knowledge_ingest(file:UploadFile=File(...),db:Session=Depends(get_db)):
    raw=await file.read()
    if len(raw)>8_000_000: raise HTTPException(413,"Maximum upload size is 8 MB")
    name=(file.filename or "").lower()
    if name.endswith(".pdf"):
        try:
            import fitz
            pdf=fitz.open(stream=raw,filetype="pdf");content="\n".join(p.get_text() for p in pdf)
        except Exception: raise HTTPException(400,"PDF extraction unavailable; install PyMuPDF or use TXT/MD")
    elif name.endswith((".txt",".md",".csv",".log")): content=raw.decode("utf-8",errors="replace")
    else: raise HTTPException(415,"Supported formats: PDF, TXT, MD, CSV, LOG")
    if not content.strip(): raise HTTPException(400,"No text content found")
    out=ingest(db,file.filename or "document",content);audit(db,"knowledge_ingested",{"filename":file.filename});return out
@app.post("/api/v1/knowledge/query")
def knowledge_query(req:Question,db:Session=Depends(get_db)):
    return {"question":req.question,"results":search(db,req.question,6)}
@app.get("/api/v1/knowledge/documents")
def documents(db:Session=Depends(get_db)):
    return [{"id":d.id,"filename":d.filename,"characters":len(d.content),"created_at":d.created_at.isoformat()} for d in db.query(Document).order_by(Document.created_at.desc()).all()]
@app.post("/api/v1/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: str, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")
    if alert.status != "resolved":
        alert.status = "resolved"
        db.commit()
        audit(db, "alert_resolved", {"alert_id": alert_id})
    return {"id": alert.id, "status": alert.status}
