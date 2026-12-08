"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
Description: Responsible to conenct to outlook and read flagged emails and tasks, and sync tasks to outlook.
"""

import os
import time
import subprocess
import pythoncom
import win32com.client
from intelligence import normalize_date
from models import Task


def ensure_outlook_running():
    outlook_exe = r"C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE"

    candidates = [
        outlook_exe,
        r"C:\Program Files (x86)\Microsoft Office\root\Office16\OUTLOOK.EXE",
        r"C:\Program Files\Microsoft Office\Office16\OUTLOOK.EXE",
    ]
    exe_path = next((p for p in candidates if os.path.exists(p)), None)
    if exe_path is None:
        raise FileNotFoundError("Outlook não encontrado no caminho padrão.")

    try:
        import psutil
        running = any(p.name().lower() == "outlook.exe" for p in psutil.process_iter())
    except Exception:
        running = False

    if not running:
        subprocess.Popen([exe_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(15)  # espera Outlook abrir


def get_outlook():
    ensure_outlook_running()

    last_error = None
    for attempt in range(15):
        try:
            pythoncom.CoInitialize()
            outlook = win32com.client.Dispatch("Outlook.Application")
            namespace = outlook.GetNamespace("MAPI")
            return namespace
        except Exception as e:
            last_error = e
            time.sleep(2)

    raise RuntimeError(f"Outlook não ficou pronto para MAPI: {last_error}")


def get_flagged_emails(limit=2000):
    outlook = get_outlook()
    tasks = []
    count = 0
    for store in outlook.Stores:
        flagged_messages = []
        try:
            root = store.GetRootFolder()
            if store.DisplayName == "Online Archive - claudio.pache@t-systems.com":
                continue
            messages = root.Items
            messages.Sort("[ReceivedTime]", True)
            filtro = "[FlagStatus] <> 0"
            messages = messages.Restrict(filtro)
            flagged_messages.extend(list(messages))

            for folder in root.Folders:
                if folder.DefaultItemType != 0:
                    continue
                messages_folder = folder.Items
                messages_folder.Sort("[ReceivedTime]", True)
                messages_folder = messages_folder.Restrict(filtro)
                flagged_messages.extend(list(messages_folder))

            for msg in flagged_messages:
                if count >= limit:
                    break
                try:
                    prioritize = "importante" if msg.Importance == 2 else "necessario"
                    status = "done" if msg.FlagStatus == 1 else "new"
                    task = {
                        "external_id": f"mail-{msg.EntryID}",
                        "source": "Email",
                        "action": "followup",
                        "status": status,
                        "creation_date": msg.ReceivedTime,
                        "due_date": normalize_date(msg.TaskDueDate),
                        "completed_date": normalize_date(msg.TaskCompletedDate),
                        "priority": prioritize,
                        "title": msg.Subject,
                        "description": msg.Body[:500],
                        "periodic": False,
                        "deputy": None,
                        "requester": msg.SenderName if msg.SenderName != "Pache, Claudio" else msg.To,
                        "type": msg.Categories
                    }
                    tasks.append(task)
                    count += 1
                except Exception as e:
                    print("Erro ao ler email:", e)
        except Exception as e:
            print(f"Erro na Store {store.DisplayName}: {e}")

    pythoncom.CoUninitialize()
    return tasks


def get_outlook_tasks():
    TASK_FOLDER = 13
    outlook = get_outlook()
    tasks = []
    count = 0
    try:
        task_folder = outlook.Session.GetDefaultFolder(TASK_FOLDER)
        for task in task_folder.Items:
            if task.Complete:
                continue
            else:
                prioritize = "importante" if task.Importance == 2 else "necessario"
                tasks.append({
                    "external_id": f"task-{task.EntryID}",
                    "source": "Teams",
                    "action": "Execute",
                    "status": "new",
                    "creation_date": normalize_date(task.CreationTime),
                    "due_date": normalize_date(task.DueDate),
                    "completed_date": normalize_date(task.DateCompleted),
                    "priority": prioritize,
                    "title": task.Subject,
                    "description": task.Body[:500],
                    "periodic": bool(task.IsRecurring),
                    "deputy": None,
                    "requester": None,
                    "type": task.Categories
                })
                count += 1
    except Exception as e:
        print("Erro ao ler Tasks:", e)
    return tasks


def sync_task_to_outlook(task, attribute):
    outlook = get_outlook()
    if not task.external_id:
        return
    if task.source == "Teams":
        entry_id = task.external_id.removeprefix("task-")
        outlook_task = outlook.GetItemFromID(entry_id)
        if attribute == 'status' and task.status == "done":
            outlook_task.Complete = True
        elif attribute == 'status' and task.status == "todo":
            outlook_task.Complete = False
        elif attribute == 'due_date' and task.status != "completed":
            outlook_task.StartDate = task.due_date
            outlook_task.DueDate = task.due_date
        outlook_task.Save()
    elif task.source == "Email":
        print("salvando email")
        entry_id = task.external_id.removeprefix("mail-")
        outlook_task = outlook.GetItemFromID(entry_id)
        if attribute == 'status' and task.status == "done":
            outlook_task.FlagStatus = 1
        elif attribute == 'status' and task.status == "todo":
            outlook_task.FlagStatus = 2
        elif attribute == 'status' and task.status == "on hold":
            outlook_task.TaskStartDate = task.due_date
            outlook_task.TaskDueDate = task.due_date
        elif attribute == 'due_date' and task.status != "completed":
            outlook_task.TaskStartDate = task.due_date
            outlook_task.TaskDueDate = task.due_date
        outlook_task.Save()



