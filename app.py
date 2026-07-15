"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12

TODO: salvar mudança de status do ticket no JIRA
      ver atributos no update do JIRA (duedate?, ...)

POSSIBLE IMPROVEMENTS:
        *deputy?
        *inserir comentario
        *opção de apontar horas (app antigo de popup)
        *interface com logwork
        *LLM?
        *conflitos dos filtros
        ** tarefas periodicas - ja esta sincronizando, precisa de tratamento distinto?
"""

from datetime import datetime
from traceback import print_tb

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from database import engine, Base, Session
from models import Task
from outlook_mapi import get_flagged_emails, get_outlook_tasks
from jira import get_jira_tasks
from planner_connector import PlannerService
from render_html import render_kanban, render_new_task_page
from sync import sync_all, archive_missing_tasks, save_card_attributes, save_new_manual_task, save_planner_cards
from intelligence import should_show, parse_new_task_text, parse_planner_cards
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi import Form

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

Base.metadata.create_all(engine)
app = FastAPI()
app.mount("/static",
          StaticFiles(directory="static"),
          name="static")
get_planner_service = PlannerService()


class StatusUpdate(BaseModel):
    status: str


class TaskAction(BaseModel):
    action: str
    value: str | None = None


def get_visible_tasks():
    session = Session()
    try:
        tasks = session.query(Task).all()
        return [task for task in tasks if should_show(task)]
    finally:
        session.close()


@app.get("/syncOutlook")
def run_sync():
    tasks = []
    sync_time = datetime.now()
    tasks += get_flagged_emails()
    tasks += get_outlook_tasks()
    for task in tasks:
        task["last_sync"] = sync_time
    sync_all(tasks)
    archive_missing_tasks(sync_time, "Email")
    return RedirectResponse(url="/kanban")


@app.get("/syncJira")
def run_sync():
    tasks = []
    sync_time = datetime.now()
    tasks += get_jira_tasks()
    for task in tasks:
        task["last_sync"] = sync_time
    sync_all(tasks)
    archive_missing_tasks(sync_time, "JIRA")
    return RedirectResponse(url="/kanban")


@app.get("/")
def home():
    return RedirectResponse(url="/kanban")


@app.get("/kanban", response_class=HTMLResponse)
def kanban():
    return HTMLResponse(render_kanban(get_visible_tasks()))


@app.post("/tasks/{task_id}/action")
def execute_action(task_id: int, payload: TaskAction):
    save_card_attributes(task_id, payload)
    return {"success": True}


@app.get("/new-task")
def new_task(request: Request):
    return HTMLResponse(render_new_task_page(request))


@app.post("/new-task")
async def create_task(task_text: str = Form(...)):
    new_task_data = parse_new_task_text(task_text)
    save_new_manual_task(new_task_data)
    return RedirectResponse(
        url="/",
        status_code=303
    )


@app.get("/planner/cards")
async def planner_cards():
    planner_cards_data = await get_planner_service.run()
    for card in planner_cards_data:
        task = parse_planner_cards(card)
        print(task)
        save_planner_cards(task)
    return {"ok"}
