"""
db_postgres.py

All PostgreSQL-specific code lives here:
- connection handling
- SQL statements
- genre normalisation
"""

from __future__ import annotations
import logging
from typing import Dict, Optional, Sequence

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql, errors
from psycopg2 import IntegrityError
from psycopg2.errors import UniqueViolation, CheckViolation, ForeignKeyViolation

logger = logging.getLogger(__name__)


class RezkaPostgresClient:
    """
    Thin wrapper around psycopg2 that exposes only the
    operations needed by the scraper.
    """

    def __init__(self, config: Dict[str, str]) -> None:
        """
        Args:
            config: dict with keys host, database, user, password, port (optional)
        """
        self._cfg = config
        self._conn: Optional[psycopg2.extensions.connection] = None

    # ------------------------------------------------------------------
    # Connection helpers
    # ------------------------------------------------------------------
    def connect(self) -> bool:
        try:
            print("XX self      =", type(self))          
            print("XX self._cfg =", type(self._cfg), self._cfg)            
            self._conn = psycopg2.connect(cursor_factory=RealDictCursor, **self._cfg)
            logger.info("PostgreSQL connection established")
            return True
        except psycopg2.Error as exc:
            logger.error("PostgreSQL connection failed: %s", exc)
            return False
    
    def close(self) -> None:
        """Idempotent close."""
        if self._conn and not self._conn.closed:
            self._conn.close()
            logger.info("PostgreSQL connection closed")

    # ------------------------------------------------------------------
    # Public high-level helpers
    # ------------------------------------------------------------------
    def save_movie(self, movie_data: Dict) -> bool:
        """
        Insert or update a movie together with its genres.
        Returns True when *something* was committed (new movie or new genre link).
        """
        if not self._conn or self._conn.closed:
            logger.error("No active PostgreSQL connection")
            return False

        try:
            with self._conn.cursor() as cur:
                movie_id = self._upsert_movie(cur, movie_data)
                self._upsert_genres(cur, movie_id, movie_data["genres"])
            self._conn.commit()
            logger.info("Saved/updated movie '%s' with genres %s",
                        movie_data["name"], movie_data["genres"])
            return True
        except UniqueViolation as univ:
            logger.error("UniqueViolation while saving movie: %s. Error: %s", movie_data["name"], univ)
            self._conn.rollback()
            if 'movie_url_key' in str(univ):
                return False
            raise
        # except psycopg2.Error as exc:
        #     logger.exception("Error while saving movie: %s", exc)
        #     self._conn.rollback()
        #     return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _upsert_movie(self, cur, movie_data: Dict) -> int:
        """Insert or update movie; always return its primary key."""
        stmt = """
        INSERT INTO movie (
            name, rating_kp, votes_kp, rating_rz, votes_rz,
            movie_date, country, director, url
        ) VALUES (%(name)s, %(rating_kp)s, %(votes_kp)s, %(rating_rz)s,
                  %(votes_rz)s, %(movie_date)s, %(country)s,
                  %(director)s, %(url)s)
        RETURNING id
        """
        # ON CONFLICT (url) DO UPDATE
        #     SET name         = EXCLUDED.name,
        #         rating_kp    = EXCLUDED.rating_kp,
        #         votes_kp     = EXCLUDED.votes_kp,
        #         rating_rz    = EXCLUDED.rating_rz,
        #         votes_rz     = EXCLUDED.votes_rz,
        #         movie_date   = EXCLUDED.movie_date,
        #         country      = EXCLUDED.country,
        #         director     = EXCLUDED.director

        cur.execute(stmt, movie_data)
        return cur.fetchone()["id"]

    def _upsert_genres(self, cur, movie_id: int, genres: Sequence[str]) -> None:
        """Insert genres and movie<->genre links (idempotent)."""
        for g in genres:
            cur.execute(
                "INSERT INTO genre (name) VALUES (%s) ON CONFLICT DO NOTHING",
                # "INSERT INTO genre (name) VALUES (%s)",
                (g,)
            )
            cur.execute("SELECT id FROM genre WHERE name = %s", (g,))
            genre_id = cur.fetchone()["id"]

            cur.execute(
                # "INSERT INTO movie_genre (movie_id, genre_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                "INSERT INTO movie_genre (movie_id, genre_id) VALUES (%s, %s)",
                (movie_id, genre_id)
            )


DEFAULT_DB_CONFIG: Dict[str, str] = {
    "host":     "aws-1-us-west-1.pooler.supabase.com",
    "database": "postgres",    
    "user":     "postgres.gpqpeinphwcvmbaseizm",
    "password": "mypwd1",
    "port":     "5432",
}


def build_db_client(overrides: Optional[Dict[str, str]] = None) -> RezkaPostgresClient:
    """
    Convenience factory:
    - without args → uses DEFAULT_DB_CONFIG
    - with overrides → merges them on top of defaults
    """
    cfg = DEFAULT_DB_CONFIG.copy()
    if overrides:
        cfg.update(overrides)
    return RezkaPostgresClient(cfg)