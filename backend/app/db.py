from pwdlib import PasswordHash
from sqlalchemy import JSON, ForeignKey, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .settings import ROOT, cfg, demo
from .workflow import Pack

engine = create_engine(cfg.database_url, pool_pre_ping=True)
passwords = PasswordHash.recommended()


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str]
    role: Mapped[str]
    password: Mapped[str | None]


class Job(Base):
    __tablename__ = "work_orders"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    worker: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    details: Mapped[dict] = mapped_column(JSON)


class Case(Base):
    __tablename__ = "inspections"
    id: Mapped[str] = mapped_column(ForeignKey("work_orders.id"), primary_key=True)
    revision: Mapped[int] = mapped_column()
    data: Mapped[dict] = mapped_column(JSON)
    __mapper_args__ = {"version_id_col": revision}


def db():
    with Session(engine, expire_on_commit=False) as s:
        yield s


def pack():
    return Pack.model_validate_json((ROOT / "task_packs" / cfg.pack_file).read_text())


def init():
    pack()
    if not demo:
        return
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        for role, name in [("worker", "Aarav Singh"), ("reviewer", "Meera Rao")]:
            if not s.get(User, role):
                s.add(User(id=role, role=role, name=name))
        s.commit()
        for num, place in enumerate(
            [
                "Lotus Heights",
                "Neem Park",
                "Marigold Court",
                "Lakeview Gardens",
                "Ashoka Enclave",
                "Riverbank Plaza",
            ],
            1024,
        ):
            code = f"WO-{num}"
            if not s.get(Job, code):
                s.add(
                    Job(
                        id=code,
                        worker="worker",
                        reviewer="reviewer",
                        details=dict(
                            location=f"{place}, Pune",
                            meter_id=f"WM{num}",
                            previous_reading=4450,
                            work_order_id=code,
                            fictional=True,
                        ),
                    )
                )
        s.commit()
