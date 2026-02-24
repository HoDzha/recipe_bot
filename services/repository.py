"""
Модуль для работы с базой данных SQLite3.
Управляет сохранением, получением и удалением избранных рецептов.
"""
import sqlite3
import logging
from config import DB_NAME

logger = logging.getLogger(__name__)

class RecipeRepository:
    def __init__(self):
        """Инициализация подключения и создание таблиц, если их нет."""
        self.conn = sqlite3.connect(DB_NAME)
        self._create_table()

    def _create_table(self):
        """Создает таблицу favorites для хранения избранных рецептов."""
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS favorites (
                    user_id INTEGER,       -- ID пользователя Telegram
                    recipe_id TEXT,        -- ID рецепта из API
                    title TEXT,            -- Название (на русском)
                    rating INTEGER DEFAULT 0, -- Оценка пользователя (1-5)
                    video_url TEXT,        -- Ссылка на YouTube
                    source_url TEXT,       -- Ссылка на оригинал сайта
                    ingredients TEXT,      -- Состав блюда
                    summary TEXT,          -- Инструкция по приготовлению
                    PRIMARY KEY (user_id, recipe_id)
                )
            """)

    def add_favorite(self, user_id, recipe_id, title, rating, video_url=None, source_url=None, ingredients=None, summary=None):
        """Сохраняет или обновляет рецепт в базе данных."""
        try:
            with self.conn:
                self.conn.execute("""
                    INSERT OR REPLACE INTO favorites 
                    (user_id, recipe_id, title, rating, video_url, source_url, ingredients, summary) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (user_id, recipe_id, title, rating, video_url, source_url, ingredients, summary))
            logger.info(f"Рецепт '{title}' успешно сохранен для пользователя {user_id}")
        except Exception as e:
            logger.error(f"Ошибка при записи в БД: {e}")

    def get_favorites(self, user_id):
        """Возвращает список избранных рецептов пользователя, отсортированный по рейтингу."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT recipe_id, title, rating, video_url, source_url, ingredients, summary 
            FROM favorites 
            WHERE user_id = ? 
            ORDER BY rating DESC
        """, (user_id,))
        return cursor.fetchall()

    def remove_favorite(self, user_id, recipe_id):
        """Удаляет рецепт из избранного."""
        try:
            with self.conn:
                self.conn.execute("DELETE FROM favorites WHERE user_id = ? AND recipe_id = ?", (user_id, recipe_id))
            logger.info(f"Рецепт {recipe_id} удален из базы.")
        except Exception as e:
            logger.error(f"Ошибка при удалении из БД: {e}")