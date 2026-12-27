"""opakovatelna data pro testy a nahled, bez pripojeni k databazi."""

from typing import Any
from uuid import NAMESPACE_URL, uuid5


def scenario() -> dict[str, Any]:
    # shodne mistni identifikatory odhali stav sdileny mezi skolami
    def key(name: str) -> str:
        return str(uuid5(NAMESPACE_URL, f"https://bod.invalid/{name}"))

    instant = "2026-09-01T08:00:00Z"
    schools = []
    for school, title, subject in (
        ("a", "Škola A", "Matematika"),
        ("b", "Škola B", "Fyzika"),
    ):
        users = []
        for role in ("teacher", "student", "parent", "admin"):
            name = f"{role}-{school}"
            users.append(
                {
                    "id": key(role),
                    "person_id": key(f"person/{role}"),
                    "username": name,
                    "display_name": name,
                    "first_name": None,
                    "last_name": None,
                    "active_context": None if role == "admin" else role,
                    "active_role": role,
                    "roles": [role],
                    "permissions": [],
                    "is_active": True,
                    "must_change_password": False,
                    "email": None,
                    "phone": None,
                    "created_at": instant,
                    "updated_at": instant,
                }
            )
        schools.append(
            {
                "id": key(school),
                "title": title,
                "users": users,
                "classes": [
                    {"id": key("class"), "name": "1.A", "students": [key("student")]}
                ],
                "families": [{"parent": key("parent"), "student": key("student")}],
                "lessons": [
                    {
                        "teacher": key("teacher"),
                        "class": key("class"),
                        "subject": subject,
                        "date": "2026-09-01",
                        "period": 1,
                    }
                ],
            }
        )
    return {"format": 1, "schools": schools}
