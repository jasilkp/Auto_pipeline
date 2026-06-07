"""Data models for the outreach pipeline."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Company:
    """Represents a company found via lookalike search."""
    domain: str
    name: str = ""
    industry: str = ""
    employee_count: int = 0
    country: str = ""

    def __hash__(self):
        return hash(self.domain.lower())

    def __eq__(self, other):
        if not isinstance(other, Company):
            return False
        return self.domain.lower() == other.domain.lower()


@dataclass
class Contact:
    """A decision-maker found via Prospeo."""
    first_name: str
    last_name: str
    title: str
    company_domain: str
    company_name: str = ""
    linkedin_url: str = ""
    person_id: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __hash__(self):
        return hash(self.linkedin_url.lower() if self.linkedin_url else f"{self.first_name}{self.last_name}{self.company_domain}")

    def __eq__(self, other):
        if not isinstance(other, Contact):
            return False
        if self.linkedin_url and other.linkedin_url:
            return self.linkedin_url.lower() == other.linkedin_url.lower()
        return (self.first_name == other.first_name
                and self.last_name == other.last_name
                and self.company_domain == other.company_domain)


@dataclass
class EnrichedContact:
    """A contact with a resolved, verified email address."""
    contact: Contact
    email: str
    email_verified: bool = False

    @property
    def full_name(self) -> str:
        return self.contact.full_name

    @property
    def title(self) -> str:
        return self.contact.title

    @property
    def company_name(self) -> str:
        return self.contact.company_name

    @property
    def company_domain(self) -> str:
        return self.contact.company_domain

    def __hash__(self):
        return hash(self.email.lower())

    def __eq__(self, other):
        if not isinstance(other, EnrichedContact):
            return False
        return self.email.lower() == other.email.lower()


@dataclass
class OutreachResult:
    """Result of sending an outreach email."""
    enriched_contact: EnrichedContact
    email_sent: bool = False
    message_id: str = ""
    error: str = ""
