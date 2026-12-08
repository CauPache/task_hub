"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
NTODO: nothing
"""

from database import Session
from models import Task, LogTasks
from intelligence import apply_rules
import re
from datetime import datetime
from jira import sync_task_to_jira
from outlook_mapi import sync_task_to_outlook


def upsert(data):
    session = Session()
    existing = session.query(Task).filter_by(
        external_id=data["external_id"]
    ).first()
    if not existing:
        task = Task(**data)
        if task.description:
            task.description = re.sub(r"\s+", " ", task.description).strip()
        session.add(task)
    else:
        task = existing
        if task.source == "Email" or task.source == "Teams":
            task.due_date = data["due_date"]
            task.completed_date = data["completed_date"]
            task.type = data["type"]
            task.status = data["status"]
        if task.source == "JIRA":
            task.description = data["description"]
            task.title = data["title"]
            task.status = data["status"]
        task.priority = data["priority"]
        task.last_sync = data["last_sync"]
    task = apply_rules(task)
    session.commit()


def sync_all(tasks):
    for t in tasks:
        upsert(t)


def archive_missing_tasks(sync_time, source):
    session = Session()
    try:
        tasks_to_archive = (
            session.query(Task)
                .filter(
                Task.last_sync < sync_time,
                Task.source == source,
                Task.status != "archived"
            )
                .all()
        )
        print(tasks_to_archive)
        for task in tasks_to_archive:
            print(f"Arquivando: {task.title}")
            task.status = "archived"
        session.commit()
    finally:
        session.close()


def save_card_attributes(task_id, payload):
    session = Session()
    try:
        task = session.get(Task, task_id)
        if not task:
            return {"success": False}
        if payload.action == "status":
            task.status = payload.value
            apply_rules(task)
            if (task.status == "done" or task.status == "todo" or task.status == "blocked") and task.source == "Email":
                print("Sincronizando status para Outlook:", task.status)
                sync_task_to_outlook(task, payload.action)
            elif task.source == "JIRA":
                sync_task_to_jira(task, payload.action)
        elif payload.action == "action":
            task.action = payload.value
        elif payload.action == "due_date":
            print("Adiado para:", payload.value)
            due_date = datetime.strptime(payload.value, "%Y-%m-%d")
            task.due_date = due_date
            if task.source == "Email":
                print("Sincronizando duedate para Outlook:", task.due_date)
                sync_task_to_outlook(task, payload.action)
        elif payload.action == "archive":
            task.status = "archived"
        else:
            return {"success": False}
    finally:
        session.commit()


def save_new_manual_task(new_task):
    session = Session()
    try:
        task = Task(
            title=new_task["title"],
            due_date=new_task["due_date"],
            requester=new_task["requester"],
            description=new_task["description"],
            type=new_task["type"],
            action="analysis",
            priority=new_task["priority"],
            creation_date=datetime.now(),
            status="new",
            source="manual"
        )
        session.add(task)
        session.commit()
        session.refresh(task)  # garante ID e defaults do banco
    finally:
        session.close()


def save_planner_cards(tasks):
    session = Session()
    try:
        task = Task(
            title=tasks["title"],
            due_date=tasks["due_date"],
            requester="Claudio Pache",
            description=tasks["description"],
            type="",
            action="analysis",
            priority=tasks["priority"],
            creation_date=datetime.now(),
            status="new",
            source="teams"
        )
        session.add(task)
        session.commit()
        session.refresh(task)  # garante ID e defaults do banco
    finally:
        session.close()


def save_logtask(answer, task_id, category):
    session = Session()
    try:
        comment = LogTasks(task_id=task_id, log_date=datetime.now(), task_category=category)
        session.add(comment)
        session.commit()
        return {"success": True, "id": comment.id}
    finally:
        session.close()
