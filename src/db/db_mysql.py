"""
db_mysql.py

All MySQL-specific code lives here:
- connection handling
- SQL statements
- genre normalisation
"""

from __future__ import annotations
import logging
from typing import Dict, Optional, Sequence

import mysql.connector
from mysql.connector import Error, MySQLConnection

logger = logging.getLogger(__name__)


class RezkaMySQLClient:
    """
    Thin wrapper around mysql-connector-python that exposes only the
    operations needed by the scraper.
    """

    def __init__(self, config: Dict[str, str]) -> None:
        """
        Args:
            config: dict with keys host, database, user, password, charset, use_unicode
        """
        self._cfg = config
        self._conn: Optional[MySQLConnection] = None

    # ------------------------------------------------------------------
    # Connection helpers
    # ------------------------------------------------------------------
    def connect(self) -> bool:
        """Open a long-lived connection. Return True on success."""
        try:
            self._conn = mysql.connector.connect(**self._cfg)
            if self._conn.is_connected():
                logger.info("MySQL connection established")
                return True
        except Error as exc:
            logger.error("MySQL connection failed: %s", exc)
        return False

    def close(self) -> None:
        """Idempotent close."""
        if self._conn and self._conn.is_connected():
            self._conn.close()
            logger.info("MySQL connection closed")

    # ------------------------------------------------------------------
    # Public high-level helpers
    # ------------------------------------------------------------------
    def save_movie(self, movie_data: Dict) -> bool:
        """
        Insert or update a movie together with its genres.
        Returns True when *something* was committed (new movie or new genre link).
        """
        if not self._conn or not self._conn.is_connected():
            logger.error("No active MySQL connection")
            return False

        try:
            with self._conn.cursor() as cur:
                movie_id = self._upsert_movie(cur, movie_data)
                self._upsert_genres(cur, movie_id, movie_data["genres"])
            self._conn.commit()
            logger.info("Saved/updated movie '%s' with genres %s",
                        movie_data["name"], movie_data["genres"])
            return True
        except Error as exc:
            logger.exception("Error while saving movie: %s", exc)
            self._conn.rollback()
            return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _upsert_movie(self, cur, movie_data: Dict) -> int:
        """Insert or ignore movie; always return its primary key."""
        sql = """
        INSERT INTO movie
            (name, rating_kp, votes_kp, rating_rz, votes_rz,
             movie_date, country, director, url)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            name=VALUES(name),
            rating_kp=VALUES(rating_kp),
            votes_kp=VALUES(votes_kp),
            rating_rz=VALUES(rating_rz),
            votes_rz=VALUES(votes_rz),
            movie_date=VALUES(movie_date),
            country=VALUES(country),
            director=VALUES(director)
        """
        cur.execute(sql, (
            movie_data["name"],
            movie_data["rating_kp"],
            movie_data["votes_kp"],
            movie_data["rating_rz"],
            movie_data["votes_rz"],
            movie_data["movie_date"],
            movie_data["country"],
            movie_data["director"],
            movie_data["url"],
        ))
        if cur.lastrowid:                       # brand-new insert
            return cur.lastrowid
        cur.execute("SELECT id FROM movie WHERE url=%s", (movie_data["url"],))
        return cur.fetchone()[0]                # already existed

    def _upsert_genres(self, cur, movie_id: int, genres: Sequence[str]) -> None:
        """Insert genres and movie<->genre links (idempotent)."""
        for g in genres:
            cur.execute("INSERT IGNORE INTO genre (name) VALUES (%s)", (g,))
            cur.execute("SELECT id FROM genre WHERE name=%s", (g,))
            genre_id = cur.fetchone()[0]

            cur.execute(
                "INSERT IGNORE INTO movie_genre (movie_id, genre_id) VALUES (%s,%s)",
                (movie_id, genre_id)
            )

DEFAULT_DB_CONFIG: dict[str, str] = {
    "host": "localhost",
    "database": "home",
    "user": "root",
    "password": "mypwd1",
    "charset": "utf8mb4",
    "use_unicode": "True",
}


def build_db_client(overrides: dict[str, str] | None = None) -> RezkaMySQLClient:
    """
    Convenience factory:
    - without args → uses DEFAULT_DB_CONFIG
    - with overrides → merges them on top of defaults
    """
    cfg = DEFAULT_DB_CONFIG.copy()
    if overrides:
        cfg.update(overrides)
    return RezkaMySQLClient(cfg)            