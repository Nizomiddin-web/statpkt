from datetime import datetime, timedelta
from sqlalchemy import and_, func, select, case
from sqlalchemy.ext.asyncio import AsyncSession

from models import Channel, Post, User
from config import VILOYATLAR, UZBEKISTAN_DATA


class ChannelRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_channel(
        self, channel_id: int, channel_title: str, added_by: int, channel_username: str | None = None
    ) -> Channel:
        channel = Channel(
            channel_id=channel_id,
            channel_title=channel_title,
            channel_username=channel_username,
            added_by=added_by,
        )
        self.session.add(channel)
        await self.session.commit()
        await self.session.refresh(channel)
        return channel

    async def get_channel(self, channel_id: int) -> Channel | None:
        result = await self.session.execute(
            select(Channel).where(Channel.channel_id == channel_id)
        )
        return result.scalar_one_or_none()

    async def get_all_channels(self) -> list[Channel]:
        result = await self.session.execute(
            select(Channel).where(Channel.is_active == True).order_by(Channel.added_at.desc())
        )
        return list(result.scalars().all())

    async def get_user_channels(self, user_id: int) -> list[Channel]:
        result = await self.session.execute(
            select(Channel).where(
                and_(Channel.added_by == user_id, Channel.is_active == True)
            ).order_by(Channel.added_at.desc())
        )
        return list(result.scalars().all())

    async def delete_channel(self, channel_id: int) -> bool:
        channel = await self.get_channel(channel_id)
        if channel:
            await self.session.delete(channel)
            await self.session.commit()
            return True
        return False


class PostRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_post(
        self,
        message_id: int,
        channel_id: int,
        post_date: datetime,
        viloyat: str | None = None,
        tuman: str | None = None,
        has_discussion: bool = False,
        discussion_count: int = 0,
        text_preview: str | None = None,
    ) -> Post:
        post = Post(
            message_id=message_id,
            channel_id=channel_id,
            post_date=post_date,
            viloyat=viloyat,
            tuman=tuman,
            has_discussion=has_discussion,
            discussion_count=discussion_count,
            text_preview=text_preview[:2000] if text_preview else None,
        )
        self.session.add(post)
        await self.session.commit()
        await self.session.refresh(post)
        return post

    async def get_post(self, message_id: int, channel_id: int) -> Post | None:
        result = await self.session.execute(
            select(Post).where(
                and_(Post.message_id == message_id, Post.channel_id == channel_id)
            )
        )
        return result.scalar_one_or_none()

    async def update_discussion(self, message_id: int, channel_id: int, discussion_count: int):
        post = await self.get_post(message_id, channel_id)
        if post:
            post.has_discussion = discussion_count > 0
            post.discussion_count = discussion_count
            await self.session.commit()

    def _get_date_range(self, period: str) -> tuple[datetime, datetime]:
        now = datetime.utcnow()
        
        if period == "daily":
            start_date = now - timedelta(days=1)
        elif period == "weekly":
            start_date = now - timedelta(weeks=1)
        elif period == "monthly":
            start_date = now - timedelta(days=30)
        elif period == "yearly":
            start_date = now - timedelta(days=365)
        else:
            start_date = datetime.min
        
        return start_date, now

    async def get_viloyat_stats(self, channel_id: int, period: str = "all") -> dict:
        """Get statistics for all 14 viloyats"""
        start_date, end_date = self._get_date_range(period)
        
        if period != "all":
            base_filter = and_(
                Post.channel_id == channel_id,
                Post.post_date >= start_date
            )
        else:
            base_filter = Post.channel_id == channel_id

        # Total posts
        total_result = await self.session.execute(
            select(func.count(Post.id)).where(base_filter)
        )
        total_posts = total_result.scalar() or 0

        # Posts with discussion (javob berilgan)
        discussion_result = await self.session.execute(
            select(func.count(Post.id)).where(
                and_(base_filter, Post.has_discussion == True)
            )
        )
        total_with_discussion = discussion_result.scalar() or 0

        # Stats by viloyat
        viloyat_result = await self.session.execute(
            select(
                Post.viloyat,
                func.count(Post.id).label('total'),
                func.sum(case((Post.has_discussion == True, 1), else_=0)).label('with_discussion')
            )
            .where(and_(base_filter, Post.viloyat.isnot(None)))
            .group_by(Post.viloyat)
        )
        
        viloyat_data = {}
        for row in viloyat_result.fetchall():
            viloyat_data[row[0]] = {
                'total': row[1],
                'with_discussion': int(row[2] or 0)
            }

        # Build stats for all 14 viloyats
        viloyat_stats = []
        for viloyat in VILOYATLAR:
            data = viloyat_data.get(viloyat, {'total': 0, 'with_discussion': 0})
            viloyat_stats.append({
                'viloyat': viloyat,
                'total': data['total'],
                'with_discussion': data['with_discussion'],
            })
        
        # Sort by total descending
        viloyat_stats.sort(key=lambda x: x['total'], reverse=True)

        return {
            'period': period,
            'start_date': start_date if period != "all" else None,
            'end_date': end_date,
            'total_posts': total_posts,
            'total_with_discussion': total_with_discussion,
            'viloyat_stats': viloyat_stats,
        }

    async def get_tuman_stats(self, channel_id: int, viloyat: str, period: str = "all") -> dict:
        """Get statistics for tumans of a specific viloyat"""
        start_date, end_date = self._get_date_range(period)
        
        if period != "all":
            base_filter = and_(
                Post.channel_id == channel_id,
                Post.viloyat == viloyat,
                Post.post_date >= start_date
            )
        else:
            base_filter = and_(
                Post.channel_id == channel_id,
                Post.viloyat == viloyat
            )

        # Total posts for this viloyat
        total_result = await self.session.execute(
            select(func.count(Post.id)).where(base_filter)
        )
        total_posts = total_result.scalar() or 0

        # Posts with discussion
        discussion_result = await self.session.execute(
            select(func.count(Post.id)).where(
                and_(base_filter, Post.has_discussion == True)
            )
        )
        total_with_discussion = discussion_result.scalar() or 0

        # Stats by tuman
        tuman_result = await self.session.execute(
            select(
                Post.tuman,
                func.count(Post.id).label('total'),
                func.sum(case((Post.has_discussion == True, 1), else_=0)).label('with_discussion')
            )
            .where(and_(base_filter, Post.tuman.isnot(None)))
            .group_by(Post.tuman)
        )
        
        tuman_data = {}
        for row in tuman_result.fetchall():
            tuman_data[row[0]] = {
                'total': row[1],
                'with_discussion': int(row[2] or 0)
            }

        # Build stats for all tumans in this viloyat
        tuman_stats = []
        tumanlar = UZBEKISTAN_DATA.get(viloyat, [])
        
        for tuman in tumanlar:
            data = tuman_data.get(tuman, {'total': 0, 'with_discussion': 0})
            if data['total'] > 0:  # Faqat murojaati borlarni ko'rsat
                tuman_stats.append({
                    'tuman': tuman,
                    'total': data['total'],
                    'with_discussion': data['with_discussion'],
                })
        
        # Sort by total descending
        tuman_stats.sort(key=lambda x: x['total'], reverse=True)

        return {
            'viloyat': viloyat,
            'period': period,
            'start_date': start_date if period != "all" else None,
            'end_date': end_date,
            'total_posts': total_posts,
            'total_with_discussion': total_with_discussion,
            'tuman_stats': tuman_stats,
        }


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(
        self, user_id: int, username: str | None, full_name: str, is_admin: bool = False
    ) -> User:
        result = await self.session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalar_one_or_none()

        if user:
            user.username = username
            user.full_name = full_name
            await self.session.commit()
        else:
            user = User(
                user_id=user_id,
                username=username,
                full_name=full_name,
                is_admin=is_admin,
            )
            self.session.add(user)
            await self.session.commit()
            await self.session.refresh(user)

        return user
