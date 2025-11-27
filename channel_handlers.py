from datetime import datetime, timezone

from aiogram import Bot, F, Router
from aiogram.types import Message

from database import async_session
from repositories import ChannelRepository, PostRepository
from parser import parse_post_text

channel_router = Router()


def make_naive(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.utcnow()
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


@channel_router.channel_post()
async def handle_channel_post(message: Message, bot: Bot):
    channel_id = message.chat.id
    
    async with async_session() as session:
        channel_repo = ChannelRepository(session)
        post_repo = PostRepository(session)
        
        channel = await channel_repo.get_channel(channel_id)
        if not channel:
            return
        
        text = message.text or message.caption or ""
        parsed = parse_post_text(text)
        
        existing = await post_repo.get_post(message.message_id, channel_id)
        if existing:
            return
        
        post_date = make_naive(message.date)
        
        await post_repo.add_post(
            message_id=message.message_id,
            channel_id=channel_id,
            post_date=post_date,
            viloyat=parsed.viloyat,
            tuman=parsed.tuman,
            has_discussion=False,
            discussion_count=0,
        )


@channel_router.edited_channel_post()
async def handle_edited_channel_post(message: Message):
    pass


discussion_router = Router()


@discussion_router.message(F.reply_to_message)
async def handle_discussion_message(message: Message):
    if not message.reply_to_message:
        return
    
    reply = message.reply_to_message
    
    if reply.forward_from_chat and reply.forward_from_chat.type == "channel":
        channel_id = reply.forward_from_chat.id
        original_message_id = reply.forward_from_message_id
        
        if not original_message_id:
            return
        
        async with async_session() as session:
            channel_repo = ChannelRepository(session)
            post_repo = PostRepository(session)
            
            channel = await channel_repo.get_channel(channel_id)
            if not channel:
                return
            
            post = await post_repo.get_post(original_message_id, channel_id)
            if post:
                await post_repo.update_discussion(
                    original_message_id,
                    channel_id,
                    post.discussion_count + 1
                )
