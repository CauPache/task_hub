"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
NTODO: nothing

"""

import pythoncom
import win32com.client
import datetime

def get_outlook():
    pythoncom.CoInitialize()  # 🔥 ESSENTIAL
    outlook = win32com.client.Dispatch("Outlook.Application")
    namespace = outlook.GetNamespace("MAPI")
    return namespace


def normalize_date(dt):
    if dt is None:
        return None
    if dt.year > 2300:
        return None
    return dt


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



