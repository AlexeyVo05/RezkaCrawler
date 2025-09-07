"""
ratings_extractor.py

Module for extracting movie ratings from Rezka movie pages.
Contains methods to extract both rating1 (from Рейтинги section) 
and rating2 (from Оцени фильм section).
"""

import re
from typing import Tuple, Optional
from bs4 import BeautifulSoup
from decimal import Decimal
import logging


class RatingsExtractor:
    """
    Class responsible for extracting movie ratings from HTML content
    """
    
    @staticmethod
    def extract_ratings(soup: BeautifulSoup) -> Tuple[Optional[Decimal], Optional[int], Optional[Decimal], Optional[int]]:
        """
        Extract ratings from the page
        
        Args:
            soup: BeautifulSoup object of the movie page
            
        Returns:
            Tuple of (rating1, rating2) where:
            - rating1: Rating from "Рейтинги" section
            - rating2: Rating from "Оцени фильм" section
        """
        rating_kp, votes_kp = RatingsExtractor._extract_rating_kp(soup)
        rating_rz, votes_rz = RatingsExtractor._extract_rating_rz(soup)
        
        logging.debug(f"Extracted ratings: rating_kp={rating_kp}, votes_kp={votes_kp}")
        logging.debug(f"Extracted ratings: rating_rz={rating_rz}, votes_rz={votes_rz}")
        return rating_kp, votes_kp, rating_rz, votes_rz
    
    @staticmethod
    def _extract_rating_kp(soup: BeautifulSoup) -> Tuple[Optional[Decimal], Optional[int]]:
        """
        Extracts the Кинопоиск rating and number of votes from a BeautifulSoup object.

        Returns:
            Tuple[Optional[Decimal], Optional[int]]: (rating_value, number_of_votes)
        """
        try:
            span = soup.find("span", class_="b-post__info_rates kp")
            if not span:
                return None, None

            # Extract the rating value
            rating_tag = span.find("span", class_="bold")
            rating_value = Decimal(rating_tag.text.strip().replace(',', '.')) if rating_tag else None

            # Extract number of votes
            votes_tag = span.find("i")
            number_of_votes = None
            if votes_tag:
                # Remove spaces and parentheses
                votes_text = re.sub(r"[^\d]", "", votes_tag.text)
                if votes_text.isdigit():
                    number_of_votes = int(votes_text)

            return rating_value, number_of_votes
        except Exception:
            return None, None
        
    @staticmethod
    def _extract_rating_rz(soup: BeautifulSoup) -> Tuple[Optional[Decimal], Optional[int]]:
        try:
            # Extract the rating value
            rating_span = soup.find("span", id=lambda x: x and x.startswith("rating-layer-num-"))
            rating = Decimal(rating_span.text.strip()) if rating_span and rating_span.text.strip() else None
            
            # Extract the number of votes
            votes_span = soup.find("span", id=lambda x: x and x.startswith("rating-layer-votes-"))
            votes = int(votes_span.text.strip()) if votes_span and votes_span.text.strip() else None
            
            return rating, votes
        except Exception:
            return None, None    

