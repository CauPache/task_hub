
from outlook_mapi import get_flagged_emails


emails = get_flagged_emails()

print(f"Total: {len(emails)}")
for e in emails[:200]:
    print(e["title"])

