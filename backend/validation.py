"""Validation Engine - Validates COREP C01.00 template data"""
from typing import Dict, Any, List
from enum import Enum

class Severity(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"

def validate_template(template_data: Dict[str, Any], rwa: float = None) -> Dict[str, Any]:
    """Main validation - runs all checks on template data"""
    # Extract values from template sections
    values = {}
    for section in template_data.get("sections", []):
        for row in section.get("rows", []):
            if row.get("value") is not None:
                values[row["row_id"]] = row["value"]
    
    results = []
    
    # 1. Non-negative checks
    for row_id in ["010", "020", "300", "320", "340", "540", "550", "760", "770"]:
        if values.get(row_id, 0) < 0:
            results.append({"rule_id": f"NEG_{row_id}", "severity": "ERROR", 
                           "message": f"Row {row_id} cannot be negative", "row_id": row_id})
    
    # 2. Consistency checks (calculated fields)
    checks = [
        ("200", values.get("010",0) + values.get("020",0) + values.get("130",0) + values.get("180",0), "010+020+130+180"),
        ("510", values.get("200",0) - values.get("500",0), "200 - 500"),
        ("710", values.get("510",0) + values.get("530",0), "510 + 530"),
        ("880", values.get("710",0) + values.get("750",0), "710 + 750"),
    ]
    for row_id, expected, formula in checks:
        actual = values.get(row_id)
        if actual is not None and abs(actual - expected) > 0.01:
            results.append({"rule_id": f"CALC_{row_id}", "severity": "ERROR",
                           "message": f"Row {row_id} ({actual}) should equal {formula} ({expected})", "row_id": row_id})
    
    # 3. Completeness checks
    for row_id, label in [("010", "Capital instruments"), ("510", "CET1"), ("880", "Total Capital")]:
        if row_id not in values:
            results.append({"rule_id": f"MISSING_{row_id}", "severity": "WARNING",
                           "message": f"Key field missing: {label}", "row_id": row_id})
    
    # 4. Capital ratio checks (if RWA provided)
    if rwa and rwa > 0:
        cet1, t1, total = values.get("510", 0), values.get("710", 0), values.get("880", 0)
        ratios = [(cet1/rwa, 0.045, "CET1", "510"), (t1/rwa, 0.06, "Tier 1", "710"), (total/rwa, 0.08, "Total", "880")]
        for actual, minimum, name, row_id in ratios:
            if actual < minimum:
                results.append({"rule_id": f"RATIO_{name}", "severity": "ERROR",
                               "message": f"{name} ratio ({actual:.2%}) below minimum ({minimum:.1%})", "row_id": row_id})
    else:
        results.append({"rule_id": "NO_RWA", "severity": "INFO", "message": "RWA not provided - ratios not checked", "row_id": None})
    
    # Count by severity
    errors = sum(1 for r in results if r["severity"] == "ERROR")
    warnings = sum(1 for r in results if r["severity"] == "WARNING")
    infos = sum(1 for r in results if r["severity"] == "INFO")
    
    return {"is_valid": errors == 0, "error_count": errors, "warning_count": warnings, "info_count": infos, "results": results}
