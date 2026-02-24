"""
Модуль конфигурации проекта.
Загружает переменные окружения из файла .env и предоставляет к ним доступ.
"""
import os
from dotenv import load_dotenv

# Загружаем переменные из .env в окружение
load_dotenv()

# Токен бота, полученный от @BotFather
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Имя файла базы данных SQLite
DB_NAME = os.getenv("DB_NAME", "recipes.db")