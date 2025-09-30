# Требуется aiogram 3.x
# pip install -U aiogram
# Запуск: python3 bot.py

import asyncio
import logging
from typing import List

from collections import defaultdict
from aiogram.exceptions import TelegramNetworkError

from db import *

from admin import *

async def main():
    await init_db()
    # запускаем бота

import sqlite3

conn = sqlite3.connect("bot.db")
cur = conn.cursor()

# добавляем колонку status со значением по умолчанию 'new'
# cur.execute("ALTER TABLE orders ADD COLUMN status TEXT DEFAULT 'new'")
conn.commit()
conn.close()

# user_id -> {(cat_key, item_id): qty}
CARTS: dict[int, dict[tuple, int]] = defaultdict(lambda: defaultdict(int))
USER_MESSAGES: dict[int, list[int]] = defaultdict(list)

from aiogram.exceptions import TelegramBadRequest
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    Message, CallbackQuery
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

# ====== ТОКЕН (ЗАМЕНИ НА СВОЙ) ======
API_TOKEN = "8286981929:AAGB1Tvls2J6h5iKlX5yHJC3UsHBkAUMs1Q"

# ====== CHAT ID GROUP ORDERS ======

ORDERS_CHAT_ID = "-4962703070"

# ======= КОНФИГ КОМПАНИИ =======
COMPANY_PHONE = "+966546513922"
COMPANY_NAME = "Saudia Karvoni"
COMPANY_TELEGRAM = "@karvon_ksa"  # отображаемый ник (в тексте даём ссылку)

# ======= КАТАЛОГ ТОВАРОВ =======
PRODUCTS = {
    "meat": {
        "title": "🥩 Go‘sht turlari",
        "items": {
            "ot": {"name": "🐎 Ot",
                   "price": 45,
                   "desc": "Kazi go'sht. 1 dona ~ 300g.",
                   "photo": "https://i.ibb.co/MyvVk1PH/kazi.jpg"},
            "qoy": {"name": "🐑 Qo‘y", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "mol": {"name": "🐄 Mol", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "kolbasa": {
                "name": "🥩 Kolbasa kapchoniy",
                "price": 35,
                "desc": "Rozmetov Kolbas. 1 dona ~ 500g.",
                "photo": "https://i.ibb.co/WvL1VYqn/kolbasa.jpg"
            },
            "sosiska": {"name": "🌭 Sosiska", 
                        "price": 30,
                        "desc": "Rozmetova egerskiy sosiska 700 g ±20 g – 30 riyal",
                        "photo": "https://i.ibb.co/RGYrWN7k/Photoroom-20250918-004027.jpg"},
            "oxotnichiy": {"name": "🌭 Oxotnichiy sosiska", 
                           "price" : 0,
                           "desc": "Tez orada kelib qoladi..."},
        }
    },
    "grains": {
        "title": "🌾 Don mahsulotlari",
        "items": {
            "alanga": {"name": "🍚 Guruch (Alanga)", 
                       "price": 20,
                       "desc": "Guruch alanga 1kg ~ 20 riyal",
                       "photo": "https://i.ibb.co/svYwkZqv/IMG-3206.jpg"},
            "lazer": {"name": "🍚 Gurunch (Lazer)", 
                      "price": 25,
                      "desc": "Guruch lazer 1kg ~ 25 riyal",
                      "photo": "https://i.ibb.co/4ZyD68Bz/IMG-3205.jpg"
                      },
            "devzira": {"name": "🍚 Gurunch (Devzira)", "price": 28000},
            "grechka": {"name": "🌾 Grechka", 
                        "price": 18,
                        "desc": "Grechka 1kg ~ 18 riyal",
                        "photo": "https://i.ibb.co/Y7bqkHCc/IMG-3208.jpg"},
            "mosh": {"name": "🌱 Mosh", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "perlovka": {"name": "🌾 Perlovka", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "mannaya": {"name": "🥣 Mannaya kasha", "price": 0, "desc": "Tez orada kelib qoladi..."},
        }
    },
    "dryfruits": {
        "title": "🍇 Quruq mevalar",
        "items": {
            "yongoq": {"name": "🌰 Yong‘oq", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "magiz": {"name": "🍇 Mag‘iz", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "keshyu": {"name": "🥜 Keshyu", "price": 0, "desc": "Tez orada kelib qoladi..."},
        }
    },
    "vegetables": {
        "title": "🥕 Sabzavotlar",
        "items": {
            "sariq_sabzi": {"name": "🥕 Sariq sabzi", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "bolgarskiy": {"name": "🫑 Bolgarskiy", "price": 0, "desc": "Tez orada kelib qoladi..."},
        }
    },
    "dough": {
        "title": "Un mahsulotlari (Hamrlar)",
        "items": {
            "somsa": {"name": "🥟 Somsa", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "qatlama": {"name": "🥟 Qatlama", "price": 0, "desc": "Tez orada kelib qoladi..."},
            "shilpildoq": {
                "name": "🥟 Shilpildoq",
                "price": 12,
                "desc": "Shilpildoq(Beshbarmoq) xamiri 1 dona ~ 400g",
                "photo": "https://i.ibb.co/NgbmG7qL/shilpildoq.jpg"
            },
            "lapsha": {
                "name": "lapsha",
                "price": 12,
                "desc": "Nilufar Funchoza Lapsha",
                "photo": "https://i.ibb.co/GBFYMx3/Photoroom-20250913-150305.jpg"
            }
        }
    },
    "dairy": {
        "title": "Sut mahsulotlari",
        "items": {
            "sir_xanskiy": {"name": "🧀 Sir xanskiy", 
                            "price": 40,
                            "desc": "Sir xanskiy 900g +-10g ~ 40 riyal",
                            "photo": "https://i.ibb.co/ccDftmjD/Photoroom-20250913-151218.jpg"},
            # "sir": {"name": "🧀 Sir", "price": 32000},
            "sgushenka": {"name": "🥫 Sgushennoe moloko", "price": 0, "desc": "Tez orada kelib qoladi..."},
        }
    },
    "ermak": {
        "title": "Ermak mahsulotlari",
        "subcategories": {
            "pistalar": {
                "title": "Pistalar",
                "items": {
                    "ermak_pista_tuzli_100g": {
                        "name": "Ermak pista 100g",
                        "price": 8,
                        "desc": "Ermak tuzlangan pista 100g",
                        "photo": "https://i.ibb.co/gMzyfFm9/pista_ermak_100g.jpg"
                    },
                    "ermak_pista_tuzli_160g": {
                        "name": "Ermak pista 160g",
                        "price": 11,
                        "desc": "Ermak tuzlangan pista 160g",
                        "photo": "https://i.ibb.co/Z6fZmqZj/pista_ermak_160g.jpg",
                    },
                    "ermak_pista_tuzsiz_100g": {
                        "name": "Ermak pista 100g tuzsiz",
                        "price": 8,
                        "desc": "Ermak pista 100g tuzsiz",
                        "photo": "https://i.ibb.co/vxgH1Dgx/pista_ermak_100g_tuzsiz.jpg"

                    }
                }
            }
        }
    }
}


# ======= УТИЛИТЫ =======

def register_admin_handlers(dp):
    from admin import admin_change_status
    dp.callback_query.register(admin_change_status, F.data.startswith("admin:"))

def fmt_sum(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " SAR"

def chunk_list(lst: List, n: int) -> List[List]:
    """Разбить список на списки длины n"""
    return [lst[i:i+n] for i in range(0, len(lst), n)]

def get_item(cat_key: str, item_id: str):
    """
    Возвращает словарь товара, независимо от того, лежит он в category.items
    или в category.subcategories[*].items.
    """
    cat = PRODUCTS.get(cat_key)
    if not cat:
        return None
    # direct items
    items = cat.get("items", {})
    if item_id in items:
        return items[item_id]
    # search subcategories
    for sub in cat.get("subcategories", {}).values():
        for iid, it in sub.get("items", {}).items():
            if iid == item_id:
                return it
    return None

def cart_total_text(cart: dict) -> str:
    if not cart:
        return "🧺 Savat bo‘sh."
    lines = ["🧺 Savatingiz:"]
    total = 0
    for (cat_key, item_id), qty in cart.items():
        item = get_item(cat_key, item_id)
        if not item:
            name = f"{item_id}"
            price = 0
            desc = ""
        else:
            name = item.get("name", item_id)
            price = item.get("price", 0)
            desc = item.get("desc", "")
        s = price * qty
        total += s
        line = f"• {name} — {fmt_sum(price)} × {qty} = {fmt_sum(s)}"
        if desc:
            line += f"\n  📄 {desc}"
        lines.append(line)
    lines.append(f"\nJami: {fmt_sum(total)}")
    return "\n".join(lines)



def build_subcategories_kb(cat_key: str) -> InlineKeyboardMarkup:
    category = PRODUCTS[cat_key]
    buttons = []
    for sub_key, sub in category.get("subcategories", {}).items():
        buttons.append([InlineKeyboardButton(
            text=sub["title"],
            callback_data=f"open_sub:{cat_key}:{sub_key}"
        )])
    # кнопка назад
    buttons.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back:cats")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_categories_kb() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="🥩 Go‘sht", callback_data="cat:meat"),
            InlineKeyboardButton(text="🌾 Don mahsulotlari", callback_data="cat:grains"),
        ],
        [
            InlineKeyboardButton(text="🍇 Quruq mevalar", callback_data="cat:dryfruits"),
            InlineKeyboardButton(text="🥕 Sabzavotlar", callback_data="cat:vegetables"),
        ],
        [
            InlineKeyboardButton(text="Un mahsulotlari", callback_data="cat:dough"),
            InlineKeyboardButton(text="Sut mahsulotlari", callback_data="cat:dairy"),
        ],
        [
            InlineKeyboardButton(text="Ermak mahsulotlari", callback_data="cat:ermak")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def build_products_kb(cat_key: str) -> InlineKeyboardMarkup:
    # предполагается, что эту функцию вызывают только для категорий с items (без subcategories)
    items = PRODUCTS[cat_key].get("items", {})
    btns = []

    item_buttons = [
        InlineKeyboardButton(text=f"🛒 {data['name']}", callback_data=f"add:{cat_key}:{item_id}")
        for item_id, data in items.items()
    ]
    for row in chunk_list(item_buttons, 2):
        btns.append(row)
    btns.append([
        InlineKeyboardButton(text="🧺 Savatni ko‘rish", callback_data="cart:view"),
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back:cats"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=btns)

def build_cart_kb(has_items: bool) -> InlineKeyboardMarkup:
    rows = []
    if has_items:
        rows.append([
            InlineKeyboardButton(text="✏️ Buyurtmani tahrirlash", callback_data="cart:edit"),
            InlineKeyboardButton(text="✅ Buyurtmani tasdiqlash", callback_data="cart:confirm"),
        ])
        rows.append([InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="cart:clear")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back:cats")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def build_cart_edit_kb(cart: dict) -> InlineKeyboardMarkup:
    rows = []
    for (cat_key, item_id), qty in cart.items():
        item = get_item(cat_key, item_id)
        name = item.get("name", item_id) if item else item_id
        photo = item.get("photo")
        rows.append([
            InlineKeyboardButton(text=f"➖", callback_data=f"cart:dec:{cat_key}:{item_id}"),
            InlineKeyboardButton(text=f"{name} ×{qty}", callback_data="noop"),
            InlineKeyboardButton(text=f"➕", callback_data=f"cart:inc:{cat_key}:{item_id}")
        ])
    rows.append([
        InlineKeyboardButton(text="🗑 Hammasini o‘chirish", callback_data="cart:clear"),
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back:view_cart"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)




def payment_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💵 Naqd pul (yetkazilganda)", callback_data="pay:cash")],
        [InlineKeyboardButton(text="💳 Online to‘lov (Visa)", callback_data="pay:online")],
    ])

# ======= ТЕКСТОВЫЕ КЛАВИАТУРЫ =======
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🛍 Mahsulotlar menyusi")],
        [KeyboardButton(text="📦 Mening buyurtmalarim")],
        [KeyboardButton(text="📋 Savatni ko‘rish")],
        [KeyboardButton(text="🚚 Yetkazib berish haqida ma’lumot")],
        [KeyboardButton(text="ℹ️ Biz haqimizda")],
        [KeyboardButton(text="📞 Aloqa")],
    ],
    resize_keyboard=True
)

contact_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="☎️ Telefon raqamni yuborish", request_contact=True)],
        [KeyboardButton(text="⬅️ Bekor qilish va orqaga")],
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

# ======= ХРАНЕНИЕ В ПАМЯТИ (временное) =======
# CARTS: dict[int, dict[tuple, int]] = {}  # user_id -> { (cat_key, item_id): qty }

class Checkout(StatesGroup):
    address = State()
    phone = State()
    comment = State() 
    payment = State()


class OrderData:
    def __init__(self):
        self.address = None
        self.phone = None
        self.payment = None

ORDER_TMP: dict[int, OrderData] = {}

# ======= DISPATCHER & STORAGE =======
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
register_admin_handlers(dp)


# ======= HELPERS =======
async def safe_edit_message(callback: CallbackQuery, text: str, reply_markup=None):
    """
    Пытаемся корректно отредактировать сообщение, поддерживая:
      - текстовые сообщения -> edit_text
      - медиа-сообщения (photo/video/document/animation/...) -> edit_caption
    Если редактирование невозможно (например, message удалено или нет текста/подписи), —
    удаляем старое сообщение (если можем) и отправляем новое.
    """
    msg = callback.message
    try:
        has_media = bool(
            getattr(msg, "photo", None)
            or getattr(msg, "video", None)
            or getattr(msg, "document", None)
            or getattr(msg, "animation", None)
            or getattr(msg, "sticker", None)
        )

        if has_media:
            await msg.edit_caption(caption=text, reply_markup=reply_markup)
        else:
            await msg.edit_text(text, reply_markup=reply_markup)

    except TelegramBadRequest:
        try:
            await msg.delete()
        except Exception:
            pass
        new_msg = await callback.message.answer(text, reply_markup=reply_markup)
        # Сохраняем для последующего удаления
        USER_MESSAGES[callback.from_user.id].append(new_msg.message_id)


# ======= ХЕНДЛЕРЫ =======

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🇺🇿 Assalomu alaykum va xush kelibs",
        reply_markup=main_menu
    )

# Показать категории
@dp.message(F.text == "🛍 Mahsulotlar menyusi")
async def show_categories(message: Message):
    try:
        await message.answer(
            "🛍 Kategoriyani tanlang:",
            reply_markup=build_categories_kb(),
            timeout=20  # vaqtni uzaytiramiz
        )
    except TelegramNetworkError:
        await message.answer("⚠️ Tarmoqda xatolik yuz berdi. Iltimos, qayta urinib ko‘ring.")

# Кнопка "Мои заказы"
@dp.message(F.text == "📦 Mening buyurtmalarim")
async def my_orders_button(message: Message):
    user_id = message.from_user.id
    orders = get_orders(user_id)  # список словарей, напр. [{"id":1, "items":"...", ...}, ...]

    if not orders:
        await message.answer("📦 Sizning buyurtmalaringiz hali yo‘q.")
        return

    buttons = []
    for ord in orders[:10]:  # последние 10 заказов
        order_id = ord.get("id")  # берём ID по ключу
        created_at = ord.get("created_at", "").split(" ")[0]

        if not order_id:
            continue  # пропускаем, если нет ID

        buttons.append([
            InlineKeyboardButton(
                text=f"Buyurtma #{order_id} ({created_at})",
                callback_data=f"order:view:{order_id}"
            )
        ])

    if not buttons:
        await message.answer("📦 Sizning buyurtmalaringiz hali yo‘q.")
        return

    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("📦 Sizning buyurtmalaringiz:", reply_markup=kb)

# Показ корзины (кнопка в главное меню)
@dp.message(F.text == "📋 Savatni ko‘rish")
async def view_cart(message: Message, bot: Bot):
    user_id = message.from_user.id
    cart = CARTS.get(user_id, {})

    if not cart:
        await message.answer("🧺 Savat bo‘sh.", reply_markup=build_cart_kb(False))
        return

    # Отправляем текст с суммой
    await message.answer(cart_total_text(cart), reply_markup=build_cart_kb(True))
    



# Доставка
@dp.message(F.text == "🚚 Yetkazib berish haqida ma’lumot")
async def delivery_info(message: Message):
    await message.answer(
        "🚚 Yetkazib berish:\n"
        "• Shahar ichida: 1–3 soat\n"
        "• Tumanlarga: kelishuv asosida\n"
        "• 200 000 so‘mdan yuqori buyurtmalarga — bepul yetkazib berish"
    )

# О компании
@dp.message(F.text == "ℹ️ Biz haqimizda")
async def about(message: Message):
    await message.answer(
        "ℹ️ Saudia Karvoni — sifatli oziq-ovqat va maishiy mahsulotlar online do‘koni.\nTelegram kanalimiz @\nInstagram @"
    )

# Контакты
@dp.message(F.text == "📞 Aloqa")
async def contact_us(message: Message, bot: Bot):
    await bot.send_contact(
        chat_id=message.chat.id,
        phone_number=COMPANY_PHONE,
        first_name=COMPANY_NAME
    )
    await message.answer(
        f"📩 Telegram orqali bog‘lanish: [{COMPANY_TELEGRAM}](https://t.me/{COMPANY_TELEGRAM.strip('@')})",
        parse_mode="Markdown"
    )

# Открыть категорию
@dp.callback_query(F.data.startswith("cat:"))
async def open_category(callback: CallbackQuery):
    cat_key = callback.data.split(":", 1)[1]
    if cat_key not in PRODUCTS:
        await callback.answer("Kategoriya topilmadi.", show_alert=True)
        return

    category = PRODUCTS[cat_key]
    # если есть подкатегории — показать их, иначе — показать товары
    if "subcategories" in category:
        await safe_edit_message(callback, f"{category['title']}:", reply_markup=build_subcategories_kb(cat_key))
    else:
        title = category["title"]
        await safe_edit_message(callback, f"{title}:", reply_markup=build_products_kb(cat_key))
    await callback.answer()

# Открыть подкатегорию (например: Pistalar) — отправляем все товары внутри
@dp.callback_query(F.data.startswith("open_sub:"))
async def open_subcategory(callback: CallbackQuery):
    _, cat_key, sub_key = callback.data.split(":")
    sub = PRODUCTS.get(cat_key, {}).get("subcategories", {}).get(sub_key)

    if not sub:
        await callback.answer("Podkategoriya topilmadi.", show_alert=True)
        return

    items = sub.get("items", {})
    if not items:
        await callback.answer("Bu bo‘limda mahsulotlar yo‘q.", show_alert=True)
        return

    for item_id, item in items.items():
        text = f"🛒 {item['name']}\n💰 Narxi: {fmt_sum(item['price'])}"
        if 'desc' in item:
            text += f"\n\n📄 Tavsif: {item['desc']}"

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Savatga qo‘shish", callback_data=f"confirm_add:{cat_key}:{item_id}"),
             InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat:{cat_key}")]
        ])

        if 'photo' in item:
            msg = await callback.message.answer_photo(photo=item['photo'], caption=text, reply_markup=kb)
        else:
            msg = await callback.message.answer(text, reply_markup=kb)

        USER_MESSAGES[callback.from_user.id].append(msg.message_id)

    await callback.answer()


# Показ карточки товара (для категорий с items)
@dp.callback_query(F.data.startswith("add:"))
async def show_product_card(callback: CallbackQuery):
    _, cat_key, item_id = callback.data.split(":")
    item = get_item(cat_key, item_id)
    if not item:
        await callback.answer("Mahsulot topilmadi.", show_alert=True)
        return

    text = f"🛒 {item['name']}\n💰 Narxi: {fmt_sum(item['price'])}"
    if 'desc' in item:
        text += f"\n\n📄 Tavsif: {item['desc']}"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ Savatga qo‘shish", callback_data=f"confirm_add:{cat_key}:{item_id}"),
            InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat:{cat_key}")
        ]
    ])

    if 'photo' in item:
        msg = await callback.message.answer_photo(photo=item['photo'], caption=text, reply_markup=kb)
    else:
        msg = await callback.message.answer(text, reply_markup=kb)

    # сохраняем message_id
    USER_MESSAGES[callback.from_user.id].append(msg.message_id)

# Добавление товара в корзину
@dp.callback_query(F.data.startswith("confirm_add:"))
async def confirm_add(callback: CallbackQuery):
    _, cat_key, item_id = callback.data.split(":")
    user_id = callback.from_user.id

    # Просто увеличиваем количество товара

    special_items = {
        "qoy", "mol", "oxotnichiy", "mosh", "perlovka", "mannaya",
        "yongoq", "magiz", "keshyu", "sariq_sabzi", "bolgarskiy",
        "somsa", "qatlama", "sgushenka"
    }

    if item_id in special_items:
        # Просто сообщение, без добавления в корзину
        await callback.bot.send_message(user_id, "ℹ️ Bu mahsulotdan yo‘q... Tez orada kelib qoladi, boglanish uchun: @karvon_ksa")

        try:
            await callback.message.delete()
        except Exception:
            pass
        return

    # Удаляем карточку товара
    try:
        await callback.message.delete()
    except:
        pass

    CARTS[user_id][(cat_key, item_id)] += 1    
    await callback.answer("➕ Mahsulot savatga qo‘shildi!")



    # Удаляем карточку товара (если присутствует) — делаем в конце, чтобы не мешать отправке сообщений
    try:
        await callback.message.delete()
    except Exception:
        pass
    
# Просмотр корзины (inline)
@dp.callback_query(F.data == "cart:view")
async def cart_view_inline(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    cart = CARTS[user_id] 
    await safe_edit_message(callback, cart_total_text(cart), reply_markup=build_cart_kb(bool(cart)))
    await callback.answer()

# Редактирование корзины — показать список и кнопки удаления
@dp.callback_query(F.data == "cart:edit")
async def cart_edit(callback: CallbackQuery):
    user_id = callback.from_user.id
    cart = CARTS[user_id] 

    if not cart:
        await callback.answer("Savat bo‘sh.", show_alert=True)
        return

    lines = ["✏️ Buyurtmani tahrirlash:"]
    for (cat_key, item_id), qty in cart.items():
        item = get_item(cat_key, item_id)
        name = item.get("name", item_id) if item else item_id
        lines.append(f"• {name} × {qty}")

    kb = build_cart_edit_kb(cart)
    await safe_edit_message(callback, "\n".join(lines), reply_markup=kb)
    await callback.answer()


# Удалить один товар по кнопке (cat_key:item_id)
@dp.callback_query(F.data.startswith("cart:rem:"))
async def cart_remove_one(callback: CallbackQuery):
    _, _, cat_key, item_id = callback.data.split(":")
    user_id = callback.from_user.id
    cart = CARTS[user_id] 
    key = (cat_key, item_id)
    if key in cart:
        if cart[key] > 1:
            cart[key] -= 1
        else:
            del cart[key]

    # обновляем экран редактирования
    if cart:
        await safe_edit_message(callback, "✏️ Buyurtmani tahrirlash:", reply_markup=build_cart_edit_kb(cart))
    else:
        await safe_edit_message(callback, "🧺 Savat bo‘sh.", reply_markup=build_cart_kb(False))

    await callback.answer("Mahsulot olib tashlandi.")

    # обновляем экран редактирования
    lines = ["✏️ Buyurtmani tahrirlash:"]
    for (c_key, iid), qty in cart.items():
        it = get_item(c_key, iid)
        name = it.get("name", iid) if it else iid
        lines.append(f"• {name} × {qty}")

    await safe_edit_message(callback, "\n".join(lines), reply_markup=build_cart_edit_kb(cart))
    await callback.answer("Mahsulot olib tashlandi.")

# Очистить корзину
@dp.callback_query(F.data == "cart:clear")
async def cart_clear(callback: CallbackQuery):
    user_id = callback.from_user.id
    CARTS[user_id] = defaultdict(int)  # полностью очищаем корзину
    await safe_edit_message(callback, "🧺 Savat bo‘sh.", reply_markup=build_cart_kb(False))
    await callback.answer("Savat tozalandi.")

# НАЗАД: к категориям (из карточки товара и из корзины)

@dp.callback_query(F.data == "back:cats")
async def back_to_categories(callback: CallbackQuery):
    user_id = callback.from_user.id


# удаляем все сообщения карточек товаров
    for msg_id in USER_MESSAGES.get(user_id, []):
        try:
            await callback.bot.delete_message(chat_id=callback.message.chat.id, message_id=msg_id)
        except:
            pass
    USER_MESSAGES[user_id].clear()


# удаляем текущее сообщение с кнопкой
    try:
        await callback.message.delete()
    except:
        pass

# отправляем новые кнопки категорий
    await callback.message.answer("🛍 Kategoriyani tanlang:", reply_markup=build_categories_kb())
    await callback.answer()


# НАЗАД: из редактирования корзины в просмотр корзины
@dp.callback_query(F.data == "back:view_cart")
async def back_to_cart(callback: CallbackQuery):
    user_id = callback.from_user.id
    cart = CARTS[user_id] 

# удаляем все сообщения карточек товаров
    for msg_id in USER_MESSAGES.get(user_id, []):
        try:
            await callback.bot.delete_message(chat_id=callback.message.chat.id, message_id=msg_id)
        except:
            pass
    USER_MESSAGES[user_id].clear()

# удаляем текущее сообщение с кнопкой
    try:
        await callback.message.delete()
    except:
        pass
# отправляем сообщение с корзиной
    await callback.message.answer(cart_total_text(cart), reply_markup=build_cart_kb(bool(cart)))
    await callback.answer()


@dp.callback_query(F.data == "cart:confirm")
async def start_checkout(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    last_address = get_user_address(user_id)
    
    if last_address:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🗺 Shu manzilni ishlatish", callback_data="address:use_last")],
            [InlineKeyboardButton(text="📍 Yangi manzil yuborish", callback_data="address:new")],
        ])
        await callback.message.answer("📍 Manzil tanlang:", reply_markup=kb)
        await state.set_state(Checkout.address)
    else:
        await callback.message.answer(
            "📍 Manzilingizni yuboring:\n- Lokatsiya tugmasidan foydalaning yoki qo‘lda yozing.",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]],
                resize_keyboard=True, one_time_keyboard=True
            )
        )
        await state.set_state(Checkout.address)

# Хендлеры для inline кнопок
@dp.callback_query(F.data == "address:use_last")
async def use_last_address(callback: CallbackQuery, state: FSMContext):
    last_address = get_user_address(callback.from_user.id)
    await state.update_data(address=last_address)
    await ask_phone(callback.message, state)
    await callback.answer()

@dp.callback_query(F.data == "address:new")
async def new_address(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📍 Yangi manzilingizni yuboring:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]],
            resize_keyboard=True, one_time_keyboard=True
        )
    )
    await state.set_state(Checkout.address)

# После получения адреса сохраняем его
@dp.message(Checkout.address)
async def address_text(message: Message, state: FSMContext):
    address = f"📍 Manzil: {message.text}" if not message.location else f"📍 Lokatsiya: {message.location.latitude}, {message.location.longitude}"
    await state.update_data(address=address)
    save_user_address(message.from_user.id, address)
    await ask_phone(message, state)


# ==== ЛОВИМ АДРЕС ====
@dp.message(Checkout.address, F.location)
async def address_location(message: Message, state: FSMContext):
    await state.update_data(address=f"📍 Lokatsiya: {message.location.latitude}, {message.location.longitude}")
    await ask_phone(message, state)

@dp.message(Checkout.address)
async def address_text(message: Message, state: FSMContext):
    await state.update_data(address=f"📍 Manzil: {message.text}")
    await ask_phone(message, state)

# ==== СПРАШИВАЕМ ТЕЛЕФОН ====
async def ask_phone(message: Message, state: FSMContext):
    await message.answer(
        "📞 Telefon raqamingizni yuboring:\n"
        "- Tugma orqali yuborishingiz yoki qo‘lda yozishingiz mumkin.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📞 Telefon yuborish", request_contact=True)]],
            resize_keyboard=True, one_time_keyboard=True
        )
    )
    await state.set_state(Checkout.phone)

async def ask_comment(message: Message, state: FSMContext):
    await message.answer(
        "📝 Siz buyurtma bo‘yicha qo‘shimcha izoh qoldirishingiz mumkin:\n"
        "- Masalan: tezroq yetkazib berish, maxsus talablar va h.k.\n"
        "Agar izoh qoldirmoqchi bo‘lmasangiz, «Kengisi ➡️» tugmasini bosing.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Kengisi ➡️")]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    )
    await state.set_state(Checkout.comment)

# ==== ЛОВИМ ТЕЛЕФОН ====
@dp.message(Checkout.phone, F.contact)
async def phone_contact(message: Message, state: FSMContext):
    await state.update_data(phone=f"📞 {message.contact.phone_number}")
    # спрашиваем комментарий
    await ask_comment(message, state)

@dp.message(Checkout.phone)
async def phone_text(message: Message, state: FSMContext):
    await state.update_data(phone=f"📞 {message.text}")
    # спрашиваем комментарий
    await ask_comment(message, state)

# ==== СПРАШИВАЕМ ОПЛАТУ ====
async def ask_payment(message: Message, state: FSMContext):
    await message.answer(
        "💳 To‘lov turini tanlang:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💵 Naqd pul", callback_data="pay:cash")],
            [InlineKeyboardButton(text="💳 Online to‘lov (Visa)", callback_data="pay:online")]
        ])
    )
    await state.set_state(Checkout.payment)

# ==== ЛОВИМ КОММЕНТАРИЙ ====
@dp.message(Checkout.comment)
async def comment_text(message: Message, state: FSMContext):
    if message.text != "Kengisi":
        await state.update_data(comment=f"📝 Izoh: {message.text}")
    else:
        await state.update_data(comment=None)

    # После комментария спрашиваем способ оплаты
    await message.answer(
        "💳 To‘lov turini tanlang:",
        reply_markup=payment_kb()
    )
    await state.set_state(Checkout.payment)


# ==== ФИНАЛЬНОЕ ОФОРМЛЕНИЕ ====
async def finalize_order(user, cart: dict, data: dict, bot: Bot):
    """
    user: объект User (callback.from_user или message.from_user)
    cart: словарь корзины CARTS[user_id]
    data: данные из FSMContext
    bot: объект Bot
    """
    # Проверяем реальное количество товаров
    if not cart or all(qty <= 0 for qty in cart.values()):
        await bot.send_message(user.id, "🧺 Savatingiz bo‘sh. Buyurtma berib bo‘lmaydi.")
        return

    order_text = [
        "📦 *Yangi buyurtma!*",
        f"👤 Mijoz: {user.full_name} (@{user.username or 'yo‘q'})",
        data.get("address", "📍 Manzil kiritilmagan"),
        data.get("phone", "📞 Telefon kiritilmagan"),
        "\n🛒 Buyurtma:"
    ]

    total = 0
    for (cat_key, item_id), qty in cart.items():
        item = get_item(cat_key, item_id)
        if item:
            price = item.get("price", 0)
            s = price * qty
            total += s
            line = f"• {item['name']} — {fmt_sum(price)} × {qty} = {fmt_sum(s)}"
            if 'desc' in item:
                line += f"\n  📄 {item['desc']}"
            order_text.append(line)

    order_text.append(f"\n💰 Jami: {fmt_sum(total)}")

    comment = data.get("comment")
    if comment:
        order_text.append(f"\n{comment}")

    payment = data.get("payment", "Kiritilmagan")
    order_text.append(f"\n💳 To‘lov turi: {payment}")

    # Отправляем заказ в группу
    await bot.send_message(
        ORDERS_CHAT_ID,
        "\n".join(order_text),
        parse_mode="Markdown"
    )

    # Подтверждение пользователю
    await bot.send_message(
        user.id,
        "✅ Buyurtmangiz yuvorildi\n",
        reply_markup=main_menu
    )
    items_text = "\n".join([
        f"{get_item(cat_key, item_id)['name']} × {qty} = {fmt_sum(get_item(cat_key, item_id)['price']*qty)}"
        for (cat_key, item_id), qty in cart.items()
    ])

    # сохраняем заказ в БД
    order_id = add_order(
        user_id=user.id,
        username=user.username or "",
        full_name=user.full_name or "",
        items=items_text,
        total=total,
        address=data.get("address", ""),
        phone=data.get("phone", ""),
        comment=data.get("comment", ""),
        payment=data.get("payment", "")
    )

    # достаём заказ из базы по id
    order = get_order(order_id)  # должна вернуть словарь с ключами: 'id', 'status', 'items' и т.д.

    # отправляем админам
    await send_new_order_to_admin(order, bot)

    # Очищаем корзину
    CARTS[user.id] = defaultdict(int)


@dp.callback_query(F.data.startswith("pay:"))
async def payment_chosen(callback: CallbackQuery, state: FSMContext):
    pay_type = "Naqd pul" if callback.data == "pay:cash" else "Online to‘lov"
    await state.update_data(payment=pay_type)
    await callback.answer(f"✅ Tanlandi: {pay_type}")

    user_id = callback.from_user.id
    cart = CARTS[user_id]
    data = await state.get_data()

    await finalize_order(callback.from_user, cart, data, callback.bot)
    await state.clear()

# Просмотр конкретного заказа

@dp.callback_query(F.data.startswith("order:view:"))
async def view_order_callback(callback: CallbackQuery):
    parts = callback.data.split(":")
    
    # Проверяем, что после "order:view" идёт число
    try:
        order_id = int(parts[2])  # третий элемент — это ID заказа
    except (IndexError, ValueError):
        await callback.answer("Ошибка: неверный ID заказа.", show_alert=True)
        return

    conn = sqlite3.connect("bot.db")
    cur = conn.cursor()

    # Создаём таблицу и добавляем колонку status, если её нет
    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        items TEXT,
        total REAL,
        address TEXT,
        phone TEXT,
        comment TEXT,
        payment TEXT,
        status TEXT DEFAULT 'new',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()

    # Получаем заказ
    cur.execute("SELECT items, total, address, phone, comment, payment, created_at FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        await callback.answer(f"Buyurtma #{order_id} topilmadi.", show_alert=True)
        return

    items, total, address, phone, comment, payment, created_at = row
    text = (
        f"📦 Buyurtma #{order_id} ({created_at})\n"
        f"{items}\n"
        f"💰 Jami: {fmt_sum(total)}\n"
        f"📍 Manzil: {address}\n"
        f"📞 Telefon: {phone}\n"
    )
    if comment:
        text += f"{comment}\n"
    text += f"💳 To‘lov: {payment}"

    await callback.message.answer(text)
    await callback.answer()

# Хендлеры для изменения количества
@dp.callback_query(F.data.startswith("cart:inc:"))
async def cart_inc(callback: CallbackQuery):
    _, _, cat_key, item_id = callback.data.split(":")
    user_id = callback.from_user.id
    CARTS[user_id][(cat_key, item_id)] += 1
    await safe_edit_message(callback, cart_total_text(CARTS[user_id]), reply_markup=build_cart_edit_kb(CARTS[user_id]))
    await callback.answer("➕ Mahsulot soni oshirildi")

@dp.callback_query(F.data.startswith("cart:dec:"))
async def cart_dec(callback: CallbackQuery):
    _, _, cat_key, item_id = callback.data.split(":")
    user_id = callback.from_user.id
    key = (cat_key, item_id)
    if CARTS[user_id][key] > 1:
        CARTS[user_id][key] -= 1
    else:
        del CARTS[user_id][key]
    await safe_edit_message(callback, cart_total_text(CARTS[user_id]), reply_markup=build_cart_edit_kb(CARTS[user_id]))
    await callback.answer("➖ Mahsulot soni kamaytirildi")

# ======= MAIN =======
async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    bot = Bot(token=API_TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())