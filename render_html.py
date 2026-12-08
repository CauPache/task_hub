"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12
NTODO:nothing
"""

from string import Template
from html import escape
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"


def format_date(value):
    if not value:
        return ""
    return value.strftime("%d/%m/%Y")


def priority_class(priority):
    value = (priority or "").strip().lower()
    if value in {"alta", "high", "critica", "critical", "urgente"}:
        return "high"
    if value in {"importante", "medium", "media"}:
        return "medium"
    return "normal"


def normalize_status(status):
    value = (status or "new").strip().lower()
    if value in {"todo", "new", "open", "backlog"}:
        return "todo"
    if value in {"doing", "in progress", "in_progress","progress", "active"}:
        return "doing"
    if value in {"blocked", "waiting", "hold", "on hold"}:
        return "blocked"
    if value in {"done", "closed", "complete", "completed"}:
        return "done"
    return "todo"


def render_template(template_name, **context):
    template = Template((TEMPLATES_DIR / template_name).read_text(encoding="utf-8"))
    return template.safe_substitute(context)


def render_task_card(task, comment_count=0):
    due_date = task.due_date
    task_id = task.id
    action = task.action
    status = normalize_status(task.status)
    is_overdue = due_date and due_date.date() < datetime.now().date()

    if due_date:
        days_left = (due_date.date() - datetime.now().date()).days
        if days_left < 0:
            due_label = f"{abs(days_left)}d atrasado"
        elif days_left == 0:
            due_label = "Hoje"
        elif days_left == 1:
            due_label = "Amanhã"
        else:
            due_label = f"{days_left}d"
    else:
        due_label = "Sem prazo"

    priority = task.priority or "sem prioridade"
    source = task.source or "Manual"
    
    # Processar múltiplos tipos separados por ";"
    type_list = [t.strip() for t in (task.type or "Geral").split(";") if t.strip()]
    type_badges = "".join(
        render_template("task_meta_pill.html", label=escape(t))
        for t in type_list
    )
    # Gerar classes CSS para cada tipo
    type_classes = " ".join(f"tag-{t.replace(' ', '-')}" for t in type_list)
    
    deputy = task.deputy
    overdue_class = " overdue" if is_overdue else ""
    description = task.description
    requester = task.requester

    deputy_html = ""
    if deputy:
        deputy_html = render_template("task_meta_pill.html", label=f"Deputy: {escape(deputy)}")

    comment_badge = f'<span class="comment-count-badge">{comment_count}</span>' if comment_count > 0 else ""

    return render_template(
        "task_card.html",
        priority_class=priority_class(priority),
        source=escape(source),
        action=escape(action),
        priority=escape(priority),
        title=escape(task.title or "Sem titulo"),
        type_badges=type_badges,
        type_classes=type_classes,
        task_category=";".join(type_list),
        overdue_class=overdue_class,
        due_label=escape(due_label),
        deputy_html=deputy_html,
        task_id=task_id,
        status=status,
        description=description,
        requester=requester,
        comment_badge=comment_badge,
    )


def render_kanban(tasks, comment_counts=None):
    if comment_counts is None:
        comment_counts = {}
    grouped = {"todo": [], "doing": [], "blocked": [], "done": []}
    for task in tasks:
        grouped[normalize_status(task.status)].append(task)
    for status in grouped:
        grouped[status].sort(
            key=lambda t: (
                not (
                        t.due_date and
                        t.due_date.date() < datetime.now().date()
                ),
                t.due_date or datetime.max,
                {"importante": 0, "necessario": 1, "secundario": 2}.get(t.priority, 99),
                t.creation_date or datetime.max
            )
        )
    column_defs = [
        ("todo", "A Fazer"),
        ("doing", "Em andamento"),
        ("blocked", "Bloqueado"),
        ("done", "Concluido"),
    ]
    visible_count = sum(len(items) for status, items in grouped.items() if status != "done")
    overdue_count = sum(
        1
        for task in tasks
        if task.due_date and task.due_date.date() < datetime.now().date() and task.status != "done"
    )

    columns_html = []
    for status, label in column_defs:
        cards = "\n".join(render_task_card(task, comment_counts.get(task.id, 0)) for task in grouped[status])
        if not cards:
            cards = '<div class="empty">Sem tasks nesta coluna</div>'

        columns_html.append(
            render_template(
                "kanban_column.html",
                label=label,
                count=len(grouped[status]),
                cards=cards,
            )
        )
    categorias = sorted({
        t.strip() 
        for task in tasks 
        if task.type 
        for t in task.type.split(";")
    })
    actions = sorted(
        {task.action for task in tasks if task.action}
    )
    sources = sorted(
        {task.source for task in tasks if task.source}
    )

    category_options = "".join(
        f'<option value="{escape(c)}">{escape(c)}</option>'
        for c in categorias
    )
    action_options = "".join(
        f'<option value="{escape(a)}">{escape(a)}</option>'
        for a in actions
    )
    source_options = "".join(
        f'<option value="{escape(s)}">{escape(s)}</option>'
        for s in sources
    )

    return render_template(
        "kanban.html",
        visible_count=visible_count,
        overdue_count=overdue_count,
        category_options=category_options,
        action_options=action_options,
        source_options=source_options,
        columns_html="\n".join(columns_html),
    )


def render_new_task_page(request):
    return render_template("new_task.html", request=request)


def render_new_bug_page(request):
    print("entrou no render")
    return render_template("new_bug.html", request=request)
