"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12

POSSIBLE IMPROVEMENTS:
        *deputy?
        **opção de apontar horas (app antigo de popup)
        **interface com logwork
        *LLM?
        * tarefas periodicas - ja esta sincronizando, precisa de tratamento distinto?
"""

from datetime import datetime, timedelta
from fastapi import FastAPI, Request, HTTPException, File, UploadFile, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from win32timezone import now
import tkinter as tk
from tkinter import simpledialog
from database import engine, Base, Session
from models import Task, TaskComment
from outlook_mapi import get_flagged_emails, get_outlook_tasks
from jira import get_jira_tasks
from planner_connector import PlannerService
from render_html import render_kanban, render_new_task_page, render_new_bug_page
from sync import sync_all, archive_missing_tasks, save_card_attributes, save_new_manual_task, save_planner_cards, save_logtask
from intelligence import should_show, parse_new_task_text, parse_planner_cards
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
import threading, ctypes

# Imports nao usados mais:
    # import asyncio
    # import sys
    # import shutil
    # from traceback import print_tb
#if sys.platform == "win32":
#    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

POPUP_INTERVAL = 10
NEXT_RUN_TIME = 0
POPUP_SWITCH = False


class StatusUpdate(BaseModel):
    status: str


class TaskAction(BaseModel):
    action: str
    value: str | None = None


class CommentCreate(BaseModel):
    text: str


def get_visible_tasks():
    session = Session()
    try:
        tasks = session.query(Task).all()
        return [task for task in tasks if should_show(task)]
    finally:
        session.close()


def get_comment_counts():
    from sqlalchemy import func
    session = Session()
    try:
        rows = session.query(TaskComment.task_id, func.count(TaskComment.id)).group_by(TaskComment.task_id).all()
        return {task_id: count for task_id, count in rows}
    finally:
        session.close()


@asynccontextmanager
async def lifespan(app= FastAPI):
    if POPUP_SWITCH:
        sched.add_job(show_popup, "interval", minutes=POPUP_INTERVAL, next_run_time=datetime.now() + timedelta(minutes=NEXT_RUN_TIME))
    sched.start()
    try:
        yield
    finally:
        sched.shutdown(wait=False)


Base.metadata.create_all(engine)
app = FastAPI(lifespan= lifespan)
app.mount("/static",
          StaticFiles(directory="static"),
          name="static")
get_planner_service = PlannerService()
sched = BackgroundScheduler()
print("Starting app. Time is "+str(now()))


@app.get("/syncOutlook")
def run_sync_outlook():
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
def run_sync_jira():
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
    tasks = get_visible_tasks()
    comment_counts = get_comment_counts()
    return HTMLResponse(render_kanban(tasks, comment_counts))


@app.post("/tasks/{task_id}/action")
def execute_action(task_id: int, payload: TaskAction):
    save_card_attributes(task_id, payload)
    return {"success": True}


@app.get("/tasks/{task_id}/comments")
def get_comments(task_id: int):
    session = Session()
    try:
        comments = (
            session.query(TaskComment)
            .filter_by(task_id=task_id)
            .order_by(TaskComment.created_at.asc())
            .all()
        )
        return [
            {"id": c.id, "text": c.text, "created_at": c.created_at.isoformat()}
            for c in comments
        ]
    finally:
        session.close()


@app.post("/tasks/{task_id}/comments")
def add_comment(task_id: int, payload: CommentCreate):
    session = Session()
    try:
        comment = TaskComment(task_id=task_id, text=payload.text.strip(), created_at=datetime.now())
        session.add(comment)
        session.commit()
        return {"success": True, "id": comment.id}
    finally:
        session.close()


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


@app.get("/new-bug")
def new_bug(request: Request):
    print("passou pelo get")
    return HTMLResponse(render_new_bug_page(request))


@app.post("/save-incident")
async def save_incident(bug_text: str = Form(...)):
    with open("TODO.py", "a", encoding="utf-8") as file:
        file.write("# TODO "+bug_text+datetime.now().strftime("%Y-%m-%d %H:%M")+"\n")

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
    return {"status": "ok"}


def handle_popup_response(answer, task_id=None, category=None):
    if answer is None:
        print("Popup cancelado")
    else:
        print("Resposta:", answer, "task_id:", task_id, "Category:", category)
        save_logtask(answer,task_id, category)
        #with open("popup_responses.log","a",encoding="utf-8") as f:
        #    f.write(f"{datetime.now().isoformat()} - id={task_id} - {answer}\n")


def show_popup():
    def _prompt():
        task_list=get_visible_tasks()
        active_tasks = [(t.id, t.title, t.type) for t in task_list if t.status == "doing"]
        try:
            root = tk.Tk();
            root.withdraw()
            if not active_tasks:
                ans = simpledialog.askstring("Pergunta", "Sem cards em andamento. O que você está fazendo?")
                root.destroy();
                handle_popup_response(ans)
                return
            prompt = "Tarefa atual?\n\n" + "\n".join(f"{i + 1}. {category} - {title}" for i, (_, title, category) in enumerate(active_tasks))
            choice = simpledialog.askinteger("Pergunta", prompt + "\n\nDigite o número da tarefa:", minvalue=1,maxvalue=len(active_tasks))
            root.destroy()
            if choice is None:
                handle_popup_response(None)
            else:
                task_id, title, category = active_tasks[choice - 1]
                handle_popup_response(title, task_id, category)
        except Exception as e:
            print("Erro no popup:", e)
    threading.Thread(target=_prompt, daemon=True).start()







