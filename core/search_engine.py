from typing import List, Dict, Any
import pandas as pd

def search_candidates(data: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    """
    Performs a simple keyword search across name, role, and technologies.
    For Phase 3, this is a keyword match. In future phases, this can be semantic search.
    """
    if not query:
        return data
        
    query = query.lower()
    results = []
    
    for candidate in data:
        # Search in name, role, technologies
        search_blob = f"{candidate.get('full_name', '')} {candidate.get('working_role', '')} {' '.join(candidate.get('technologies', []))}".lower()
        
        if query in search_blob:
            results.append(candidate)
            
    return results
