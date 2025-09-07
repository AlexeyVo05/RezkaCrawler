"""
country_extractor.py

Module for extracting movie production countries from Rezka movie pages.
Handles various country name formats and patterns.
"""

import re
from typing import Optional
from bs4 import BeautifulSoup
import logging


class CountryExtractor:
    """
    Class responsible for extracting movie production countries from HTML content
    """
    
    @staticmethod
    def extract_country(soup: BeautifulSoup) -> Optional[str]:
        # Find all <tr> elements in the table
        for tr in soup.find_all("tr"):
            # Find the <h2> tag inside <td class="l">
            header = tr.find("td", class_="l")
            if header and header.h2 and header.h2.text.strip() == "Страна":
                # Get the corresponding value <td> which is the next sibling
                value_td = header.find_next_sibling("td")
                if value_td:
                    # The country name is inside an <a> tag
                    country_a = value_td.find("a")
                    if country_a:
                        logging.debug(f"Found country: {country_a.text}")
                        return country_a.text.strip()
        return None