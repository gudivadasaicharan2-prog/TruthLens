from sqlalchemy import Column, String, Float, DateTime, Enum as SQLEnum, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum
from datetime import datetime
from app.core.database import Base


class MediaType(str, enum.Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"


class MediaAnalysis(Base):
    __tablename__ = "media_analyses"

    media_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    file_type = Column(SQLEnum(MediaType), nullable=False)
    file_path = Column(String, nullable=True)
    result = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
    analysis_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
