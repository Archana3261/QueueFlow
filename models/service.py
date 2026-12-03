
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class Service(Base):

    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)

    service_name = Column(String(100), nullable=False)

    description = Column(String(255), nullable=True)

    average_service_time = Column(Integer, nullable=False, default=10)

    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=False)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    branch = relationship("Branch", back_populates="services")

    tokens = relationship("Token", back_populates="service")
