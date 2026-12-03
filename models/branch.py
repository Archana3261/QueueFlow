
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class Branch(Base):

    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, index=True)

    branch_name = Column(String(100), nullable=False)

    branch_type = Column(
        String(20),
        nullable=False,
        default="Hospital"
    )

    address = Column(String(255), nullable=False)

    city = Column(String(100), nullable=False)

    phone = Column(String(15), nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    services = relationship("Service", back_populates="branch")

    counters = relationship("Counter", back_populates="branch")

    tokens = relationship("Token", back_populates="branch")
