import sqlite3
from aiogram import types, Dispatcher
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def register_admin_handlers(dp: Dispatcher):
    dp.register_callback_query_handler(
        admin_change_status,
        lambda c: c.data and c.data.startswith("admin:")  # ловим все кнопки admin
    )

ADMIN_CHAT_ID = -4962703070  # ID группы админа

STATUS_DISPLAY = {
    "new": "🆕 Новый",
    "accepted": "✅ В обработке",
    "on_the_way": "🚚 В пути",
    "delivered": "🏁 Доставлен",
    "cancelled": "❌ Отменен"
}

def build_admin_kb(order_id: int, current_status: str) -> InlineKeyboardMarkup:
    buttons = []
    if current_status == "new":
        buttons.append([
            InlineKeyboardButton(text="✅ Принять", callback_data=f"admin:accept:{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin:cancel:{order_id}")
        ])
    elif current_status == "accepted":
        buttons.append([
            InlineKeyboardButton(text="🚚 В пути", callback_data=f"admin:ontheway:{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin:cancel:{order_id}")
        ])
    elif current_status == "on_the_way":
        buttons.append([
            InlineKeyboardButton(text="🏁 Доставлен", callback_data=f"admin:delivered:{order_id}")
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def send_new_order_to_admin(order: dict, bot):
    text = (
        f"📦 *Заказ №{order['id']}* ({STATUS_DISPLAY.get(order['status'], order['status'])})\n"
        f"{order['items']}\n"
        f"💰 Jami: {order['total']}\n"
        f"📍 Manzil: {order['address']}\n"
        f"📞 Telefon: {order['phone']}\n"
    )
    if order.get("comment"):
        text += f"{order['comment']}\n"
    text += f"💳 To‘lov turi: {order['payment']}"
    kb = build_admin_kb(order['id'], order['status'])
    await bot.send_message(ADMIN_CHAT_ID, text, parse_mode="Markdown", reply_markup=kb)


async def admin_change_status(callback: types.CallbackQuery, bot):
    parts = callback.data.split(":")
    action = parts[1]
    order_id = int(parts[2])

    conn = sqlite3.connect("bot.db")
    cur = conn.cursor()
    cur.execute("SELECT status, user_id FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()
    if not row:
        await callback.answer("Заказ не найден.", show_alert=True)
        conn.close()
        return

    current_status, user_id = row
    new_status = None
    client_message = None

    if action == "accept" and current_status == "new":
        new_status = "accepted"  # теперь "в обработке"
        client_message = "✅ Sizning buyurtmangiz qabul qilindi! Hozir uni tayyorlash jarayonidamiz."
    elif action == "ontheway" and current_status == "accepted":
        new_status = "on_the_way"
        client_message = "🚚 Sizning buyurtmangiz yo‘lga chiqdi."
    elif action == "delivered" and current_status == "on_the_way":
        new_status = "delivered"
        client_message = "🏁 Sizning buyurtmangiz yetkazib berildi."
    elif action == "cancel" and current_status in ["new", "accepted", "on_the_way"]:
        new_status = "cancelled"
        client_message = "❌ Sizning buyurtmangiz bekor qilindi."

    if not new_status:
        await callback.answer("Нельзя сменить статус.", show_alert=True)
        conn.close()
        return

    # Обновляем статус в БД
    cur.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
    conn.commit()
    conn.close()

    # уведомление админа
    await bot.send_message(ADMIN_CHAT_ID,f"Статус обновлён: {STATUS_DISPLAY[new_status]}")

    # обновляем кнопки в админке
    try:
        kb = build_admin_kb(order_id, new_status)
        await callback.message.edit_reply_markup(reply_markup=kb)
    except:
        pass

    # уведомление клиента
    if client_message:
        try:
            await bot.send_message(user_id, client_message)
        except:
            pass
