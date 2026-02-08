"""LLM Processor - Generates structured COREP output using Groq/Llama"""
import os, json, re
from typing import Dict, Any, List
from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")

SYSTEM_PROMPT = """You are a COREP C01.00 Own Funds reporting assistant.
Analyze the user's question and scenario, use the regulatory context provided, and generate structured JSON output.

OUTPUT FORMAT (respond with ONLY valid JSON):
{
  "template_values": {"row_id": {"value": number, "source": "Article reference"}},
  "calculated_values": {"row_id": {"value": number, "formula": "explanation"}},
  "audit_trail": [{"row_id": "010", "regulation": "Article X CRR", "justification": "why"}],
  "warnings": ["Any assumptions or missing data"],
  "summary": "Brief summary"
}

Rules: Use row IDs (010, 020, 130, etc.), values in millions, cite CRR articles."""

def process_query(query: str, scenario: str, context: str) -> Dict[str, Any]:
    """Process user query through LLM and return structured output"""
    client = Groq(api_key=GROQ_API_KEY)
    
    user_prompt = f"## Question\n{query}\n\n## Scenario\n{scenario}\n\n## Regulatory Context\n{context}"
    
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=2000
        )
        return extract_json(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e), "template_values": {}, "audit_trail": [], "warnings": [str(e)], "summary": "Failed"}

def extract_json(text: str) -> Dict[str, Any]:
    """Extract JSON from LLM response (handles markdown code blocks)"""
    try:
        return json.loads(text)
    except:
        match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text) or re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                return json.loads(match.group(1) if '```' in text else match.group(0))
            except:
                pass
        return {"error": "Failed to parse", "raw_response": text[:500]}

def validate_output(output: Dict[str, Any]) -> List[str]:
    """Validate LLM output structure"""
    issues = []
    if "error" in output:
        issues.append(f"LLM Error: {output['error']}")
    for key in ["template_values", "audit_trail"]:
        if key not in output:
            issues.append(f"Missing: {key}")
    return issues
