
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class Counter(Base):

    __tablename__ = "counters"

    id = Column(Integer, primary_key=True, index=True)

    counter_name = Column(String(100), nullable=False)

    counter_number = Column(Integer, nullable=False)

    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=False)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    branch = relationship("Branch", back_populates="counters")

    tokens = relationship("Token", back_populates="counter")
