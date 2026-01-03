from sqlalchemy import Column, String, Text, DateTime, Integer, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()

class Session(Base):
    __tablename__ = "sessions"
    
    uuid = Column(String, primary_key=True, index=True)
    pdf_generated = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    pdf_path = Column(String, nullable=True)
    llm_response = Column(Text, nullable=True)
    
    # User details fields
    student_name = Column(String, nullable=True)
    school_name = Column(String, nullable=True)
    parent_name = Column(String, nullable=True)
    contact_number = Column(String, nullable=True)
    student_class = Column(String, nullable=True)
    city = Column(String, nullable=True)
    details_submitted = Column(Boolean, default=False)
    
    # Relationship to QA pairs
    qa_pairs = relationship("QAPair", back_populates="session", cascade="all, delete-orphan")

class QAPair(Base):
    __tablename__ = "qa_pairs"
    
    id = Column(Integer, primary_key=True, index=True)
    session_uuid = Column(String, ForeignKey("sessions.uuid"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    question_index = Column(Integer, nullable=False)
    answered_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship to session
    session = relationship("Session", back_populates="qa_pairs")