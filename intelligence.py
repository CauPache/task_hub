"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12


"""

from datetime import datetime, timedelta, date
import re


def parse_date(date_str: str):
    parts = date_str.split("/")
    if len(parts) == 3:
        day, month, year = map(int, parts)
    elif len(parts) == 2:
        day, month = map(int, parts)
        year = date.today().year
    else:
        raise ValueError("Invalid date format")
    parsed = date(year, month, day)
    # ajuste automático para datas passadas (opcional)
    if parsed < date.today():
        parsed = parsed.replace(year=parsed.year + 1)
    return parsed


def apply_rules(task):
    # ON HOLD → reminder
    if task.status == "blocked":
        task.due_date = datetime.now() + timedelta(days=7)
    # DELEGATION
    if task.deputy:
        task.status = "blocked"
        task.delegated_return = datetime.now() + timedelta(days=2)
    # INBOX ZERO
    if task.source == "Email" and task.action == "":
        task.action = "followup"
        # INBOX ZERO
    if task.completed_date and task.status != "done":
        task.status = "done"
    return task


def should_show(task):
    # nunca mostrar arquivadas
    if task.status == "archived":
        return False
    # esconder concluídas ha mais de 7 dias
    if (
        task.status == "done"
        and task.completed_date
        and task.completed_date + timedelta(days=7) < datetime.now()
    ):
        return False
    # sem prazo sempre aparece
    if not task.due_date:
        return True
    # com prazo aparece 8 dias antes
    return datetime.now() >= (
        task.due_date - timedelta(days=8)
    )


def parse_new_task_text(task_text):
    print("parsing")
    due_date = None
    requester = None
    task_type = None

    # 0. Extract priority
    priority_match = re.search(r"\*(\w+)", task_text)
    if priority_match:
        priority_number = priority_match.group(1)
        task_text = re.sub(r"\*\w+", "", task_text)
        if priority_number == "1":
            task_priority = "importante"
        else:
            task_priority = "necessario"
    else:
        task_priority = "necessario"

    # 1. Extract due date //DD/MM/YYYY
    date_match = re.search(r"//(\d{2}/\d{2}(?:/\d{4})?)",  task_text)
    if date_match:
        due_date = parse_date(date_match.group(1))
        task_text = re.sub(r"//\d{2}/\d{2}(?:/\d{4})?", "", task_text)
    else:
        if task_priority == "importante":
            due_date = date.today()
        else:
            due_date = date.today() + timedelta(days=1)

    # 2. Extract requester @name
    requester_match = re.search(r"@(\w+)", task_text)
    if requester_match:
        requester = requester_match.group(1)
        task_text = re.sub(r"@\w+", "", task_text)
    else:
        requester = "Pache, Claudio"

    # 3. Extract type #tag
    type_match = re.search(r"#(\w+)", task_text)
    if type_match:
        task_type = type_match.group(1)
        task_text = re.sub(r"#\w+", "", task_text)
    else:
        task_type = ""

    # 4. Clean title
    remain_text = re.sub(r"\s+", " ", task_text).strip()
    words = remain_text.split("-")
    title = words[0] if words else ""
    description = remain_text

    return {
        "title": title,
        "due_date": due_date,
        "requester": requester,
        "type": task_type,
        "description": description,
        "priority": task_priority
    }


def parse_planner_cards(card_text):
    DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
    linhas = [l.strip() for l in card_text.split("\n") if l.strip()]
    titulo = linhas[0][:20]
    if titulo == "Nome da Tarefa":
        return
    descricao = linhas[0]
    due_date = None
    # Se a segunda linha é uma data
    if len(linhas) > 1 and DATE_RE.match(linhas[1]):
        due_date = datetime.strptime(linhas[1], "%d/%m/%Y").date()
        prioridade = linhas[2] if len(linhas) > 2 else None
    else:
        prioridade = linhas[1] if len(linhas) > 1 else None
    return {
        "title": titulo,
        "description": descricao,
        "due_date": due_date,
        "priority": prioridade,
    }


def normalize_date(dt):
    if dt is None:
        return None
    if isinstance(dt, str) and "T" in dt:
        print(dt)
        dt=datetime.fromisoformat(dt).replace(tzinfo=None)
    if dt.year > 2300:
        return None
    return dt


