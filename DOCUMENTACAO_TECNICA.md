# TaskHub - Documentação Técnica

## Índice
1. [Visão Geral](#visão-geral)
2. [Arquitetura do Sistema](#arquitetura-do-sistema)
3. [Componentes Principais](#componentes-principais)
4. [Banco de Dados](#banco-de-dados)
5. [Fluxos de Dados](#fluxos-de-dados)
6. [Integracões Externas](#integrações-externas)
7. [Guia de Instalação](#guia-de-instalação)
8. [Guia de Uso](#guia-de-uso)
9. [Roadmap e Melhorias](#roadmap-e-melhorias)

---

## Visão Geral

### O que é TaskHub?

**TaskHub** é uma aplicação web de gerenciamento de tarefas integrada que centraliza tarefas de múltiplas fontes de informação, permitindo o usuário gerenciar todas as suas responsabilidades em um único painel.

**Informações Gerais:**
- **Nome da Aplicação:** TaskHub
- **Autor:** Claudio Pache
- **Data de Criação:** 2026/06/12
- **Versão Testada:** 0.8.3 (2026/06/29)
- **Status:** Desenvolvimento Ativo

### Objetivo Principal

Integrar diversos aplicativos corporativos com tarefas do time ou pessoais, consolidando informações de múltiplas fontes em uma interface unificada:

- **Outlook Emails** - Emails sinalizados como tarefas
- **Outlook Tasks** - Tarefas nativas do Outlook
- **JIRA** - Tickets de projetos JIRA
- **Notas Adesivas** - Lembretes rápidos
- **MS Teams/Planner** - Cartões do Planner
- **Input Manual** - Criação manual de tarefas

---

## Arquitetura do Sistema

### Visão de Alto Nível

```
┌─────────────────────────────────────────────────────────────┐
│                    Interface Web (Kanban)                   │
│                  (Templates HTML + CSS/JS)                  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   FastAPI Web Server                        │
│                    (app.py)                                 │
│         Endpoints: /sync, /kanban, /tasks, etc             │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
┌───────▼───────┐ ┌──▼──────────┐ │
│  Conectores   │ │  Sincronização│ │
│  (outlook,    │ │  e Regras     │ │
│   jira, etc)  │ │  (intelligence)│ │
└───────┬───────┘ └──┬───────────┘ │
        │            │              │
        └────────────┼──────────────┤
                     │              │
                     │     ┌────────▼────────┐
                     │     │  SQLAlchemy ORM │
                     │     │  (models.py)    │
                     │     └────────┬────────┘
                     │              │
                     ▼              ▼
                  ┌──────────────────────────┐
                  │   SQLite (tasks.db)      │
                  │  - tasks                 │
                  │  - task_comments         │
                  └──────────────────────────┘
```

### Stack Tecnológico

| Camada | Tecnologia | Versão |
|--------|------------|--------|
| Framework Web | FastAPI | ~0.136.3 |
| Servidor ASGI | Uvicorn | latest |
| ORM de Dados | SQLAlchemy | ~2.0.50 |
| Banco de Dados | SQLite | 3.x |
| Validação de Dados | Pydantic | ~2.13.4 |
| Conectividade Windows | PyWin32 | latest |
| Requisições HTTP | Requests | ~2.32.5 |
| Automação Web | Playwright | ~1.60.0 |

### Padrões de Arquitetura

- **Model-View-Controller (MVC):** Separação entre modelos de dados, lógica de apresentação e controle
- **Service Layer Pattern:** Conectores especializados para cada integração externa
- **Repository Pattern:** SQLAlchemy como abstração de dados
- **Event-Driven:** Sincronização baseada em eventos (disparada via API)

---

## Componentes Principais

### 1. **app.py** - Servidor Web Principal

**Responsabilidade:** Orquestração central da aplicação

**Principais Endpoints:**
```
GET  /                    - Redireciona para /kanban
GET  /kanban              - Página principal com visualização Kanban
GET  /sync                - Dispara sincronização de tarefas
POST /tasks               - Cria nova tarefa manual
POST /tasks/{id}          - Atualiza atributos de tarefa existente
GET  /new-task            - Formulário para criação de nova tarefa
GET  /new-bug             - Formulário para criação de nova bug
POST /search              - Busca de tarefas
```

**Funcionalidades Principais:**
- Renderização de templates HTML com dados dinâmicos
- Tratamento de requisições HTTP
- Gerenciamento de sessões do banco de dados
- Execução de operações assíncronas (sync)

### 2. **models.py** - Modelos de Dados

**Tabelas ORM definidas:**

#### Tabela: `tasks`
```python
class Task(Base):
    __tablename__ = "tasks"
    
    # Identificadores
    id                  # Integer - Chave primária (auto-increment)
    external_id         # String - ID único da fonte externa (PK da origem)
    
    # Atributos de Origem
    source              # String - Fonte da tarefa (email, outlook, jira, manual, planner, teams)
    
    # Status e Ação
    status              # String - Status atual (new, todo, in_progress, review, done, on_hold)
    action              # String - Tipo de ação (follow-up, bug, feature, impediment)
    
    # Datas
    creation_date       # DateTime - Data de criação da tarefa
    due_date            # DateTime - Data de vencimento
    completed_date      # DateTime - Data de conclusão
    reminder_at         # DateTime - Data/hora do lembrete
    delegated_return    # DateTime - Data esperada de retorno de tarefa delegada
    last_sync           # DateTime - Última sincronização com origem
    
    # Atributos de Conteúdo
    title               # String - Título/Assunto da tarefa
    description         # String - Descrição detalhada
    priority            # String - Prioridade (low, medium, high, critical)
    type                # String - Tipo/Categoria da tarefa
    
    # Atributos Avançados
    periodic            # Boolean - Se é tarefa recorrente
    deputy              # String - Usuário responsável pela delegação
    requester           # String - Quem solicitou a tarefa
```

#### Tabela: `task_comments`
```python
class TaskComment(Base):
    __tablename__ = "task_comments"
    
    id                  # Integer - Chave primária
    task_id             # Integer - FK para tasks (relação 1-N)
    text                # String - Conteúdo do comentário
    created_at          # DateTime - Data/hora do comentário
```

### 3. **database.py** - Configuração do Banco de Dados

**Responsabilidade:** Inicialização e gerenciamento da conexão com SQLite

```python
engine = create_engine("sqlite:///tasks.db")
Session = sessionmaker(bind=engine)
Base = declarative_base()
```

**Características:**
- Banco SQLite local (sem servidor necessário)
- SQLAlchemy como abstração
- Migrations automáticas do metadata

### 4. **sync.py** - Sincronização de Dados

**Responsabilidade:** Lógica de integração com fontes externas

**Principais Funções:**

#### `sync_all()`
- Disparador principal de sincronização
- Chamada via endpoint `/sync` do API
- Executa sequencialmente:
  1. Import de emails flagged (Outlook)
  2. Import de tarefas do Outlook
  3. Import de tickets JIRA
  4. Import de cartões do Planner
  5. Aplicação de regras de inteligência
  6. Arquivamento de tarefas removidas

#### `save_card_attributes(task_id, attributes_dict)`
- Atualiza atributos de uma tarefa existente
- Mapeia mudanças de UI para banco de dados
- Sincroniza atualizações com fonte original (se suportado)

#### `save_new_manual_task()`
- Cria nova tarefa a partir de input manual
- Valida dados de entrada
- Atribui source="manual"

#### `upsert()` (Operação Genérica)
- Cria ou atualiza tarefa baseada em external_id
- Verifica duplicação por chave única
- Preserva dados existentes em updates parciais

#### `archive_missing_tasks()`
- Remove tarefas que não aparecem mais na fonte
- Implementação: marcar como archived ou deletar
- Executa após sincronização completa

#### `save_planner_cards()`
- Sincroniza cartões do MS Teams Planner
- Mapeia estrutura do Planner para modelo Task

### 5. **intelligence.py** - Lógica de Negócio

**Responsabilidade:** Regras aplicadas após sincronização

**Principais Funções:**

#### `should_show(task, current_date)`
- Determina se tarefa deve ser visível no Kanban
- Regras:
  - Tarefas vencidas (due_date < today): sempre visível
  - Tarefas com reminder: visível se reminder_at <= today
  - Tarefas on_hold: visível se delegated_return <= today
  - Outros: baseado em status e configuração

#### `apply_rules(task_list)`
- Executa regras de negócio automáticas
- Exemplos (a implementar):
  - Prioridade automática por tipo
  - Status automático por padrão
  - Alertas por vencimento

#### `parse_new_task_text(text)`
- Processa texto de entrada manual
- Extrai título, descrição, prioridade, due_date
- Retorna dicionário estruturado

#### `parse_planner_cards(planner_data)`
- Normaliza dados do Planner para formato Task
- Mapeia campos específicos do Planner

#### `normalize_status(status_string)`
- Normaliza diferentes nomenclaturas de status
- Mapa de conversão:
  - "novo", "new", "criado" → "new"
  - "todo", "a_fazer", "planejado" → "todo"
  - "em_progresso", "in_progress", "fazendo" → "in_progress"
  - "revisão", "review", "pr" → "review"
  - "concluído", "done", "completo" → "done"
  - "suspenso", "on_hold", "parado" → "on_hold"

### 6. **outlook_mapi.py** - Integração Outlook

**Responsabilidade:** Leitura de dados do Outlook via COM/Win32

**Principais Funções:**

#### `get_flagged_emails()`
- Conecta ao Outlook via pywin32
- Obtém lista de emails com flag
- Extrai campos:
  - Subject → title
  - Body → description
  - ReceivedTime → creation_date
  - Importance → priority
  - Categories → type
  - EntryID → external_id

**Atributos ao Criar:**
- source: "email"
- action: "follow-up" (padrão)
- status: "new"
- periodic: false
- deputy: None

#### `get_outlook_tasks()`
- Sincroniza tarefas nativas do Outlook
- Mapeia campos Outlook para modelo Task
- Sincroniza atualizações bidirecionais

### 7. **jira.py** - Integração JIRA

**Responsabilidade:** Conexão com JIRA via API REST

**Principais Funções:**

#### `get_jira_tasks()`
- Conecta ao JIRA Server/Cloud
- Filtra apenas:
  - Tickets atribuídos ao usuário
  - Tickets com status "Aberto" ou "Em Progresso"
- Mapeia campos JIRA:
  - key → external_id
  - summary → title
  - description → description
  - duedate → due_date
  - priority → priority

**Atributos ao Criar:**
- source: "jira"
- type: (extraído do tipo de issue)

### 8. **planner_connector.py** - Integração MS Planner

**Responsabilidade:** Conexão com MS Planner/Teams

**Funcionalidades:**
- Autenticação via Microsoft Graph API
- Sincronização de cartões do Planner
- Mapeamento de buckets do Planner para status
- Integração com tarefas do Outlook (que usam backend do Planner)

### 9. **render_html.py** - Renderização de Templates

**Responsabilidade:** Geração dinâmica de HTML

**Principais Funções:**

#### `render_kanban(tasks, filters)`
- Renderiza visualização completa do Kanban
- Agrupa tarefas por status normalizado
- Aplica filtros por tipo, fonte, prioridade
- Retorna HTML renderizado

#### `render_task_card(task)`
- Cria HTML individual de um card de tarefa
- Inclui: título, descrição, prioridade, datas
- Eventos: click, right-click para ações

#### `render_new_task_page()`
- Formulário para criação manual de tarefa
- Campos: título, descrição, prioridade, due_date, tipo

#### `render_new_bug_page()`
- Formulário especializado para criação de bug
- Campos adicionais: descrição de steps, resultado esperado

### 10. **Estrutura de Templates HTML**

**static/css/kanban.css**
- Estilos do Kanban board
- Layout responsivo
- Estilos de cards por prioridade
- Animações de drag-and-drop

**templates/kanban.html**
- Template base do Kanban
- Seções para cada status de coluna
- Integração com JavaScript para interatividade

**templates/task_card.html**
- Template individual do card de tarefa
- Exibição de metadados
- Botões de ação

**templates/kanban_column.html**
- Template de coluna do Kanban
- Agrupa cards do mesmo status

---

## Banco de Dados

### Localização
- **Arquivo:** `tasks.db` (SQLite)
- **Localização:** Raiz do projeto

### Schema

#### Tabela: `tasks`
```sql
CREATE TABLE tasks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id         VARCHAR UNIQUE,
    source              VARCHAR,
    action              VARCHAR,
    status              VARCHAR,
    creation_date       DATETIME,
    due_date            DATETIME,
    completed_date      DATETIME,
    priority            VARCHAR,
    title               VARCHAR,
    description         VARCHAR,
    periodic            BOOLEAN,
    deputy              VARCHAR,
    type                VARCHAR,
    reminder_at         DATETIME,
    delegated_return    DATETIME,
    requester           VARCHAR,
    last_sync           DATETIME
);
```

#### Tabela: `task_comments`
```sql
CREATE TABLE task_comments (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id             INTEGER NOT NULL,
    text                VARCHAR NOT NULL,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id)
);
```

### Operações Principais

| Operação | Função | Arquivo |
|----------|--------|---------|
| Select | SQLAlchemy Query | sync.py, app.py |
| Insert | upsert() | sync.py |
| Update | save_card_attributes() | sync.py |
| Delete | archive_missing_tasks() | sync.py |

---

## Fluxos de Dados

### 1. Fluxo: Sincronização de Emails Flagged

```
1. Usuário clica "Sync" no Kanban
   ↓
2. Requisição GET /sync
   ↓
3. app.sync_all() é chamado
   ↓
4. outlook_mapi.get_flagged_emails()
   ├─ Conecta ao Outlook via WIN32
   ├─ Filtra emails com flag
   └─ Extrai metadados
   ↓
5. sync.py upsert() por cada email
   ├─ external_id único por email
   ├─ Verifica duplicação
   └─ Cria ou atualiza no banco
   ↓
6. intelligence.apply_rules()
   ├─ Valida status
   ├─ Aplica prioridade automática
   └─ Marca para visibilidade
   ↓
7. Resposta: "OK - N tarefas sincronizadas"
```

### 2. Fluxo: Visualização no Kanban

```
1. Usuário acessa /kanban
   ↓
2. app.kanban() endpoint
   ↓
3. Executa:
   a. get_visible_tasks() (query com filtros)
   b. Para cada task: should_show() (aplica lógica de visibilidade)
   ↓
4. Agrupa tarefas por status
   ├─ normalize_status() mapeia nomenclaturas
   └─ Ordena por prioridade/data
   ↓
5. render_kanban(grouped_tasks, filters)
   ├─ Cria colunas por status
   ├─ Para cada task: render_task_card()
   └─ Renderiza HTML final
   ↓
6. Retorna HTML ao navegador
```

### 3. Fluxo: Mudança de Status via Kanban

```
1. Usuário right-click em card → "Mover para Done"
   ↓
2. JavaScript envia POST /tasks/{id}
   └─ Payload: { status: "done", action: "..."}
   ↓
3. app recebe requisição
   ├─ Valida dados (Pydantic)
   └─ Chama sync.save_card_attributes()
   ↓
4. save_card_attributes()
   ├─ Atualiza banco local
   └─ Sincroniza com origem (Outlook, JIRA)
   ↓
5. Retorna confirmação
   ↓
6. JavaScript atualiza UI (sem reload full)
```

### 4. Fluxo: Criação Manual de Tarefa

```
1. Usuário acessa /new-task
   ↓
2. Visualiza formulário (render_new_task_page())
   ↓
3. Preenche: título, descrição, prioridade, due_date, tipo
   ↓
4. Submete POST /tasks
   ├─ Parse dos dados com Pydantic
   ├─ intelligence.parse_new_task_text() (extrai estrutura)
   └─ Validação
   ↓
5. sync.save_new_manual_task()
   ├─ source = "manual"
   ├─ status = "new"
   ├─ Gera external_id único
   └─ Insere no banco
   ↓
6. Redireciona para /kanban
   ├─ Nova tarefa visível
   └─ Confirmação exibida
```

---

## Integrações Externas

### 1. Microsoft Outlook

**Tipo:** Desktop Integration (COM/Win32)
**Protocolo:** MAPI via pywin32
**Autenticação:** Windows user logado
**O que sincroniza:**
- Emails com flag
- Tarefas nativas
- Categorias para tipo

**Bidirecionais:** Sim
- Mudanças de status no Kanban → atualizadas no Outlook

**Frequência:** Manual (botão Sync)

### 2. JIRA

**Tipo:** API REST
**Autenticação:** API Token (a configurar em env/config)
**Endpoints Utilizados:**
- `GET /rest/api/3/search` - Buscar tickets
- `POST /rest/api/3/issue/{key}/comment` - Adicionar comentários

**O que sincroniza:**
- Tickets atribuídos ao usuário
- Status "Aberto" ou "Em Progresso"
- Campos: key, summary, description, duedate, priority

**Bidirecionais:** Sim (comentários, transições de status)

**Frequência:** Manual (botão Sync JIRA)

### 3. MS Teams / Planner

**Tipo:** Microsoft Graph API
**Autenticação:** OAuth2 (Microsoft Identity)
**O que sincroniza:**
- Cartões do Planner
- Status dos cartões
- Tarefas do Teams

**Requisito:** Está integrado com Outlook Tasks (mesmo backend)

**Bidirecionais:** Sim

**Frequência:** Manual (botão Sync Planner)

---

## Guia de Instalação

### Pré-requisitos

- **Python:** 3.10 ou superior
- **Sistema Operacional:** Windows (requerido para pywin32/Outlook MAPI)
- **Outlook:** 2016 ou superior (instalado e configurado)
- **pip:** Gerenciador de pacotes Python

### Passo 1: Clonar Repositório

```bash
git clone <repository-url>
cd TaskHub
```

### Passo 2: Criar Ambiente Virtual

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# MacOS/Linux (não suportado atualmente)
python3 -m venv .venv
source .venv/bin/activate
```

### Passo 3: Instalar Dependências

```bash
pip install -r requirements.txt
```

### Passo 4: Configurar Variáveis de Ambiente

Criar arquivo `.env` na raiz:

```env
# Outlook
OUTLOOK_ENABLED=true

# JIRA (se usar integração)
JIRA_SERVER=https://seu-jira.atlassian.net
JIRA_USER=seu-email@empresa.com
JIRA_TOKEN=seu-api-token

# Planner/Teams
TEAMS_CLIENT_ID=seu-client-id
TEAMS_CLIENT_SECRET=seu-secret
```

### Passo 5: Inicializar Banco de Dados

```bash
# SQLAlchemy criará automaticamente na primeira execução
# Ou manualmente:
python -c "from database import engine, Base; Base.metadata.create_all(engine)"
```

### Passo 6: Executar Servidor

```bash
# Desenvolvimento (com auto-reload)
python -m uvicorn app:app --reload

# Produção
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

### Passo 7: Acessar Aplicação

```
http://localhost:8000/kanban
```

---

## Guia de Uso

### Página Principal - Kanban

**URL:** `http://localhost:8000/kanban`

**Funcionalidades:**

1. **Visualização por Colunas de Status**
   - Cada coluna representa um status diferente
   - Cards coloridos por prioridade
   - Drag-and-drop entre colunas (planejado)

2. **Filtros Disponíveis**
   - Por **Tipo/Categoria:** Dropdown com tipos únicos
   - Por **Fonte:** Email, Outlook, JIRA, Manual, Planner
   - Por **Prioridade:** Low, Medium, High, Critical

3. **Ações sobre Tasks**
   - **Right-click:** Menu contextual
     - Alterar status
     - Alterar prioridade
     - Editar atributos
     - Adicionar comentário
     - Deletar/Arquivar
   - **Click:** Ver detalhes completos (planejado)

4. **Botões de Sincronização**
   - **Sync Outlook:** Importa emails e tarefas
   - **Sync JIRA:** Importa tickets JIRA
   - **Sync Planner:** Importa cartões do Teams
   - **Sync All:** Executa todas as sincronizações

### Criar Nova Tarefa

**URL:** `http://localhost:8000/new-task`

**Campos:**
- **Título:** Obrigatório
- **Descrição:** Opcional
- **Prioridade:** Dropdown (Low, Medium, High, Critical)
- **Due Date:** Data de vencimento (opcional)
- **Tipo:** Categoria da tarefa
- **Ação:** Tipo de ação (Follow-up, Bug, Feature, Impediment)

**Submissão:**
- Validação no cliente (JavaScript)
- Validação no servidor (Pydantic)
- Inserção no banco com source="manual"

### Reportar Bug

**URL:** `http://localhost:8000/new-bug`

**Campos Adicionais:**
- **Steps to Reproduce:** Passos para reproduzir
- **Expected Behavior:** Comportamento esperado
- **Actual Behavior:** Comportamento atual

---

## Roadmap e Melhorias

### v0.9.0 - Planejado

- [ ] Drag-and-drop funcional (atualmente apenas visualização)
- [ ] Comentários inline no Kanban
- [ ] Filtro por data de vencimento
- [ ] Exportar tarefas (CSV, Excel)
- [ ] Temas claro/escuro

### v1.0.0 - Produção

- [ ] Autenticação de usuário (se multi-usuário)
- [ ] Persistência de filtros por usuário
- [ ] Dashboard com métricas
- [ ] Relatórios e análises
- [ ] Notificações em tempo real (WebSocket)
- [ ] Integração com Slack

### Melhorias Técnicas Sugeridas

1. **Performance**
   - Implementar cache de consultas frequentes
   - Lazy loading de comentários
   - Pagination no Kanban (para >1000 tasks)

2. **Confiabilidade**
   - Adicionar logging centralizado
   - Tratamento de exceções mais robusto
   - Retry automático em sincronizações

3. **Funcionalidades**
   - Suporte a recorrências (tarefas periódicas)
   - Sistema de delegação com aprovação
   - Integração com calendário (iCal)
   - Suporte a markdown na descrição
   - Time estimado e horas apontadas

4. **Arquitetura**
   - Separar frontend (React/Vue) do backend
   - API GraphQL (além de REST)
   - Testes unitários e de integração
   - Docker para deployment

5. **Disponibilidade**
   - Deploy em cloud (AWS, Azure, GCP)
   - Modo offline com sincronização posterior
   - Banco de dados em cloud (PostgreSQL, MongoDB)
   - Suporte a mobile via PWA

---

## Troubleshooting

### Erro: "ModuleNotFoundError: No module named 'win32com'"

**Solução:**
```bash
pip install pywin32
python -m pip install --upgrade pypiwin32
```

### Outlook não conecta

**Causas possíveis:**
- Outlook não está aberto
- Versão do Outlook incompatível
- Usuário não tem permissões MAPI

**Solução:**
- Abrir Outlook antes de sincronizar
- Verificar versão do Outlook (2016+)
- Executar como Administrador

### JIRA retorna 401 Unauthorized

**Causa:** Token JIRA inválido ou expirado

**Solução:**
- Gerar novo API token em `https://seu-jira.atlassian.net/secure/ViewProfile.jspa`
- Atualizar `.env`
- Reiniciar servidor

### Banco de dados corrompido

**Solução:**
```bash
# Backup
copy tasks.db tasks.db.backup

# Recriar
rm tasks.db
python -c "from database import engine, Base; Base.metadata.create_all(engine)"
```

---

## Referências e Recursos

### Documentação Oficial
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [PyWin32 Documentation](https://pywin32.readthedocs.io/)
- [JIRA API](https://developer.atlassian.com/cloud/jira/rest/v3/)
- [Microsoft Graph API](https://docs.microsoft.com/en-us/graph/)

### Arquivos Principais do Projeto
- `app.py` - Servidor e endpoints (550+ linhas)
- `sync.py` - Sincronização e lógica de upsert
- `models.py` - Definição de tabelas
- `intelligence.py` - Regras de negócio
- `outlook_mapi.py` - Integração Outlook
- `jira.py` - Integração JIRA
- `planner_connector.py` - Integração Planner
- `render_html.py` - Renderização de templates

### Histórico de Versões

Ver arquivo `CHANGELOG.MD` para histórico completo de releases.

---

## Contato e Contribuição

**Autor:** Claudio Pache

Para contribuições ou dúvidas, consulte o repositório do projeto.

---

## Licença

[Adicionar informações de licença conforme apropriado]

---

**Documento Gerado:** 2026-07-31
**Versão da Documentação:** 1.0
**Status:** Completo e Atualizado
