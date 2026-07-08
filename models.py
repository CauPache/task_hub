"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
"""

from sqlalchemy import Column, String, Integer, DateTime, Boolean
from database import Base


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True)
    external_id = Column(String, unique=True)
    source = Column(String)
    action = Column(String)
    status = Column(String)
    creation_date = Column(DateTime)
    due_date = Column(DateTime)
    completed_date = Column(DateTime)
    priority = Column(String)
    title = Column(String)
    description = Column(String)
    periodic = Column(Boolean)
    deputy = Column(String)
    type = Column(String)
    reminder_at = Column(DateTime)
    delegated_return = Column(DateTime)
    requester = Column(String)
    last_sync = Column(DateTime)


