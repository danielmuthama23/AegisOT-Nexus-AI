import httpx
from .config import settings
async def model_answer(prompt):
    try:
        if settings.llm_provider=="ollama":
            async with httpx.AsyncClient(timeout=90) as c:
                r=await c.post(settings.ollama_base+"/api/generate",json={"model":settings.ollama_model,"prompt":prompt,"stream":False})
                r.raise_for_status(); return r.json().get("response",""),"ollama"
        if settings.llm_provider=="openai" and settings.openai_key:
            async with httpx.AsyncClient(timeout=90) as c:
                r=await c.post("https://api.openai.com/v1/chat/completions",
                headers={"Authorization":"Bearer "+settings.openai_key},
                json={"model":settings.openai_model,"temperature":.2,"messages":[
                {"role":"system","content":"You are a defensive OT security analyst. Separate observed facts from hypotheses. Only use provided evidence. Never advise unapproved PLC writes."},
                {"role":"user","content":prompt}]})
                r.raise_for_status(); return r.json()["choices"][0]["message"]["content"],"openai"
    except Exception as e:
        return "", "fallback ("+type(e).__name__+")"
    return "", "grounded-fallback"
