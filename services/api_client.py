"""
Модуль для взаимодействия с TheMealDB API и перевода контента.
"""
import httpx
import logging
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)


class RecipeAPI:
    def __init__(self):
        # Используем открытый тестовый ключ "1"
        self.base_url = "https://www.themealdb.com/api/json/v1/1"
        # Переводчик: с любого на английский (для API) и с английского на русский (для пользователя)
        self.translator_en = GoogleTranslator(source='auto', target='en')
        self.translator_ru = GoogleTranslator(source='en', target='ru')

    def _parse_ingredients(self, meal):
        """
        Собирает ингредиенты и их пропорции из разрозненных полей API.
        В TheMealDB ингредиенты идут полями strIngredient1...20.
        """
        ings = []
        for i in range(1, 21):
            ing = meal.get(f"strIngredient{i}")
            meas = meal.get(f"strMeasure{i}")
            if ing and ing.strip():
                ings.append(f"{ing} ({meas})")
        return "\n".join(ings)

    async def search_recipes(self, query):
        """Поиск рецептов по названию с автоматическим переводом."""
        try:
            # Переводим запрос пользователя на английский для API
            q_en = self.translator_en.translate(query)
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{self.base_url}/search.php", params={"s": q_en})
                meals = resp.json().get("meals")
                if not meals: return []

                results = []
                for m in meals[:3]:  # Ограничиваем выдачу 3 результатами
                    results.append({
                        "id": m["idMeal"],
                        "title": self.translator_ru.translate(m["strMeal"]),
                        "title_en": m["strMeal"],
                        "image": m["strMealThumb"],
                        "ingredients": self.translator_ru.translate(self._parse_ingredients(m)),
                        # Краткое превью инструкции (первые 400 символов)
                        "summary": self.translator_ru.translate(m["strInstructions"][:400] + "..."),
                        "video_url": m.get("strYoutube"),
                        "source_url": m.get("strSource")
                    })
                return results
        except Exception as e:
            logger.error(f"Ошибка при поиске в API: {e}")
            return []

    async def get_full_recipe_by_id(self, r_id):
        """Получает полную информацию о рецепте по его уникальному ID для сохранения в БД."""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{self.base_url}/lookup.php", params={"i": r_id})
                m = resp.json()["meals"][0]
                return {
                    "title": self.translator_ru.translate(m["strMeal"]),
                    "ingredients": self.translator_ru.translate(self._parse_ingredients(m)),
                    "summary": self.translator_ru.translate(m["strInstructions"]),
                    "source_url": m.get("strSource"),
                    "video_url": m.get("strYoutube")
                }
        except Exception as e:
            logger.error(f"Ошибка при получении данных по ID {r_id}: {e}")
            return None