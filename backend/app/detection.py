def detect(s):
    out=[]
    if s["level_percent"]>=95 and s["pump_running"]:
        out.append(("critical","Water tower overfill risk","Water level is >=95% while filling pump remains active.","WATER-PLC-01",{"level":s["level_percent"],"pump":True}))
    if s["level_percent"]>=80 and s["float_state"]=="NORMAL":
        out.append(("high","Water-level sensor inconsistency","Elevated process level conflicts with reported NORMAL float state.","LEVEL-SENSOR-01",{"level":s["level_percent"],"float":"NORMAL"}))
    if s["dosing_seconds"]>10:
        out.append(("critical","Abnormal chemical dosing duration",f"Dosing duration is {s['dosing_seconds']:.0f}s; demo baseline is 2s.","DOSING-PLC-01",{"duration":s["dosing_seconds"],"baseline":2}))
    if s["chemical_concentration"]>1:
        out.append(("high","Chemical concentration above demo threshold","Simulated concentration exceeded demo threshold 1.0.","DOSING-SENSOR-01",{"concentration":s["chemical_concentration"]}))
    return out
def risk(s):
    score=8
    if s["level_percent"]>=95 and s["pump_running"]: score+=55
    if s["level_percent"]>=80 and s["float_state"]=="NORMAL": score+=25
    if s["dosing_seconds"]>10: score+=45
    if s["chemical_concentration"]>1: score+=20
    return min(100,score)
