##APP_NAME: TaskHub

###CREATION_DATE: 2026/06/12

###LAST_TESTED_VERSION: 0.3.2 - 2026/06/22


##OBJECTIVE: Integrar diversos aplicativos com tarefas do time ou pessoais como :
    A) Outlook emails
    B) Outlook tasks
    C) JIRA
    D) Notas adesivas
    E) Manual input
    F) MS Teams/Planner

## ARCHITECTURE_FLOW:

### Import dos emails com flag
    1) server rodando em FastAPI : ativar com > python.exe -m uvicorn app:app --reload
    2) pagina no swagger (melhorar) chama no app.py o /sync
    3) get_flagged_emails() no outllok_mapi.py usa win32 pra ler emails (filtro)
    4) sync_all chama função upsert em sync.py que salva dados no banco
        * database.py com SQLAlchemy e models.py com class contendo campos
        * se nao existe cria task
        * se existe atualiza titulo e status (revisar)
    5) executa função apply_rules de intelligence.py (revisar)
    6) retorna status=ok pro swagger

#### Atributos AO CRIAR:
    external_id -> identifica PK da task do outlook
    source -> no caso do outlook , sempre "email" (outros JIRA, Teams, manual)
    action -> *** ALTERAR NA TELA DO KANBAN??? padrão é follow-up
    status -> new (outros so quando mover pelo kanban)
    creation_date -> data de recebimento do email
    due_date-> pega da task -*** ALTERAR NO KANBAN? OU NO OULOOK?
    priority --> vem do ponto de exclamação
    title -> subject do email
    description --: *** ERRO AO EXTRAIR - seria body do email
    periodic : para email sempre false
    deputy: para email sempre None
    type: vem da Categorie do email

#### Atributos a serem atualizados
    action
    status
    due_date
    type

### Visualização das tasks
    /KANBAN 
        1) peça função kanban() chama função  get_visible_tasks()
	2) usa SQLAlchemy pra fazer query 
	3) usa função should_show() do intelligence.py pra ver datas
        4) chama função render_kanban() com resultado da query e intelligence
	5) usa função normalize status() pra agrupar nomes diferentes do mesmo status
	6) chama render_task_card(task) para cada id
	7) chama render_template com arquivo "task_card.html" 
	8) chama render_template com arquivo kanban_column.html
	9) chama render_template com arquivo kanban.html


### Import do JIRA
### Import MS Teams
### Input Manual (ler texto ou campos)
### Atualizar Email
### Atualizar JIRA 
### Mover cards no Kanban
### Alertas e reports


## STRUCUTURE:
    main folder
    |
    |-static
        |-css
          |
          kanban.css
    |-templates
        |
        kanban.html
    app.py
    sync.py

 
    
