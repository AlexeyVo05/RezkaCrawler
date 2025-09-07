"""
movie_date_extractor.py

Module for extracting movie release dates from Rezka movie pages.
Handles various date formats and patterns commonly found on movie pages.
"""

import re
from typing import Optional
from bs4 import BeautifulSoup
import datetime
import logging


class MovieDateExtractor:
    """
    Class responsible for extracting movie release dates from HTML content
    """
    
    @staticmethod
    def extract_movie_date(soup: BeautifulSoup) -> Optional[datetime.date]:
        # Find all <tr> elements in the info table
        rows = soup.select("table.b-post__info tr")
        for row in rows:
            header = row.find("h2")
            if header and header.text.strip() == "Дата выхода":
                td = row.find_all("td")[1]
                text = td.get_text(strip=True)
                
                # Match day, month (in Russian), and year
                match = re.search(r'(\d{1,2})\s+([а-яА-Я]+)(\d{4})', text)
                if match:
                    day, month_str, year = match.groups()
                    # Map Russian month names to month numbers
                    months = {
                        "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
                        "мая": 5, "июня": 6, "июля": 7, "августа": 8,
                        "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12
                    }
                    month = months.get(month_str.lower())
                    if month:
                        logging.debug(f"found date year:{year}, monht:{month}, day:{day}")
                        return datetime.date(int(year), month, int(day))
        return None
