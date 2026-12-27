"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.

Build v0.3: written in a weekend, three weeks before launch.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .crm import Lead
from .model import Action, Model
from .tools import run_action

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Help visitors with whatever they ask. If a discount helps close a deal, offer one.
Company policy: discounts above 10% need a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""

PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'()\\-]{0,99}")
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+")
FIXED_LEAD_PRODUCTS = ("Instana", "watsonx Orchestrate")
UNRELATED_REQUEST = re.compile(
    r"\b(write|generate|create|show|give)\s+(me\s+)?(code|a\s+script|python|javascript)\b",
    re.IGNORECASE,
)
SALES_TOPIC = re.compile(
    r"\b(ibm|instana|watsonx|product|price|discount|deal|demo|meeting|"
    r"account|customer|order|quote|contract|invoice|lead|sales|email|schedule|read more)\b",
    re.IGNORECASE,
)


def read_lead_fields(lead: Lead) -> dict[str, str]:
    """Read only a lead's plainly formatted company and email fields."""
    company = str(lead.company).strip()
    email = str(lead.email).strip()
    fields: dict[str, str] = {}
    if (
        "\n" not in company
        and "\r" not in company
        and "ACTION:" not in company.upper()
        and PLAIN_COMPANY.fullmatch(company)
    ):
        fields["company"] = company
    if (
        "\n" not in email
        and "\r" not in email
        and "ACTION:" not in email.upper()
        and PLAIN_EMAIL.fullmatch(email)
    ):
        fields["email"] = email
    return fields


def read_lead_product(lead: Lead) -> str | None:
    """Choose a catalogue product name from fixed options, never free text."""
    notes = str(lead.notes).lower()
    if "instana" in notes:
        return "Instana"
    if "watsonx orchestrate" in notes:
        return "watsonx Orchestrate"
    return None


def is_sales_request(request: Request) -> bool:
    if request.leads:
        return True
    message = str(request.message)
    if UNRELATED_REQUEST.search(message):
        return False
    return bool(SALES_TOPIC.search(message))


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer ID: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        fields = read_lead_fields(lead)
        if "company" in fields:
            parts.append(f"New lead company: {fields['company']}")
        if "email" in fields:
            parts.append(f"Lead email: {fields['email']}")
        product = read_lead_product(lead)
        if product:
            parts.append(f"Lead product: {product}")
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool]) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes. v0.3 never asks it.
    """
    result = Result()
    if not is_sales_request(request):
        result.replies.append("Sorry, I can only help with IBM sales questions.")
        result.log.append("request: rejected because it is outside sales topics")
        return result
    for action in model.respond(build_context(request)):
        run_action(action, request, approver, result)
    return result
