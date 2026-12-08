"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine("sqlite:///tasks.db")
Session = sessionmaker(bind=engine)
Base = declarative_base()


