"""
director_extractor.py - Simplified Version

Module for extracting movie director information from Rezka movie pages.
Uses simple, reliable HTML patterns based on common Rezka structure.
"""

import re
from typing import Optional
from bs4 import BeautifulSoup
import logging


class DirectorExtractor:
    """
    Simplified class for extracting movie director information from HTML content
    """
    
    @staticmethod
    def extract_director(soup: BeautifulSoup) -> Optional[str]:
        """
        Extract director information from the page using simple, reliable methods
        
        Args:
            soup: BeautifulSoup object of the movie page
            
        Returns:
            Director name or None if not found
        """
        # Method 1: Look in the main info block (most common on Rezka)
        director = DirectorExtractor._extract_from_info_block(soup)
        if director:
            logging.debug(f"Found director in info block: {director}")
            return DirectorExtractor._clean_director_name(director)
        
        # Method 2: Simple text search with regex
        director = DirectorExtractor._extract_from_text_pattern(soup)
        if director:
            logging.debug(f"Found director in text pattern: {director}")
            return DirectorExtractor._clean_director_name(director)
        
        # Method 3: Look in table structure (backup method)
        director = DirectorExtractor._extract_from_table(soup)
        if director:
            logging.debug(f"Found director in table: {director}")
            return DirectorExtractor._clean_director_name(director)
        
        logging.debug("Could not extract director")
        return None
    
    @staticmethod
    def _extract_from_info_block(soup: BeautifulSoup) -> Optional[str]:
        """
        Extract director from the main movie info block
        Most Rezka pages have a structure like:
        <div class="b-post__info">
            ...
            Режиссер: Director Name
            ...
        </div>
        """
        # Look for the main info container
        info_selectors = [
            '.b-post__info',
            '.b-content__info', 
            '.film-info',
            '.movie-info',
            '[class*="info"]'
        ]
        
        for selector in info_selectors:
            info_blocks = soup.select(selector)
            for block in info_blocks:
                text = block.get_text()
                # Look for director pattern within this block
                director_match = re.search(
                    r'Режиссе?р[:\s]*([^\n,]+?)(?:\n|,|$)', 
                    text, 
                    re.IGNORECASE
                )
                if director_match:
                    director = director_match.group(1).strip()
                    if DirectorExtractor._is_valid_director(director):
                        return director
        
        return None
    
    @staticmethod
    def _extract_from_text_pattern(soup: BeautifulSoup) -> Optional[str]:
        """
        Extract director using simple regex pattern on the full page text
        """
        page_text = soup.get_text()
        
        # Simple patterns that usually work on Rezka
        patterns = [
            r'Режиссер[:\s]+([А-ЯЁA-Z][а-яёa-z\s\.]+?)(?:\n|,|\s{2,}|$)',
            r'Режиссёр[:\s]+([А-ЯЁA-Z][а-яёa-z\s\.]+?)(?:\n|,|\s{2,}|$)',
            r'Постановщик[:\s]+([А-ЯЁA-Z][а-яёa-z\s\.]+?)(?:\n|,|\s{2,}|$)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, page_text)
            if matches:
                director = matches[0].strip()
                if DirectorExtractor._is_valid_director(director):
                    return director
        
        return None
    
    @staticmethod
    def _extract_from_table(soup: BeautifulSoup) -> Optional[str]:
        """
        Extract director from table structure (some pages use tables for movie info)
        """
        # Look for table rows containing director info
        rows = soup.find_all(['tr', 'td', 'th'])
        
        for row in rows:
            text = row.get_text()
            if re.search(r'режиссе?р', text, re.IGNORECASE):
                # Try to extract director name from this row
                director_match = re.search(
                    r'режиссе?р[:\s]*([^\n,]+)', 
                    text, 
                    re.IGNORECASE
                )
                if director_match:
                    director = director_match.group(1).strip()
                    if DirectorExtractor._is_valid_director(director):
                        return director
                
                # Also check the next sibling/cell
                if row.next_sibling:
                    sibling_text = row.next_sibling.get_text() if hasattr(row.next_sibling, 'get_text') else str(row.next_sibling)
                    sibling_text = sibling_text.strip()
                    if DirectorExtractor._is_valid_director(sibling_text):
                        return sibling_text
        
        return None
    
    @staticmethod
    def _is_valid_director(director: str) -> bool:
        """
        Simple validation for director names
        
        Args:
            director: Director name to validate
            
        Returns:
            True if the name looks like a valid director name
        """
        if not director or len(director) < 3 or len(director) > 50:
            return False
        
        # Remove common noise words
        cleaned = re.sub(r'\b(и\s+др\.?|and\s+others?|сценарист|актер|продюсер)\b', '', director, flags=re.IGNORECASE).strip()
        if not cleaned:
            return False
        
        # Must contain at least some letters
        if not re.search(r'[а-яёa-z]', director, re.IGNORECASE):
            return False
        
        # Should not contain obvious non-name content
        invalid_patterns = [
            r'\d{4}',  # Years
            r'https?://',  # URLs
            r'\d+\s*мин',  # Duration
            r'жанр|страна|рейтинг'  # Other movie info
        ]
        
        for pattern in invalid_patterns:
            if re.search(pattern, director, re.IGNORECASE):
                return False
        
        return True
    
    @staticmethod
    def _clean_director_name(director: str) -> str:
        """
        Simple cleaning of director name
        
        Args:
            director: Raw director string
            
        Returns:
            Cleaned director name
        """
        if not director:
            return director
        
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', director.strip())
        
        # Remove common unwanted parts
        cleaned = re.sub(r',?\s*\d{4}.*$', '', cleaned)  # Years and after
        cleaned = re.sub(r'\([^)]*\)', '', cleaned)  # Parentheses content
        
        # Take only the first director if multiple
        if ',' in cleaned:
            cleaned = cleaned.split(',')[0].strip()
        
        if ' и ' in cleaned:
            cleaned = cleaned.split(' и ')[0].strip()
        
        # Remove leading/trailing punctuation
        cleaned = re.sub(r'^[^\w\s]+|[^\w\s]+$', '', cleaned)
        
        return cleaned.strip()