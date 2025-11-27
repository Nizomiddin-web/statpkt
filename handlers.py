from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import ADMIN_IDS, VILOYATLAR
from database import async_session
from keyboards import (
    get_back_keyboard,
    get_cancel_keyboard,
    get_channel_actions_keyboard,
    get_channels_keyboard,
    get_confirm_delete_keyboard,
    get_main_menu_keyboard,
    get_stats_menu_keyboard,
    get_period_keyboard,
    get_viloyat_keyboard,
    get_tuman_back_keyboard,
)
from repositories import ChannelRepository, PostRepository, UserRepository

router = Router()


class AddChannelStates(StatesGroup):
    waiting_for_channel = State()


PERIOD_NAMES = {
    "daily": "Kunlik",
    "weekly": "Haftalik",
    "monthly": "Oylik",
    "yearly": "Yillik",
    "all": "Barcha vaqt",
}


def format_viloyat_list_text(stats: dict, channel_title: str) -> str:
    """Viloyatlar ro'yxati uchun matn"""
    period_name = PERIOD_NAMES.get(stats['period'], "Barcha vaqt")
    
    text = f"📊 <b>{channel_title}</b>\n"
    text += f"📅 {period_name} statistika\n"
    
    if stats.get('start_date'):
        text += f"🕐 {stats['start_date'].strftime('%d.%m.%Y')} - {stats['end_date'].strftime('%d.%m.%Y')}\n"
    
    text += f"\n📝 Jami: <b>{stats['total_posts']}</b> ta murojaat\n"
    text += f"💬 Javob berilgan: <b>{stats['total_with_discussion']}</b> ta\n"
    text += "\n<b>Viloyatni tanlang:</b>"
    
    return text


def format_tuman_stats_text(stats: dict) -> str:
    """Tumanlar statistikasi uchun matn"""
    period_name = PERIOD_NAMES.get(stats['period'], "Barcha vaqt")
    
    text = f"📊 <b>{stats['viloyat']}</b>\n"
    text += f"📅 {period_name} statistika\n"
    
    if stats.get('start_date'):
        text += f"🕐 {stats['start_date'].strftime('%d.%m.%Y')} - {stats['end_date'].strftime('%d.%m.%Y')}\n"
    
    text += f"\n📝 Jami: <b>{stats['total_posts']}</b> ta murojaat\n"
    text += f"💬 Javob berilgan: <b>{stats['total_with_discussion']}</b> ta\n"
    
    text += "\n<b>Tumanlar kesimida:</b>\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━━━\n"
    
    if stats['tuman_stats']:
        for i, t in enumerate(stats['tuman_stats'], 1):
            tuman_name = t['tuman'].replace(" tumani", "").replace(" shahri", " sh.")
            if t['with_discussion'] > 0:
                text += f"{i}. {tuman_name} — {t['total']} ta (💬{t['with_discussion']})\n"
            else:
                text += f"{i}. {tuman_name} — {t['total']} ta\n"
    else:
        text += "📭 Murojaat topilmadi\n"
    
    text += "━━━━━━━━━━━━━━━━━━━━━━━━"
    
    return text


# ==================== Commands ====================

@router.message(CommandStart())
async def cmd_start(message: Message):
    async with async_session() as session:
        user_repo = UserRepository(session)
        is_admin = message.from_user.id in ADMIN_IDS
        await user_repo.get_or_create_user(
            user_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
            is_admin=is_admin,
        )

    text = (
        f"👋 Salom, <b>{message.from_user.full_name}</b>!\n\n"
        "Men Telegram kanal statistikasi botiman.\n\n"
        "📊 14 ta viloyat kesimida statistika\n"
        "📅 Kunlik/haftalik/oylik/yillik hisobot\n"
        "💬 Javob berilgan murojaatlar soni"
    )
    await message.answer(text, reply_markup=get_main_menu_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message):
    text = (
        "📖 <b>Yordam</b>\n\n"
        "<b>Post formati:</b>\n"
        "🌍 Viloyat — Surxondaryo Viloyati\n"
        "🌎 Tuman — Uzun tumani\n\n"
        "Bot avtomatik viloyat va tumanni tanib oladi."
    )
    await message.answer(text, reply_markup=get_back_keyboard())


# ==================== Callbacks ====================

@router.callback_query(F.data == "main_menu")
async def callback_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    text = f"👋 <b>{callback.from_user.full_name}</b>\n\nTanlang:"
    await callback.message.edit_text(text, reply_markup=get_main_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "stats_menu")
async def callback_stats_menu(callback: CallbackQuery):
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        channels = await channel_repo.get_user_channels(callback.from_user.id)

    if not channels:
        await callback.message.edit_text("📭 Sizda kanallar yo'q.", reply_markup=get_back_keyboard())
        await callback.answer()
        return

    await callback.message.edit_text("📊 Kanalni tanlang:", reply_markup=get_stats_menu_keyboard(channels))
    await callback.answer()


@router.callback_query(F.data == "channels_menu")
async def callback_channels_menu(callback: CallbackQuery):
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        channels = await channel_repo.get_user_channels(callback.from_user.id)

    if not channels:
        await callback.message.edit_text("📭 Sizda kanallar yo'q.", reply_markup=get_back_keyboard())
        await callback.answer()
        return

    await callback.message.edit_text("📢 <b>Kanallaringiz:</b>", reply_markup=get_channels_keyboard(channels))
    await callback.answer()


@router.callback_query(F.data == "add_channel")
async def callback_add_channel(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddChannelStates.waiting_for_channel)
    await callback.message.edit_text(
        "📢 Kanaldan xabar forward qiling.\n\n⚠️ Bot kanalda admin bo'lishi kerak!",
        reply_markup=get_cancel_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    text = (
        "📖 <b>Yordam</b>\n\n"
        "Bot postlardagi viloyat va tuman ma'lumotini tanib, "
        "statistika chiqaradi.\n\n"
        "<b>Post formati:</b>\n"
        "🌍 Viloyat — Xorazm Viloyati\n"
        "🌎 Tuman — Urganch shahri"
    )
    await callback.message.edit_text(text, reply_markup=get_back_keyboard())
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def callback_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Bekor qilindi.", reply_markup=get_back_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("channel:"))
async def callback_channel(callback: CallbackQuery):
    channel_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        channel = await channel_repo.get_channel(channel_id)

    if not channel:
        await callback.answer("Kanal topilmadi!", show_alert=True)
        return

    text = f"📢 <b>{channel.channel_title}</b>\n\n"
    text += f"🆔 <code>{channel.channel_id}</code>\n"
    if channel.channel_username:
        text += f"📎 @{channel.channel_username}\n"
    text += f"📅 {channel.added_at.strftime('%d.%m.%Y')}"

    await callback.message.edit_text(text, reply_markup=get_channel_actions_keyboard(channel_id))
    await callback.answer()


# ==================== Statistics Flow ====================

@router.callback_query(F.data.startswith("select_period:"))
async def callback_select_period(callback: CallbackQuery):
    """Davr tanlash sahifasi"""
    channel_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        channel = await channel_repo.get_channel(channel_id)

    if not channel:
        await callback.answer("Kanal topilmadi!", show_alert=True)
        return

    await callback.message.edit_text(
        f"📊 <b>{channel.channel_title}</b>\n\nStatistika davrini tanlang:",
        reply_markup=get_period_keyboard(channel_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("period:"))
async def callback_period(callback: CallbackQuery):
    """Davr tanlanganidan keyin viloyatlar ro'yxati"""
    parts = callback.data.split(":")
    period = parts[1]
    channel_id = int(parts[2])
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        post_repo = PostRepository(session)
        
        channel = await channel_repo.get_channel(channel_id)
        if not channel:
            await callback.answer("Kanal topilmadi!", show_alert=True)
            return

        stats = await post_repo.get_viloyat_stats(channel_id, period)

    text = format_viloyat_list_text(stats, channel.channel_title)
    keyboard = get_viloyat_keyboard(channel_id, period, stats['viloyat_stats'])
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("viloyat:"))
async def callback_viloyat(callback: CallbackQuery):
    """Viloyat tanlanganidan keyin tumanlar statistikasi"""
    parts = callback.data.split(":")
    period = parts[1]
    channel_id = int(parts[2])
    viloyat_encoded = parts[3]
    
    # Viloyat nomini decode qilish
    viloyat = None
    for v in VILOYATLAR:
        v_encoded = v.replace(" ", "_").replace("'", "")
        if v_encoded == viloyat_encoded:
            viloyat = v
            break
    
    if not viloyat:
        await callback.answer("Viloyat topilmadi!", show_alert=True)
        return
    
    async with async_session() as session:
        post_repo = PostRepository(session)
        stats = await post_repo.get_tuman_stats(channel_id, viloyat, period)

    text = format_tuman_stats_text(stats)
    keyboard = get_tuman_back_keyboard(channel_id, period)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


# ==================== Channel Management ====================

@router.callback_query(F.data.startswith("delete_channel:"))
async def callback_delete_channel(callback: CallbackQuery):
    channel_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        channel = await channel_repo.get_channel(channel_id)

    if not channel:
        await callback.answer("Kanal topilmadi!", show_alert=True)
        return

    await callback.message.edit_text(
        f"⚠️ <b>{channel.channel_title}</b> o'chirilsinmi?",
        reply_markup=get_confirm_delete_keyboard(channel_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_delete:"))
async def callback_confirm_delete(callback: CallbackQuery):
    channel_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        await channel_repo.delete_channel(channel_id)

    await callback.message.edit_text("✅ Kanal o'chirildi!", reply_markup=get_back_keyboard("channels_menu"))
    await callback.answer()


# ==================== FSM ====================

@router.message(AddChannelStates.waiting_for_channel)
async def process_channel_forward(message: Message, state: FSMContext, bot: Bot):
    if not message.forward_origin:
        await message.answer("❌ Kanaldan xabar forward qiling!", reply_markup=get_cancel_keyboard())
        return

    from aiogram.types import MessageOriginChannel
    if not isinstance(message.forward_origin, MessageOriginChannel):
        await message.answer("❌ Bu kanaldan emas!", reply_markup=get_cancel_keyboard())
        return

    channel_id = message.forward_origin.chat.id
    channel_title = message.forward_origin.chat.title
    channel_username = message.forward_origin.chat.username

    try:
        chat_member = await bot.get_chat_member(channel_id, bot.id)
        if chat_member.status not in ["administrator", "creator"]:
            await message.answer("❌ Bot kanalda admin emas!", reply_markup=get_cancel_keyboard())
            return
    except Exception:
        await message.answer("❌ Kanalga kira olmadim!", reply_markup=get_cancel_keyboard())
        return

    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        
        existing = await channel_repo.get_channel(channel_id)
        if existing:
            await message.answer(
                f"⚠️ <b>{channel_title}</b> allaqachon qo'shilgan!",
                reply_markup=get_back_keyboard("channels_menu")
            )
            await state.clear()
            return

        await channel_repo.add_channel(
            channel_id=channel_id,
            channel_title=channel_title,
            channel_username=channel_username,
            added_by=message.from_user.id,
        )

    await state.clear()
    await message.answer(
        f"✅ <b>{channel_title}</b> qo'shildi!",
        reply_markup=get_back_keyboard("channels_menu")
    )
