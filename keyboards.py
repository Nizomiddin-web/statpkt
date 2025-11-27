from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from models import Channel


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Statistika", callback_data="stats_menu"),
        InlineKeyboardButton(text="📢 Kanallar", callback_data="channels_menu"),
    )
    builder.row(
        InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="add_channel"),
        InlineKeyboardButton(text="ℹ️ Yordam", callback_data="help"),
    )
    return builder.as_markup()


def get_channels_keyboard(channels: list[Channel]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for channel in channels:
        title = channel.channel_title[:25] + "..." if len(channel.channel_title) > 25 else channel.channel_title
        builder.row(
            InlineKeyboardButton(text=f"📢 {title}", callback_data=f"channel:{channel.channel_id}")
        )
    
    builder.row(InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="add_channel"))
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="main_menu"))
    return builder.as_markup()


def get_channel_actions_keyboard(channel_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📊 Statistika", callback_data=f"select_period:{channel_id}"))
    builder.row(InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"delete_channel:{channel_id}"))
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="channels_menu"))
    return builder.as_markup()


def get_period_keyboard(channel_id: int) -> InlineKeyboardMarkup:
    """Davr tanlash klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📅 Kunlik", callback_data=f"period:daily:{channel_id}"),
        InlineKeyboardButton(text="📆 Haftalik", callback_data=f"period:weekly:{channel_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🗓 Oylik", callback_data=f"period:monthly:{channel_id}"),
        InlineKeyboardButton(text="📊 Yillik", callback_data=f"period:yearly:{channel_id}"),
    )
    builder.row(InlineKeyboardButton(text="🌐 Barcha vaqt", callback_data=f"period:all:{channel_id}"))
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data=f"channel:{channel_id}"))
    return builder.as_markup()


def get_viloyat_keyboard(channel_id: int, period: str, viloyat_stats: list[dict]) -> InlineKeyboardMarkup:
    """Viloyatlar ro'yxati klaviaturasi"""
    builder = InlineKeyboardBuilder()
    
    for v in viloyat_stats:
        viloyat = v['viloyat']
        total = v['total']
        with_disc = v['with_discussion']
        
        # Viloyat nomini qisqartirish
        name = viloyat.replace(" Viloyati", "").replace(" Respublikasi", "").replace(" shahri", " sh.")
        if len(name) > 18:
            name = name[:16] + ".."
        
        # Tugma matni
        if with_disc > 0:
            btn_text = f"🌍 {name} ({total}) 💬{with_disc}"
        elif total > 0:
            btn_text = f"🌍 {name} ({total})"
        else:
            btn_text = f"🌍 {name} (0)"
        
        # Callback data: viloyat nomini encode qilish
        v_encoded = viloyat.replace(" ", "_").replace("'", "")
        builder.row(
            InlineKeyboardButton(text=btn_text, callback_data=f"viloyat:{period}:{channel_id}:{v_encoded}")
        )
    
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data=f"select_period:{channel_id}"))
    return builder.as_markup()


def get_tuman_back_keyboard(channel_id: int, period: str) -> InlineKeyboardMarkup:
    """Tuman sahifasidan orqaga qaytish"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data=f"period:{period}:{channel_id}"))
    return builder.as_markup()


def get_stats_menu_keyboard(channels: list[Channel]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for channel in channels:
        title = channel.channel_title[:25] + "..." if len(channel.channel_title) > 25 else channel.channel_title
        builder.row(
            InlineKeyboardButton(text=f"📊 {title}", callback_data=f"select_period:{channel.channel_id}")
        )
    
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="main_menu"))
    return builder.as_markup()


def get_confirm_delete_keyboard(channel_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Ha", callback_data=f"confirm_delete:{channel_id}"),
        InlineKeyboardButton(text="❌ Yo'q", callback_data=f"channel:{channel_id}"),
    )
    return builder.as_markup()


def get_back_keyboard(callback_data: str = "main_menu") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data=callback_data))
    return builder.as_markup()


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel"))
    return builder.as_markup()
