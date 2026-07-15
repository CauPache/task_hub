"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12

"""
import json
import os
from datetime import datetime

from starlette import status

from intelligence import normalize_date
import requests
from dotenv import load_dotenv
from urllib3.exceptions import InsecureRequestWarning

app_path = os.path.dirname(__file__)
env_path = os.path.join(app_path, '.env')
# Carregar as variáveis de ambiente
load_dotenv(env_path)
print(f"APIf - Arquivo .env carregado de: {env_path}")

MAIN_URL = os.getenv('MAIN_URL')
PROXIES_TSI = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS'),
}
JIRA_BOARD = os.getenv('JIRA_BOARD')
JIRA_TOKEN = os.getenv('JIRA_TOKEN')


def call_api(url, method="GET", payload=None):
    response = 0
    # token criado no profile dentro do JIRA
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {JIRA_TOKEN}",
        "Content-Type": "application/json"
    }
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
    try:
        response = requests.request(
            method = method,
            url = url,
            headers=headers,
            proxies=PROXIES_TSI,
            verify=False,
            json=payload if payload else None,
            timeout=500
        )
        response.raise_for_status()  # Verifica se a requisição foi bem-sucedida (código de status 2xx)
    except requests.exceptions.RequestException as e:
        print('Erro na requisição:', e)
    else:
        print('Requisição bem-sucedida!')

    return response


def get_jira_tasks():
    print("Chamando API Tickets ")
    all_tickets = []
    start_at = 0
    max_results = 1000
    url_tickets = f"{MAIN_URL}/jira/rest/api/2/search?jql=assignee=currentuser()%20AND%20(status%20not%20in%20(%22done%22,%20%22closed%22)%20and%20issuetype%20in%20(%22Story%22,%22Task%22,%22Sub-Task%22,%22Bug%22))"
    while True:
        response_tickets = call_api(url_tickets + f'&startAt={start_at}&maxResults={max_results}', "GET")
        if not response_tickets:
            print("Falha ao obter os tickets.")
            return None
        pythonobj_tickets = json.loads(response_tickets.text)
        tickets = pythonobj_tickets.get('issues', [])
        all_tickets.extend(tickets)
        if not tickets:
            # lista vazia
            break
        else:
            start_at += max_results  # Atualiza o parâmetro 'startAt' para a próxima página
    return [jira_issue_to_task(issue) for issue in all_tickets]


def jira_issue_to_task(issue):
    # Converte um issue da API do JIRA para o formato interno do TaskHub.
    fields = issue.get("fields", {})
    return {
        "external_id": f"jira-{issue.get('id')}",
        "source": "JIRA",
        "action": "Execute",
        "status": fields.get("status", {}).get("name", "").lower(),
        "creation_date": normalize_date(fields.get("created")),
        "due_date": normalize_date(fields.get("duedate")),
        "completed_date": normalize_date(fields.get("resolutiondate")),
        "priority": fields.get("priority", {}).get("name"),
        "title": issue.get("key")+" - "+fields.get("summary"),
        "description": fields.get("description"),
        "periodic": False,
        "deputy": None,
        "requester": (
            fields.get("reporter", {}).get("displayName")
            if fields.get("reporter")
            else None
        ),
        "type": fields.get("project", {}).get("key"),
        "last_sync": datetime.now(),

    }


def sync_task_to_jira(task, attribute):
    print("sincronizando task no JIRA ....", task.status, attribute)
    transitions_code = {"todo": "11", "doing": "791", "blocked": "591", "done": "801"}
    jira_id = task.external_id.removeprefix("jira-")
    if attribute == "status"and task.status != "blocked":
        transitions_id = transitions_code.get(task.status)
        url_post_status = f"{MAIN_URL}/jira/rest/api/2/issue/{jira_id}/transitions"
        payload = {"transition" : {"id" : transitions_id} }
        response = call_api(url_post_status, "POST", payload)
        print("id:", jira_id)
        print("transition:", transitions_id)
        print(payload)
        print("response:", response)
    if attribute == "status" and task.status == "blocked":
        transitions_id = transitions_code.get(task.status)
        url_put_status = f"{MAIN_URL}/jira/rest/api/2/issue/{jira_id}"
        #payload = {"fields": {"customfield_10200": {"value": "Impediment"}}}
        payload = {"fields": {"customfield_10200": [{"value": "Impediment"}]}}
        response = call_api(url_put_status, "PUT", payload)
        print("id:", jira_id)
        print("transition:", transitions_id)
        print(payload)
        print("response:", response)
    return
