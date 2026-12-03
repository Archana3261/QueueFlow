
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class QueueEvent(Base):

    __tablename__ = "queue_events"

    id = Column(Integer, primary_key=True, index=True)

    token_id = Column(
        Integer,
        ForeignKey("tokens.id"),
        nullable=False
    )

    event_type = Column(String(50), nullable=False)

    description = Column(String(255), nullable=True)

    performed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # Relationship with Token
    token = relationship(
        "Token",
        back_populates="events"
    )

    # Relationship with User
    performer = relationship(
        "User",
        back_populates="performed_events"
    )
