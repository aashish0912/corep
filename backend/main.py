"""COREP Reporting Assistant - FastAPI Backend"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from pathlib import Path

from retrieval import get_relevant_context, format_context_for_llm
from llm_processor import process_query
from template_mapper import map_llm_output
from validation import validate_template

app = FastAPI(title="COREP Reporting Assistant", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

class QueryRequest(BaseModel):
    question: str
    scenario: str
    rwa: Optional[float] = None

class QueryResponse(BaseModel):
    success: bool
    template_id: str
    template_name: str
    sections: List[Dict[str, Any]]
    audit_trail: List[Dict[str, Any]]
    warnings: List[str]
    summary: str
    validation: Dict[str, Any]
    retrieved_context: Optional[str] = None

@app.get("/")
async def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.post("/api/query", response_model=QueryResponse)
async def process_regulatory_query(request: QueryRequest):
    """Process COREP reporting query: retrieve → LLM → map → validate"""
    try:
        # Step 1: Retrieve regulatory context
        context = get_relevant_context(request.question, request.scenario)
        formatted = format_context_for_llm(context)
        
        # Step 2: Process through LLM
        llm_output = process_query(request.question, request.scenario, formatted)
        if "error" in llm_output and not llm_output.get("template_values"):
            raise HTTPException(500, f"LLM failed: {llm_output.get('error')}")
        
        # Step 3: Map to template
        template = map_llm_output(llm_output)
        
        # Step 4: Validate
        validation = validate_template(template, request.rwa)
        
        return QueryResponse(success=True, template_id=template["template_id"], template_name=template["template_name"],
                            sections=template["sections"], audit_trail=template["audit_trail"], warnings=template["warnings"],
                            summary=template["summary"], validation=validation, retrieved_context=formatted)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/api/health")
async def health():
    return {"status": "healthy", "service": "COREP Reporting Assistant"}

@app.get("/api/sample-scenarios")
async def samples():
    return {"scenarios": [
        {"title": "Basic CET1", "question": "What is the CET1 capital?", "scenario": "Bank has £500M shares, £50M premium, £200M retained earnings."},
        {"title": "Goodwill Deduction", "question": "Report CET1 with goodwill deduction", "scenario": "£600M instruments, £100M premium, £300M earnings, £80M goodwill to deduct."},
        {"title": "Full Capital", "question": "Calculate total capital", "scenario": "CET1: £500M shares, £50M premium, £200M earnings. AT1: £100M CoCos. T2: £150M sub debt."}
    ]}

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
