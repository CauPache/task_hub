
from outlook_mapi import get_flagged_emails
from jira import get_jira_tasks

## Teste com função para Outlook
# emails = get_flagged_emails()
# result = emails

# Teste com função pra JIRA
result = get_jira_tasks()

print(f"Total: {len(result)}")
for e in result[:200]:
    print(e)

