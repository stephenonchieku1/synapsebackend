import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

DATABASE_URL = "sqlite:///./synapse.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PrescriptionUpload(Base):
    __tablename__ = "prescription_uploads"

    id = Column(Integer, primary_key=True, index=True)
    image_filename = Column(String, nullable=False)
    ocr_text = Column(Text, nullable=True)
    analysis_json = Column(Text, nullable=True)  # Store JSON representation of the drug extraction
    created_at = Column(DateTime, default=datetime.utcnow)

    chat_messages = relationship("ChatMessage", back_populates="upload", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("prescription_uploads.id"), nullable=False)
    role = Column(String, nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    audio_filename = Column(String, nullable=True)  # Path to generated audio file for the assistant speech
    created_at = Column(DateTime, default=datetime.utcnow)

    upload = relationship("PrescriptionUpload", back_populates="chat_messages")

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
