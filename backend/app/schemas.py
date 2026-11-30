from pydantic import BaseModel, Field
class Scenario(BaseModel):
    scenario:str=Field(pattern="^(sensor_spoofing|dosing_anomaly|reset)$")
class Question(BaseModel):
    question:str=Field(min_length=3,max_length=2000)
