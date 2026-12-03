
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(100), nullable=False)

    email = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = Column(String(255), nullable=False)

    role = Column(String(20), nullable=False, default="customer")

    # Assigned branch
    branch_id = Column(
        Integer,
        ForeignKey("branches.id"),
        nullable=True
    )

    # Assigned counter for staff
    counter_id = Column(
        Integer,
        ForeignKey("counters.id"),
        nullable=True
    )

    branch = relationship("Branch")

    counter = relationship("Counter")

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    tokens = relationship(
        "Token",
        back_populates="customer"
    )

    performed_events = relationship(
        "QueueEvent",
        back_populates="performer"
    )
