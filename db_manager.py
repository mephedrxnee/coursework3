# db_manager.py
import psycopg2
from config import DB_CONFIG


class DBManager:
    """Класс для управления базой данных PostgreSQL."""

    def __init__(self):
        """Инициализация подключения к БД."""
        self.conn = psycopg2.connect(**DB_CONFIG)

    def close(self):
        """Закрывает соединение с БД."""
        self.conn.close()

    def create_tables(self):
        """Создает необходимые таблицы, если их нет."""
        with self.conn.cursor() as cur:
            cur.execute("""
                DROP TABLE IF EXISTS airplanes;
                DROP TABLE IF EXISTS countries;

                CREATE TABLE countries (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) UNIQUE NOT NULL
                );

                CREATE TABLE airplanes (
                    id SERIAL PRIMARY KEY,
                    callsign VARCHAR(50),
                    velocity FLOAT,
                    altitude FLOAT,
                    country_id INT REFERENCES countries(id)
                );
            """)
            self.conn.commit()

    def insert_data(self, country_name: str, airplanes_data: list[dict]):
        """Вставляет страну и связанные с ней самолеты."""
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO countries (name) VALUES (%s) ON CONFLICT (name) DO UPDATE SET name=EXCLUDED.name RETURNING id;",
                (country_name,)
            )
            country_id = cur.fetchone()[0]

            for plane in airplanes_data:
                cur.execute(
                    "INSERT INTO airplanes (callsign, velocity, altitude, country_id) VALUES (%s, %s, %s, %s);",
                    (plane['callsign'], plane['velocity'], plane['altitude'], country_id)
                )
            self.conn.commit()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Получает список всех стран и количество самолетов в их воздушных пространствах (JOIN)."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT c.name, COUNT(a.id) 
                FROM countries c
                LEFT JOIN airplanes a ON c.id = a.country_id
                GROUP BY c.name
                ORDER BY COUNT(a.id) DESC;
            """)
            return cur.fetchall()

    def get_all_aeroplanes(self) -> list[tuple]:
        """Получает список всех воздушных судов."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT callsign, velocity, altitude FROM airplanes;")
            return cur.fetchall()

    def get_avg_speed(self) -> float:
        """Получает среднюю скорость по самолетам."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT AVG(velocity) FROM airplanes;")
            result = cur.fetchone()[0]
            return round(result, 2) if result else 0.0

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Получает список самолетов, у которых скорость выше средней."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT callsign, velocity FROM airplanes 
                WHERE velocity > (SELECT AVG(velocity) FROM airplanes)
                ORDER BY velocity DESC;
            """)
            return cur.fetchall()

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Получает список самолетов, в позывном которых содержатся переданные символы."""
        with self.conn.cursor() as cur:
            search_pattern = f"%{keyword}%"
            cur.execute(
                "SELECT callsign, velocity FROM airplanes WHERE callsign ILIKE %s;",
                (search_pattern,)
            )
            return cur.fetchall()