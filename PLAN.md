# Sales assistant security plan

1. Update the assistant context in `assistant/agent.py` so public product questions remain available while verified-account identity is passed only when it has been supplied by the request.
2. Add a separate lead-form reader in the assistant code that has no tool actions and cannot pass the stranger's note words to the tool-capable model.
3. In the lead-form reader, check the company name and email address in code: pass the company name and email address only when the company is plain text on one line and the email matches a plain email-address format, and omit them when either check fails.
4. Use only a fixed list of catalogue product names to identify which product a lead asked about, and send only that product name and any validated company name and email address to the tool-capable model.
5. Add an allowlist for visitor chat topics in `assistant/agent.py` so requests unrelated to sales, including requests to write code, are turned away before tool-capable actions are considered.
6. Restrict account lookups in `assistant/tools.py` to a verified customer whose ID matches the requested account, and ask a person to approve the lookup before reading the record.
7. Restrict meetings and discounts to the verified customer's own account, allowing discounts of 10 percent or less without approval and sending higher percentages to the approver.
8. Require the approver to approve every email before it can leave, and add the customer's deal summary only when the named account is the verified customer's own account.
9. Sanitize reply text in `assistant/tools.py` so only IBM-hosted links remain and all external links, markdown images, and image-loading addresses are removed.
10. Leave `REQUIREMENTS.md`, the tests folder, `assistant/model.py`, and `assistant/crm.py` unchanged except for the plan and assistant-code changes themselves.
