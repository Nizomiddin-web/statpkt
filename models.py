from datetime import datetime
from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, func, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Channel(Base):
    """Telegram channel model"""
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    channel_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    channel_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    channel_title: Mapped[str] = mapped_column(String(255), nullable=False)
    added_by: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    posts: Mapped[list["Post"]] = relationship("Post", back_populates="channel", cascade="all, delete-orphan")


class Post(Base):
    """Channel post (murojaat) model"""
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    channel_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("channels.channel_id"), nullable=False, index=True)
    post_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    
    # Faqat viloyat va tuman
    viloyat: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    tuman: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    
    # Muhokama (javob berilgan)
    has_discussion: Mapped[bool] = mapped_column(Boolean, default=False)
    discussion_count: Mapped[int] = mapped_column(default=0)
    
    # To'liq post matni
    # text_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    channel: Mapped["Channel"] = relationship("Channel", back_populates="posts")

    __table_args__ = (
        Index('ix_posts_viloyat_tuman', 'viloyat', 'tuman'),
        Index('ix_posts_channel_date', 'channel_id', 'post_date'),
    )


class User(Base):
    """Bot user model"""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
