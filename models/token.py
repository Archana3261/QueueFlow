
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class Token(Base):

    __tablename__ = "tokens"

    id = Column(Integer, primary_key=True, index=True)

    token_number = Column(Integer, nullable=False)

    customer_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=False)

    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)

    counter_id = Column(Integer, ForeignKey("counters.id"), nullable=True)

    status = Column(String(20), nullable=False, default="WAITING")

    priority = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    called_at = Column(DateTime(timezone=True), nullable=True)

    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    customer = relationship("User", back_populates="tokens")

    branch = relationship("Branch", back_populates="tokens")

    service = relationship("Service", back_populates="tokens")

    counter = relationship("Counter", back_populates="tokens")
    events = relationship("QueueEvent", back_populates="token")