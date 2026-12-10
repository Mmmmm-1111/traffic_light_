import sqlite3
import random
from datetime import datetime, timedelta


class TrafficDatabase:
    def __init__(self, db_name="traffic.db"):
        self.db_name = db_name
        self.create_tables()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def create_tables(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS work_modes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mode_name TEXT NOT NULL UNIQUE,
                    description TEXT
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS traffic_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    car_detected INTEGER NOT NULL,
                    ped_request INTEGER NOT NULL,
                    active_phase TEXT NOT NULL,
                    mode_id INTEGER NOT NULL,
                    FOREIGN KEY (mode_id) REFERENCES work_modes (id)
                )
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO work_modes (id, mode_name, description)
                VALUES (1, 'Автоматический', 'Циклическое переключение и обработка датчиков')
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO work_modes (id, mode_name, description)
                VALUES (2, 'Ручной', 'Переключение фаз оператором с сохранением блокировок')
            """)
            conn.commit()

    def fill_random_data(self, count=25):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM traffic_logs")
            base_time = datetime.now() - timedelta(minutes=count * 2)
            phases = [
                "Фаза 1: Авто Зеленый | Пешеход Красный",
                "Фаза 2: Авто Желтый | Пешеход Красный",
                "Фаза 3: Авто Красный | Пешеход Зеленый"
            ]
            for i in range(count):
                record_time = (base_time + timedelta(minutes=i * 2)).strftime("%Y-%m-%d %H:%M:%S")
                car_detected = random.choice([0, 1])
                ped_request = random.choice([0, 1])
                if ped_request == 1 and car_detected == 0:
                    phase = phases[2]
                else:
                    phase = random.choice(phases)
                cursor.execute("""
                    INSERT INTO traffic_logs (timestamp, car_detected, ped_request, active_phase, mode_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (record_time, car_detected, ped_request, phase, 1))
            conn.commit()

    def get_all_logs(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.id, t.timestamp, t.car_detected, t.ped_request, t.active_phase, m.mode_name
                FROM traffic_logs t
                JOIN work_modes m ON t.mode_id = m.id
                ORDER BY t.id ASC
            """)
            return cursor.fetchall()

    def add_new_record(self, car_detected, ped_request, active_phase, mode_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO traffic_logs (timestamp, car_detected, ped_request, active_phase, mode_id)
                VALUES (?, ?, ?, ?, ?)
            """, (now, int(car_detected), int(ped_request), active_phase, mode_id))
            conn.commit()
