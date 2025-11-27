import re
from dataclasses import dataclass

from config import UZBEKISTAN_DATA, VILOYATLAR


@dataclass
class ParsedPost:
    """Parsed post data - faqat viloyat va tuman"""
    viloyat: str | None = None
    tuman: str | None = None


def normalize_text(text: str) -> str:
    """Normalize text for comparison"""
    # Replace different apostrophe types
    text = text.replace("ʻ", "'").replace("ʼ", "'").replace("`", "'").replace("'", "'")
    return text.lower().strip()


def find_viloyat(text: str) -> str | None:
    """Find matching viloyat from UZBEKISTAN_DATA"""
    text_normalized = normalize_text(text)
    
    # Remove common suffixes for matching
    text_clean = re.sub(r'\s*(viloyati|viloyat|respublikasi|shahri|sh\.)\s*$', '', text_normalized)
    text_clean = text_clean.strip()
    
    for viloyat in VILOYATLAR:
        viloyat_normalized = normalize_text(viloyat)
        viloyat_clean = re.sub(r'\s*(viloyati|viloyat|respublikasi|shahri|sh\.)\s*$', '', viloyat_normalized)
        viloyat_clean = viloyat_clean.strip()
        
        # Check if matches
        if text_clean == viloyat_clean:
            return viloyat
        
        # Check if text contains viloyat name
        if viloyat_clean in text_clean or text_clean in viloyat_clean:
            return viloyat
    
    # Additional mappings for common variations
    mappings = {
        'toshkent shahar': 'Toshkent shahri',
        'toshkent sh': 'Toshkent shahri',
        'qoraqalpogiston': "Qoraqalpog'iston Respublikasi",
        'karakalpakstan': "Qoraqalpog'iston Respublikasi",
        'fargona': "Farg'ona Viloyati",
        'fergana': "Farg'ona Viloyati",
    }
    
    for key, value in mappings.items():
        if key in text_clean:
            return value
    
    return None


def find_tuman(text: str, viloyat: str | None) -> str | None:
    """Find matching tuman from UZBEKISTAN_DATA"""
    if not viloyat or viloyat not in UZBEKISTAN_DATA:
        return None
    
    text_normalized = normalize_text(text)
    
    # Remove common suffixes
    text_clean = re.sub(r'\s*(tumani|tuman|shahri|shahar|sh\.|t\.)\s*$', '', text_normalized)
    text_clean = text_clean.strip()
    
    tumanlar = UZBEKISTAN_DATA[viloyat]
    
    for tuman in tumanlar:
        tuman_normalized = normalize_text(tuman)
        tuman_clean = re.sub(r'\s*(tumani|tuman|shahri|shahar|sh\.|t\.)\s*$', '', tuman_normalized)
        tuman_clean = tuman_clean.strip()
        
        # Check if matches
        if text_clean == tuman_clean:
            return tuman
        
        # Check if text contains tuman name or vice versa
        if tuman_clean in text_clean or text_clean in tuman_clean:
            return tuman
    
    return None


def parse_post_text(text: str) -> ParsedPost:
    """Parse post text and extract viloyat and tuman"""
    result = ParsedPost()
    
    if not text:
        return result
    
    # Find viloyat
    viloyat_pattern = r"(?:🌍|Viloyat)[^\—]*\—\s*(.+?)(?:\n|$)"
    viloyat_match = re.search(viloyat_pattern, text, re.IGNORECASE)
    
    if viloyat_match:
        viloyat_text = viloyat_match.group(1).strip()
        result.viloyat = find_viloyat(viloyat_text)
    
    # Find tuman
    tuman_pattern = r"(?:🌎|Tuman)[^\—]*\—\s*(.+?)(?:\n|$)"
    tuman_match = re.search(tuman_pattern, text, re.IGNORECASE)
    
    if tuman_match:
        tuman_text = tuman_match.group(1).strip()
        result.tuman = find_tuman(tuman_text, result.viloyat)
    
    return result
