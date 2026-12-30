"""Run as python -m app.manage after applying migrations."""

import argparse
from datetime import UTC, datetime, timedelta
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Case, Job, User, engine, passwords
from .providers import remove
from .settings import cfg

parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="command", required=True)
u = sub.add_parser("user")
u.add_argument("id")
u.add_argument("role", choices=("worker", "reviewer"))
u.add_argument("name")
j = sub.add_parser("order")
for field in ["id", "worker", "reviewer", "location", "meter_id", "previous_reading"]:
    j.add_argument(field)
sub.add_parser("purge").add_argument("--apply", action="store_true")
args = parser.parse_args()
with Session(engine) as s:
    if args.command == "user":
        password = getpass()
        if len(password) < 12:
            raise ValueError("Use 12 or more characters")
        s.add(
            User(
                id=args.id,
                name=args.name,
                role=args.role,
                password=passwords.hash(password),
            )
        )
    elif args.command == "order":
        if (
            s.get(User, args.worker).role != "worker"
            or s.get(User, args.reviewer).role != "reviewer"
        ):
            raise ValueError("Invalid assignment")
        s.add(
            Job(
                id=args.id,
                worker=args.worker,
                reviewer=args.reviewer,
                details=dict(
                    work_order_id=args.id,
                    meter_id=args.meter_id,
                    location=args.location,
                    previous_reading=int(args.previous_reading),
                    fictional=False,
                ),
            )
        )
    else:
        before = datetime.now(UTC) - timedelta(days=cfg.retention_days)
        for c in s.scalars(select(Case)):
            if (
                c.data["state"] == "REVIEWED"
                and datetime.fromisoformat(c.data["audit"][-1]["time"]) < before
            ):
                print("Eligible", c.id)
                if args.apply:
                    for e in c.data["evidence"]:
                        for key in ["file", "processed"]:
                            if e.get(key):
                                remove(e[key])
                    s.delete(c)
                    s.flush()
                    s.delete(s.get(Job, c.id))
    s.commit()
