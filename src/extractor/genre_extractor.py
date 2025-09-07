"""
genre_extractor.py

Module for extracting movie genre information from Rezka movie pages.
Handles multiple genres and standardizes genre names.
"""

from typing import Tuple
from bs4 import BeautifulSoup

class GenreExtractor:
    """
    Class responsible for extracting movie genre information from HTML content
    """

    @staticmethod
    def extract_genres(soup: BeautifulSoup) -> Tuple[str, ...]:
        label = soup.find(lambda tag: tag.name in ['td', 'th'] and 'Жанр' in tag.get_text())
        if not label:
            return ()

        genre_cell = label.find_next_sibling('td')
        if not genre_cell:
            return ()

        genre_links = genre_cell.find_all('a')
        if genre_links:
            genres = tuple(a.get_text(strip=True) for a in genre_links)
        else:
            text = genre_cell.get_text(separator=',')
            genres = tuple(g.strip() for g in text.split(',') if g.strip())

        return genres
