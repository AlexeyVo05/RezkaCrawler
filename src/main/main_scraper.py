"""
main_scraper.py

Main scraper class that uses separate extractor modules.
This shows how to import and use the separated extraction methods.
"""

import requests
from bs4 import BeautifulSoup
#  import mysql.connector
import datetime
from mysql.connector import Error
import time
import re
import logging, sys
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional, Tuple

# Import the separate extractor modules
from ..extractor.ratings_extractor import RatingsExtractor
from ..extractor.date_extractor import MovieDateExtractor
from ..extractor.country_extractor import CountryExtractor
from ..extractor.director_extractor import DirectorExtractor
from ..extractor.genre_extractor import GenreExtractor
# from db.db_mysql import RezkaMySQLClient, build_db_client
from ..db.db_postgres import RezkaPostgresClient, build_db_client

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('../rezka_scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class RezkaMovieScraper:
    # def __init__(self, db_config: Dict[str, str]):
    def __init__(self, db_client):
        """
        Initialize the scraper with database configuration
        
        Args:
            db_config: Dictionary containing database connection parameters
        """
        self.base_url = "https://rezka.ag"
        # self.db_config = db_config
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        # self.connection = None
        # self.db = RezkaPostgresClient(db_config)
        self.db = db_client
        
        # Initialize extractors
        self.ratings_extractor = RatingsExtractor()
        self.date_extractor = MovieDateExtractor()
        self.country_extractor = CountryExtractor()
        self.director_extractor = DirectorExtractor()
        self.genre_extractor = GenreExtractor()
        
    # def connect_to_database(self) -> bool:
    #     """
    #     Establish connection to MySQL database
        
    #     Returns:
    #         bool: True if connection successful, False otherwise
    #     """
    #     try:
    #         self.connection = mysql.connector.connect(**self.db_config)
    #         if self.connection.is_connected():
    #             logging.info("Successfully connected to MySQL database")
    #             return True
    #     except Error as e:
    #         logging.error(f"Error connecting to MySQL: {e}")
    #         return False
        
    def get_page_content(self, url: str, retries: int = 3) -> Optional[BeautifulSoup]:
        """
        Fetch and parse HTML content from URL
        
        Args:
            url: URL to fetch
            retries: Number of retry attempts
            
        Returns:
            BeautifulSoup object or None if failed
        """
        for attempt in range(retries):
            try:
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')
                time.sleep(1)  # Be respectful to the server
                return soup
            except requests.RequestException as e:
                logging.warning(f"Attempt {attempt + 1} failed for {url}: {e}")
                if attempt < retries - 1:
                    time.sleep(2)
                else:
                    logging.error(f"Failed to fetch {url} after {retries} attempts")
                    return None
                    
    def get_movie_links(self, page_num: int) -> List[str]:
        """
        Extract movie links from a specific page
        
        Args:
            page_num: Page number to scrape
            
        Returns:
            List of movie URLs
        """
        if page_num == 1:
            url = "https://rezka.ag/films/best/"
        else:
            url = f"https://rezka.ag/films/best/page/{page_num}/"
            
        logging.info(f"Fetching movie links from page {page_num}: {url}")
        
        soup = self.get_page_content(url)
        if not soup:
            return []
            
        movie_links = []
        
        # Look for movie links in the page structure
        movie_elements = soup.find_all('div', class_='b-content__inline_item')
        
        for element in movie_elements:
            link_element = element.find('a', href=True)
            if link_element:
                movie_url = urljoin(self.base_url, link_element['href'])
                movie_links.append(movie_url)
                
        # Alternative selector if the above doesn't work
        if not movie_links:
            movie_elements = soup.find_all('a', href=re.compile(r'/films/'))
            for element in movie_elements:
                if element.get('href') and '/films/' in element['href']:
                    movie_url = urljoin(self.base_url, element['href'])
                    if movie_url not in movie_links:
                        movie_links.append(movie_url)
        
        logging.info(f"Found {len(movie_links)} movie links on page {page_num}")
        return movie_links
        
    def extract_movie_name(self, soup: BeautifulSoup) -> str:
        """
        Extract movie name from the page
        
        Args:
            soup: BeautifulSoup object of the movie page
            
        Returns:
            Movie name
        """
        # Try different selectors for the movie title
        selectors = [
            'h1.b-post__title',
            'h1',
            '.b-post__title',
            'title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text().strip()
                # Clean up the title
                if 'смотреть онлайн' in title.lower():
                    title = re.sub(r'\s*смотреть онлайн.*', '', title, flags=re.IGNORECASE)
                return title
                
        return "Unknown Title"
        
    def scrape_movie_data(self, movie_url: str) -> Optional[Dict]:
        """
        Scrape all movie data from a single movie page
        
        Args:
            movie_url: URL of the movie page
            
        Returns:
            Dictionary containing movie data or None if failed
        """
        soup = self.get_page_content(movie_url)
        if not soup:
            return None
            
        movie_data = {
            'name': self.extract_movie_name(soup),
            'url': movie_url
        }
        
        # Log the movie name
        logging.info(f"Processing movie: {movie_data['name']}")
        
        # Use extractors directly
        rating_kp, votes_kp, rating_rz, votes_rz = self.ratings_extractor.extract_ratings(soup)
        movie_data['rating_kp'] = rating_kp
        movie_data['votes_kp'] = votes_kp
        movie_data['rating_rz'] = rating_rz
        movie_data['votes_rz'] = votes_rz
        
        # Extract all other fields using extractors directly
        movie_data['movie_date'] = self.date_extractor.extract_movie_date(soup)
        movie_data['country'] = self.country_extractor.extract_country(soup)
        movie_data['director'] = self.director_extractor.extract_director(soup)
        movie_data['genres'] = self.genre_extractor.extract_genres(soup)
        
        return movie_data
        
    # def save_movie_to_db(self, movie_data: Dict) -> bool:
    #     """
    #     Save movie data to MySQL database with normalized genre structure.
        
    #     Args:
    #         movie_data: Dictionary containing movie information.
            
    #     Returns:
    #         bool: True if successful, False otherwise.
    #     """
    #     try:
    #         with self.connection.cursor() as cursor:
    #             # Insert movie (ignore duplicates)
    #             insert_movie_query = """
    #             INSERT IGNORE INTO movie 
    #             (name, rating_kp, votes_kp, rating_rz, votes_rz, movie_date, country, director, url)
    #             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    #             """
    #             movie_values = (
    #                 movie_data['name'],
    #                 movie_data['rating_kp'],
    #                 movie_data['votes_kp'],
    #                 movie_data['rating_rz'],
    #                 movie_data['votes_rz'],
    #                 movie_data['movie_date'],
    #                 movie_data['country'],
    #                 movie_data['director'],
    #                 movie_data['url']
    #             )
    #             cursor.execute(insert_movie_query, movie_values)

    #             # Get movie id (if it existed already, fetch it)
    #             if cursor.lastrowid:
    #                 movie_id = cursor.lastrowid
    #             else:
    #                 logging.info(f"Movie '{movie_data['name']}' with url {movie_data['url']} was not inserted. Existing ?")
    #                 cursor.execute("SELECT id FROM movie WHERE url = %s", (movie_data['url'],))
    #                 movie_id = cursor.fetchone()[0]

    #             # Insert genres and relations
    #             for genre_name in movie_data['genres']:
    #                 # Insert genre if not exists
    #                 cursor.execute("INSERT IGNORE INTO genre (name) VALUES (%s)", (genre_name,))
                    
    #                 # Get genre id
    #                 if cursor.lastrowid:
    #                     genre_id = cursor.lastrowid
    #                 else:
    #                     cursor.execute("SELECT id FROM genre WHERE name = %s", (genre_name,))
    #                     genre_id = cursor.fetchone()[0]
                    
    #                 # Insert movie-genre relation (ignore duplicates)
    #                 cursor.execute(
    #                     "INSERT INTO movie_genre (movie_id, genre_id) VALUES (%s, %s)",
    #                     (movie_id, genre_id)
    #                 )

    #         # Commit all inserts
    #         self.connection.commit()
    #         logging.info(f"Saved movie '{movie_data['name']}' with genres {movie_data['genres']}")
    #         return True

    #     except Error as e:
    #         logging.exception(f"Error saving movie to database: {e}", e)
    #         return False
            
    def run_scraper(self, start_page:int, end_page:int):
        """
        Main method to run the complete scraping process
        
        Args:
            max_pages: Maximum number of pages to scrape (default: 5)
        """
        # if not self.connect_to_database():
        #     logging.error("Failed to connect to database. Exiting.")
        #     return

        if not self.db.connect():
            logging.error("Failed to connect to database. Exiting.")
            return
        
        logging.info("successss привет")
        # return

        total_movies_processed = 0
        total_movies_saved = 0
        
        try:
            for page_num in range(start_page, end_page+1):
                logging.info(f"Processing page {page_num}. Last page {end_page}")
                
                movie_links = self.get_movie_links(page_num)
                
                if not movie_links:
                    logging.warning(f"No movie links found on page {page_num}")
                    continue
                    
                for i, movie_url in enumerate(movie_links, 1):
                    logging.info(f"Processing movie {i}/{len(movie_links)} on page {page_num}")
                    
                    movie_data = self.scrape_movie_data(movie_url)
                    
                    if movie_data:
                        # if self.save_movie_to_db(movie_data):
                        if self.db.save_movie(movie_data):                            
                            total_movies_saved += 1
                        total_movies_processed += 1
                    
                    time.sleep(1)
                    
                logging.info(f"Completed page {page_num}")
                
            logging.info(f"Scraping completed! Processed {total_movies_processed} movies, saved {total_movies_saved} to database")
            
        except KeyboardInterrupt:
            logging.info("Scraping interrupted by user")
        except Exception as e:
            logging.exception(f"Unexpected error during scraping: {e}", e)
        finally:
            self.db.close()
            logging.info("Database connection closed")
            # if self.connection and self.connection.is_connected():
            #     self.connection.close()
            #     logging.info("Database connection closed")

# Example usage
if __name__ == "__main__":
    # Database configuration
    # mysql_db_config = {
    #     'host': 'localhost',
    #     'database': 'home',
    #     'user': 'root',
    #     'password': 'mypwd1',
    #     'charset': 'utf8mb4',
    #     'use_unicode': True
    # }
    
    # Create and run scraper
    # scraper = RezkaMovieScraper(mysql_db_config)
    scraper = RezkaMovieScraper(build_db_client())
    scraper.run_scraper(start_page=16, end_page=16)