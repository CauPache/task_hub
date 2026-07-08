"""
App: TaskHub
Author: Claudio Pache
Date: 2026/06/12

"""

import requests

JIRA_URL = "http://SEU_JIRA/rest/api/2/search"
JIRA_USER = "usuario"
JIRA_PASS = "senha"

def get_jira_tasks():
    res = requests.get(
        JIRA_URL,
        params={"jql": "assignee=currentUser()"},
        auth=(JIRA_USER, JIRA_PASS)
    )

    data = res.json()

    tasks = []

    for issue in data.get("issues", []):
        tasks.append({
            "external_id": f"jira-{issue['key']}",
            "source": "JIRA",
            "action": "analise",
            "status": issue["fields"]["status"]["name"],
            "creation_date": None,
            "due_date": None,
            "priority": "necessario",
            "title": issue["fields"]["summary"],
            "description": "",
            "periodic": False,
            "deputy": None,
            "type": "projeto"
        })

    return tasks
