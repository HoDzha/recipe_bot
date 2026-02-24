"""
Главный модуль бота. Регистрация хендлеров и запуск polling.
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from config import BOT_TOKEN
from services.repository import RecipeRepository
from services.api_client import RecipeAPI

# Настройка вывода логов в консоль
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")

# Инициализация объектов бота и слоев логики
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db = RecipeRepository()
api = RecipeAPI()


# --- КЛАВИАТУРЫ ---

def main_kb():
    """Нижняя клавиатура главного меню."""
    b = ReplyKeyboardBuilder()
    b.button(text="🔍 Поиск рецептов")
    b.button(text="⭐ Мои рецепты")
    return b.as_markup(resize_keyboard=True)


def recipe_kb(r_id):
    """Кнопка 'В избранное' под каждым найденным рецептом."""
    b = InlineKeyboardBuilder()
    b.button(text="❤️ В избранное", callback_data=f"save_{r_id}")
    return b.as_markup()


def stars_kb(r_id):
    """Клавиатура для выбора рейтинга (1-5 звезд)."""
    b = InlineKeyboardBuilder()
    for i in range(1, 6):
        b.button(text="⭐" * i, callback_data=f"rate_{r_id}_{i}")
    b.adjust(1)
    return b.as_markup()


# --- ОБРАБОТЧИКИ СООБЩЕНИЙ ---

@dp.message(Command("start"))
async def cmd_start(m: types.Message):
    """Приветственное сообщение при команде /start."""
    await m.answer("Добро пожаловать в кулинарный бот! Используйте меню ниже для поиска.", reply_markup=main_kb())


@dp.message(F.text == "🔍 Поиск рецептов")
async def ask_search(m: types.Message):
    """Реакция на кнопку поиска."""
    await m.answer("Введите название блюда (на русском или английском):")


@dp.message(F.text == "⭐ Мои рецепты")
async def show_favs(m: types.Message):
    """Вывод списка избранного из базы данных SQLite."""
    favs = db.get_favorites(m.from_user.id)
    if not favs:
        return await m.answer("Ваш список избранного пуст.")

    for r_id, title, rate, video, source, ing, summ in favs:
        txt = f"{'⭐' * rate} | *{title}*\n\n🛒 *Состав:*\n{ing}\n\n📝 *Инструкция:*\n{summ}"
        if source: txt += f"\n\n🔗 [Сайт]({source})"
        if video: txt += f"\n🎬 [Видео]({video})"

        kb = InlineKeyboardBuilder()
        kb.button(text="🗑️ Удалить", callback_data=f"del_{r_id}")
        await m.answer(txt, parse_mode="Markdown", reply_markup=kb.as_markup())


@dp.message()
async def search(m: types.Message):
    """Обработка текстового запроса для поиска рецепта."""
    if m.text in ["🔍 Поиск рецептов", "⭐ Мои рецепты"]: return

    status = await m.answer("🕵️ Ищу рецепты...")
    res = await api.search_recipes(m.text)
    await status.delete()

    if not res:
        return await m.answer("Ничего не найдено. Попробуйте упростить запрос.")

    for r in res:
        txt = f"🥗 *{r['title']}*\n\n🛒 *Состав:*\n{r['ingredients']}\n\n📝 *Инфо:*\n{r['summary']}"
        if r['source_url']: txt += f"\n\n🔗 [Сайт]({r['source_url']})"
        if r['video_url']: txt += f"\n🎬 [Видео]({r['video_url']})"

        await m.answer_photo(r['image'], caption=txt[:1024], parse_mode="Markdown", reply_markup=recipe_kb(r['id']))


# --- ОБРАБОТКА ИНЛАЙН-КНОПОК ---

@dp.callback_query(F.data.startswith("save_"))
async def save_init(cb: types.CallbackQuery):
    """Этап 1: Нажатие кнопки 'В избранное'. Бот предлагает выбрать рейтинг."""
    r_id = cb.data.split("_")[1]
    await cb.message.reply("На сколько звезд оцените это блюдо?", reply_markup=stars_kb(r_id))
    await cb.answer()


@dp.callback_query(F.data.startswith("rate_"))
async def save_final(cb: types.CallbackQuery):
    """Этап 2: Сохранение рецепта в БД после выбора рейтинга."""
    _, r_id, rate = cb.data.split("_")
    # Получаем полные данные из API, чтобы в БД не попал обрезанный текст превью
    data = await api.get_full_recipe_by_id(r_id)

    if data:
        db.add_favorite(
            cb.from_user.id, r_id, data['title'], int(rate),
            data['video_url'], data['source_url'], data['ingredients'], data['summary']
        )
        await cb.message.edit_text(f"✅ Рецепт '{data['title']}' успешно сохранен!")
    else:
        await cb.message.edit_text("❌ Произошла ошибка при сохранении данных.")
    await cb.answer()


@dp.callback_query(F.data.startswith("del_"))
async def delete(cb: types.CallbackQuery):
    """Удаление рецепта из избранного по кнопке 🗑️."""
    r_id = cb.data.split("_")[1]
    db.remove_favorite(cb.from_user.id, r_id)
    await cb.message.delete()
    await cb.answer("Удалено")


# --- ЗАПУСК ---
if __name__ == "__main__":
    try:
        asyncio.run(dp.start_polling(bot))
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен вручную.")