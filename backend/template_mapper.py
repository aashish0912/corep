"""Template Mapper - Maps LLM output to C01.00 COREP template structure"""
import json
from pathlib import Path
from typing import Dict, Any

DATA_DIR = Path(__file__).parent.parent / "data"

def load_schema() -> Dict[str, Any]:
    """Load C01.00 template schema"""
    with open(DATA_DIR / "c01_schema.json", "r", encoding="utf-8") as f:
        return json.load(f)

def calculate_fields(values: Dict[str, float]) -> Dict[str, float]:
    """Calculate derived fields based on C01.00 formulas"""
    v = dict(values)
    # CET1 before adjustments = sum of components
    v["200"] = v.get("010", 0) + v.get("020", 0) + v.get("130", 0) + v.get("180", 0)
    # Total deductions
    v["500"] = v.get("300", 0) + v.get("340", 0)
    # CET1 after adjustments
    v["510"] = v.get("200", 0) - v.get("500", 0)
    # AT1 Capital
    v["530"] = v.get("540", 0)
    # Tier 1 = CET1 + AT1
    v["710"] = v.get("510", 0) + v.get("530", 0)
    # T2 Capital
    v["750"] = v.get("760", 0)
    # Total Capital = T1 + T2
    v["880"] = v.get("710", 0) + v.get("750", 0)
    return v

def map_llm_output(llm_output: Dict[str, Any]) -> Dict[str, Any]:
    """Map LLM structured output to C01.00 template format"""
    schema = load_schema()
    
    # Extract raw values and sources from LLM output
    raw_values, sources = {}, {}
    for row_id, data in {**llm_output.get("template_values", {}), **llm_output.get("calculated_values", {})}.items():
        if isinstance(data, dict):
            raw_values[row_id] = data.get("value", 0)
            sources[row_id] = data.get("source", data.get("formula", ""))
        else:
            raw_values[row_id] = data
    
    # Calculate derived fields
    calc_values = calculate_fields(raw_values)
    
    # Build all rows for display
    all_rows = {row["row_id"]: row for section in schema.get("sections", []) for row in section.get("rows", [])}
    
    # Build template structure
    template = {
        "template_id": schema.get("template_id", "C01.00"),
        "template_name": schema.get("template_name", "Own Funds"),
        "sections": [],
        "audit_trail": llm_output.get("audit_trail", []),
        "warnings": llm_output.get("warnings", []),
        "summary": llm_output.get("summary", "")
    }
    
    for section in schema.get("sections", []):
        section_data = {"id": section["id"], "name": section["name"], "rows": []}
        for row in section.get("rows", []):
            value = calc_values.get(row["row_id"])
            section_data["rows"].append({
                "row_id": row["row_id"],
                "label": row["label"],
                "type": row["type"],
                "value": value,
                "has_value": value is not None,
                "source": sources.get(row["row_id"], ""),
                "is_calculated": row["type"] == "calculated"
            })
        template["sections"].append(section_data)
    
    return template
