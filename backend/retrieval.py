"""Retrieval Engine - Searches PRA Rulebook and COREP Instructions"""
import json
from pathlib import Path
from typing import List, Dict, Any

DATA_DIR = Path(__file__).parent.parent / "data"

def load_knowledge_base() -> Dict[str, Any]:
    """Load all regulatory knowledge base files"""
    with open(DATA_DIR / "pra_rulebook.json", "r", encoding="utf-8") as f:
        rulebook = json.load(f)
    with open(DATA_DIR / "corep_instructions.json", "r", encoding="utf-8") as f:
        instructions = json.load(f)
    with open(DATA_DIR / "c01_schema.json", "r", encoding="utf-8") as f:
        schema = json.load(f)
    return {"rulebook": rulebook, "instructions": instructions, "schema": schema}

def search_rulebook(query: str, knowledge_base: Dict[str, Any], top_k: int = 5) -> List[Dict[str, Any]]:
    """Search PRA Rulebook using keyword matching with term expansion"""
    query_terms = set(query.lower().split())
    
    # Regulatory term mappings for better retrieval
    term_mappings = {
        "common equity": ["CET1", "cet1"], "additional tier": ["AT1", "at1"],
        "tier 2": ["T2", "t2"], "capital": ["capital", "own funds"],
        "goodwill": ["goodwill", "intangible"], "deduction": ["deduction", "adjustment"]
    }
    
    # Expand query terms
    expanded_terms = set(query_terms)
    for term in query_terms:
        for key, values in term_mappings.items():
            if term in key.lower() or any(term in v.lower() for v in values):
                expanded_terms.update([v.lower() for v in values])
    
    # Score each section by keyword matches
    results = []
    for section in knowledge_base.get("rulebook", {}).get("sections", []):
        content = section.get("content", "").lower()
        title = section.get("title", "").lower()
        keywords = [k.lower() for k in section.get("keywords", [])]
        
        score = sum(2 for t in expanded_terms if t in content)
        score += sum(3 for t in expanded_terms if t in title)
        score += sum(5 for t in expanded_terms if t in keywords)
        
        if score > 0:
            results.append({**section, "score": score})
    
    return sorted(results, key=lambda x: x["score"], reverse=True)[:top_k]

def search_instructions(row_ids: List[str], knowledge_base: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Get COREP instructions for specific template rows"""
    return [i for i in knowledge_base.get("instructions", {}).get("instructions", []) 
            if i.get("row_id") in row_ids]

def get_relevant_context(query: str, scenario: str = "") -> Dict[str, Any]:
    """Main retrieval: combines query + scenario to find relevant regulatory context"""
    kb = load_knowledge_base()
    sections = search_rulebook(f"{query} {scenario}", kb)
    
    relevant_rows = set()
    for s in sections:
        relevant_rows.update(s.get("template_rows", []))
    
    return {
        "rulebook_sections": sections,
        "instructions": search_instructions(list(relevant_rows), kb),
        "schema": kb.get("schema", {}),
        "relevant_rows": list(relevant_rows)
    }

def format_context_for_llm(context: Dict[str, Any]) -> str:
    """Format retrieved context into prompt text for LLM"""
    parts = ["## Relevant PRA Rulebook Sections\n"]
    for s in context.get("rulebook_sections", []):
        parts.append(f"### {s['article']} - {s['title']}\n{s['content']}\n")
    
    parts.append("\n## COREP Template Instructions\n")
    for i in context.get("instructions", []):
        parts.append(f"### Row {i['row_id']}: {i['label']}\n{i['instruction']}\nRef: {i['article_ref']}\n")
    
    return "\n".join(parts)
