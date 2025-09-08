https://github.com/SuperZombi/HdRezkaApi/blob/main/HdRezkaApi/search.py

-- mysql
SELECT 
    m.id, m.name AS movie_name, movie_date,
    m.rating_kp, m.rating_rz, m.votes_rz,
    GROUP_CONCAT(g.name ORDER BY g.name SEPARATOR ', ') AS genres
FROM movie m
LEFT JOIN movie_genre mg ON m.id = mg.movie_id
LEFT JOIN genre g ON mg.genre_id = g.id
WHERE NOT EXISTS (
    SELECT 1
    FROM movie_genre mg2
    JOIN genre g2 ON mg2.genre_id = g2.id
    WHERE mg2.movie_id = m.id
      AND g2.name IN ('Документальные')
)
GROUP BY m.id, m.name
ORDER BY rating_rz DESC;

-- postgres
SELECT 
    m.id, m.name AS movie_name, movie_date,
    m.rating_kp, m.rating_rz, m.votes_rz, m.url,
    STRING_AGG(g.name, ', ' ORDER BY g.name) AS genres
FROM movie m
LEFT JOIN movie_genre mg ON m.id = mg.movie_id
LEFT JOIN genre g ON mg.genre_id = g.id
WHERE NOT EXISTS (
    SELECT 1
    FROM movie_genre mg2
    JOIN genre g2 ON mg2.genre_id = g2.id
    WHERE mg2.movie_id = m.id
      AND g2.name IN ('Документальные')
)
GROUP BY m.id, m.name
ORDER BY rating_rz DESC;


update movie SET watched=true where id=164;
