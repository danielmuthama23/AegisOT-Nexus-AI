import random
from datetime import datetime, timezone
class WaterPlant:
    def __init__(self):
        self.level=48.0; self.pump=True; self.float_state="NORMAL"
        self.dose=2.0; self.chemical=.35; self.scenario="normal"
    def set_scenario(self, scenario):
        if scenario=="reset": self.__init__()
        elif scenario=="sensor_spoofing":
            self.scenario=scenario; self.level=96.0; self.pump=True; self.float_state="NORMAL"
        elif scenario=="dosing_anomaly":
            self.scenario=scenario; self.dose=200.0
        else: raise ValueError("Unknown scenario")
    def step(self):
        if self.scenario=="normal":
            self.level += (.45 if self.pump else -.15)+random.uniform(-.25,.25)
            if self.level>=82: self.pump=False
            elif self.level<=45: self.pump=True
            self.float_state="HIGH" if self.level>=80 else "NORMAL"
            self.dose=2.0
        elif self.scenario=="sensor_spoofing":
            self.level += .65+random.uniform(0,.2); self.pump=True; self.float_state="NORMAL"
        elif self.scenario=="dosing_anomaly":
            self.chemical += .035; self.pump=False
        self.level=max(0,min(110,self.level)); self.chemical=min(5,self.chemical)
        return self.state()
    def state(self):
        return {"timestamp":datetime.now(timezone.utc).isoformat(),"level_percent":round(self.level,2),
        "pump_running":self.pump,"float_state":self.float_state,"dosing_seconds":self.dose,
        "chemical_concentration":round(self.chemical,3),"scenario":self.scenario,
        "process_state":"OVERFILL_RISK" if self.level>=95 and self.pump else "NORMAL"}
plant=WaterPlant()
