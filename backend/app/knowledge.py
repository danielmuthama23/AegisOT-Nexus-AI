import re, uuid
from .models import Document
def split(text,size=900,overlap=100):
    text=re.sub(r"\s+"," ",text).strip(); result=[]; pos=0
    while pos<len(text):
        end=min(len(text),pos+size); result.append(text[pos:end])
        if end==len(text): break
        pos=end-overlap
    return result
def ingest(db,filename,text):
    d=Document(id=str(uuid.uuid4()),filename=filename,content=text[:2000000]);db.add(d);db.commit()
    return {"id":d.id,"filename":filename,"chunks":len(split(text)),"characters":len(text)}
def search(db,question,limit=5):
    terms=set(re.findall(r"[a-z0-9_]+",question.lower())); found=[]
    for d in db.query(Document).all():
        for chunk in split(d.content):
            words=set(re.findall(r"[a-z0-9_]+",chunk.lower()))
            score=len(terms&words)/max(1,len(terms))
            if score: found.append({"document_id":d.id,"filename":d.filename,"score":round(score,3),"chunk":chunk})
    return sorted(found,key=lambda x:x["score"],reverse=True)[:limit]
def seed(db):
    if db.query(Document).count(): return
    samples=[
    ("Modbus_Security.txt","Traditional Modbus TCP does not provide native authentication or encryption. Defensive controls include OT network segmentation, allowlisting, passive monitoring, secure remote access, change control and monitoring unexpected register writes and communication peers. Do not expose control networks directly to untrusted networks."),
    ("Water_Safety.txt","Water treatment safety requires validated instruments, independent high-high level protection where appropriate, safe chemical dosing procedures, alarms, calibration, maintenance and documented operating limits. AI recommendations do not replace engineered safety interlocks or site procedures."),
    ("OT_Incident_Response.txt","Preserve time-stamped evidence, establish scope, verify affected assets, coordinate with operations and safety staff, avoid unapproved controller changes and follow site-approved response plans. Abrupt isolation can create physical hazards."),
    ("ICS_Threat_Intelligence.txt","MITRE ATT&CK for ICS structures adversary tactics and techniques in industrial environments. A mapping is a hypothesis or classification, not proof that an adversary performed a technique.")]
    for name,content in samples: db.add(Document(id=str(uuid.uuid4()),filename=name,content=content))
    db.commit()
