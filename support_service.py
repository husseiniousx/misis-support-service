#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Служба поддержки • Курсовая работа, вариант 2 • НИТУ МИСИС
Алфарран А.А.А. • БИСТ-24-2

В этом файле находятся все исходники проекта, тесты и конфигурация стенда.
Для создания проекта достаточно Python 3.9+. Сеть для этого не нужна.

Создать папку support-service-src в текущем каталоге:
    python3 support_service.py

Создать проект и запустить два API за Nginx (Docker Compose, sh и openssl):
    python3 support_service.py --start

Если папка уже создана, зайдите в неё и выполните:
    sh start.sh C 2 small

После запуска откройте http://localhost:8080/docs
Тестовые учётные записи: user1@example.org и support1@example.org.
Пароль DEMO_PASSWORD генерируется при первом запуске и хранится в локальном
файле .env. Не публикуйте его. Подробное руководство находится в разделе
README.md ниже и в созданном каталоге.

A — исходные запросы и синхронные уведомления.
B — единый SQL-запрос и синхронные уведомления.
C — единый SQL-запрос и доставка через Outbox, RabbitMQ и Worker.

Программа не заменяет существующие каталоги и файлы.
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description="Служба поддержки • Вариант 2")
    parser.add_argument("--out", type=Path, default=Path("support-service-src"),
                        help="Новая папка проекта (по умолчанию support-service-src)")
    parser.add_argument("--start", action="store_true",
                        help="После создания файлов запустить стенд Docker Compose")
    parser.add_argument("--version", choices=("A", "B", "C"), default="C")
    parser.add_argument("--instances", choices=("1", "2"), default="2")
    parser.add_argument("--dataset", choices=("small", "full"), default="small")
    args = parser.parse_args()
    root = args.out.expanduser().absolute()
    try:
        root.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(f"{root} уже существует. Выберите новую папку через --out.")
    for name, data in FILES.items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            parser.error(f"Недопустимый путь: {name}")
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as target:
            target.write(data.encode("utf-8"))
    (root / "start.sh").chmod(0o755)
    cmd = ["sh", "start.sh", args.version, args.instances, args.dataset]
    print(f"Создано файлов: {len(FILES)}. Папка: {root}", flush=True)
    print("Для запуска из этой папки:", " ".join(cmd), flush=True)
    if args.start:
        for tool in ("docker", "sh", "openssl"):
            if not shutil.which(tool):
                sys.exit(f"Для запуска требуется {tool}. Исходники уже сохранены.")
        if subprocess.call(["docker", "info"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL):
            sys.exit("Docker недоступен. Запустите Docker и выполните команду выше.")
        return subprocess.call(cmd, cwd=root)
    return 0


# Файлы записываются без преобразования и без выполнения их содержимого.
FILES = {}


# =====================================================================
# Руководство
# =====================================================================

# --- README.md ---
FILES["README.md"] = r'''
# Служба поддержки • Вариант 2
Алфарран А.А.А., БИСТ-24-2, НИТУ МИСИС. Учебный проект для локальной машины.
Это самостоятельная реализация по пояснительной записке. Версия A моделирует исходный сервис, оригинал ДЗ № 2 не использовался.

## Быстрый старт
Нужны работающий Docker с Compose v2+, sh и openssl. В терминале из распакованной папки:

    sh start.sh C 2 small
    docker compose ps
    curl -i http://localhost:8080/health

Первый запуск собирает образ и заполняет БД. Дождитесь завершения init с кодом 0.
Swagger UI доступен по http://localhost:8080/docs . В .env найдите DEMO_PASSWORD.
В POST /api/auth/login передайте JSON с полями email и password. Для пользователя email user1@example.org, для оператора support1@example.org. Скопируйте access_token в Authorize (без слова Bearer).
Через POST /api/tickets отправьте {"title":"Проблема сети","description":"Не открывается портал","category_id":1}.
Проверьте GET /api/notifications?ticket_id=НОМЕР. Под оператором доступны GET /api/statistics и PATCH /api/tickets/{id}/status с {"status":"in_progress"}, затем resolved и closed.
RabbitMQ http://localhost:15672 — логин support, пароль MQ_PASSWORD из .env. Не публикуйте .env. Все тестовые аккаунты имеют общий пароль. Не выставляйте стенд в интернет.

## Режимы
sh start.sh ВЕРСИЯ ЧИСЛО_ЭКЗЕМПЛЯРОВ НАБОР
- A — N+1, синхронные уведомления. B — агрегатный SQL, синхронные уведомления. C — агрегатный SQL, Outbox, Publisher, RabbitMQ и Worker.
- 1 или 2 API за Nginx. См. заголовок X-Instance-ID. Лимит каждого API 1 CPU и 512 Мбайт.
- small — 130 заявок в 6 категориях, 80 открытых. full — 100000 заявок, 10 категорий, 55000 открытых. История заполняется при фактической смене статусов.
- Скрипт перезапускает только Compose-проект support-course. Данные в томах сохраняются. Набор выбирается при создании пустой БД. Не меняйте набор на заполненной базе.
- Остановить без потери данных: docker compose --profile '*' down
- Только для одноразового стенда: docker compose --profile '*' down -v УДАЛЯЕТ базы и очередь проекта. Используйте исключительно если тестовые данные больше не нужны. Для сравнимых прогонов заново создавайте чистый набор перед каждой ступенью. Не удаляйте .env при сохранённых томах.

## Проверки
    docker compose exec api1 python -m pytest -q
    docker compose exec -T db psql -U support -d support < scripts/plans.sql
    docker compose stop worker
    # Создайте заявку в Swagger, затем:
    docker compose exec rabbitmq rabbitmqctl list_queues name messages_ready consumers
    docker compose start worker
    docker compose exec db psql -U support -d support -c 'SELECT id,ticket_id,event_id FROM notifications ORDER BY id DESC LIMIT 5'

Для повторной доставки последнего события в версии C после первой успешной обработки:

    docker compose exec api1 python -c 'from app.db import engine,events,select; from app.broker import channel,publish; c=channel(); c.confirm_delivery(); db=engine.connect(); publish(c,db.execute(select(events).order_by(events.c.created_at.desc())).first()); db.close(); c.connection.close()'

Снова проверьте notifications. Количество для того же event_id должно остаться равным единице. Проверьте также очередь notifications_failed.
pytest использует временную SQLite, тестирует API и повторную запись, не требует RabbitMQ. Для запуска без Docker установите requirements.txt в venv Python 3.12 и выполните VERSION=C python -m pytest -q.

## k6
На хосте нужны Python 3 и k6. После запуска чистого полного стенда для одной ступени:

    sh start.sh C 2 full
    python3 scripts/load.py mixed 50 C_two
    python3 scripts/load.py heavy 50 C_two

Примеры команд независимы. Восстанавливайте исходное состояние между испытаниями. Скрипт получает токены до замера. Ступени 10, 25, 50, 75, 100, 150, 200 запросов/с, по 60 секунд. Для прогрева можно задать DURATION=30s и отдельную метку результатов. Сводки записываются в results/МЕТКА/. Повтор с той же меткой, частотой и сценарием заменяет файл. Отдельно фиксируйте docker stats и очередь. Ненулевой код k6 может означать нарушение порогов.

## Проверено при сборке
Локальные тесты pytest прошли в A, B и C на SQLite. Короткие проверки k6 выполнены для A на SQLite. Синтаксис шести конфигураций Compose проверен. Полный Docker-стенд, PostgreSQL, брокер и масштабирование требуют проверки. Архив не содержит экспериментальных результатов курсовой.
'''[1:]


# =====================================================================
# FastAPI и PostgreSQL
# =====================================================================

# --- app/__init__.py ---
FILES["app/__init__.py"] = ""

# --- app/main.py ---
FILES["app/main.py"] = r'''
import os
from datetime import timedelta
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select, insert, update
from sqlalchemy.exc import IntegrityError
from app.db import engine, users, cats, tickets, history, notes, now, notify, summary, version

app = FastAPI(title="Служба поддержки")
key = os.environ["SECRET_KEY"]
instance = os.getenv("INSTANCE_NAME", "api1")
ph = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
allowed = {"new": ["in_progress"], "in_progress": ["resolved"],
           "resolved": ["closed", "in_progress"], "closed": []}


class Login(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)
    password: str = Field(min_length=8, max_length=128)


class Register(Login):
    username: str = Field(min_length=2, max_length=100)


class Ticket(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=5000)
    category_id: int = Field(gt=0)


class Change(BaseModel):
    status: str


@app.middleware("http")
async def mark(request, call_next):
    response = await call_next(request)
    response.headers["X-Instance-ID"] = instance
    return response


@app.get("/health")
def health():
    return dict(status="ok", instance=instance, version=version)


@app.post("/api/auth/register", status_code=201)
def register(data: Register):
    try:
        with engine.begin() as db:
            return dict(db.execute(insert(users).values(
                username=data.username, email=data.email.lower(), role="user",
                password_hash=ph.hash(data.password)).returning(
                    users.c.id, users.c.username, users.c.email)).mappings().one())
    except IntegrityError:
        raise HTTPException(409, "Имя или адрес уже используется")


@app.post("/api/auth/login")
def login(data: Login):
    with engine.connect() as db:
        u = db.execute(select(users).where(users.c.email == data.email.lower())).first()
    try:
        if u and ph.verify(u.password_hash, data.password):
            token = jwt.encode(dict(sub=str(u.id), exp=now()+timedelta(hours=1)), key, algorithm="HS256")
            return dict(access_token=token, token_type="bearer")
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Неверные учётные данные")


def current(auth=Depends(bearer)):
    if auth:
        try:
            uid = int(jwt.decode(auth.credentials, key, algorithms=["HS256"])["sub"])
            with engine.connect() as db:
                row = db.execute(select(users.c.id, users.c.role, users.c.username, users.c.email)
                                 .where(users.c.id == uid)).first()
                if row:
                    return row
        except (jwt.InvalidTokenError, ValueError, KeyError):
            pass
    raise HTTPException(401, "Требуется авторизация")


def staff(u=Depends(current)):
    if u.role != "support":
        raise HTTPException(403)
    return u


def check(row, u, personal=False):
    if not row:
        raise HTTPException(404)
    if row.user_id != u.id and (personal or u.role != "support"):
        raise HTTPException(403)


@app.get("/api/users/me")
def me(u=Depends(current)):
    return dict(u._mapping)


@app.get("/api/categories")
def categories(u=Depends(current)):
    with engine.connect() as db:
        return db.execute(select(cats).order_by(cats.c.id)).mappings().all()


@app.post("/api/tickets", status_code=201)
def create(data: Ticket, u=Depends(current)):
    with engine.begin() as db:
        if not db.scalar(select(cats.c.id).where(cats.c.id == data.category_id)):
            raise HTTPException(404)
        t = db.execute(insert(tickets).values(**data.model_dump(), user_id=u.id)
                       .returning(tickets)).one()
        notify(db, t, f"Заявка № {t.id} зарегистрирована", "ticket_created")
        return dict(t._mapping)


@app.get("/api/tickets")
def listing(category_id: int | None = None, status: str | None = None,
            limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), u=Depends(current)):
    q = select(tickets)
    if u.role != "support":
        q = q.where(tickets.c.user_id == u.id)
    if category_id is not None:
        q = q.where(tickets.c.category_id == category_id)
    if status is not None:
        q = q.where(tickets.c.status == status)
    with engine.connect() as db:
        return db.execute(q.order_by(tickets.c.created_at.desc(), tickets.c.id.desc())
                          .offset(offset).limit(limit)).mappings().all()


@app.get("/api/tickets/{id}")
def detail(id: int, u=Depends(current)):
    with engine.connect() as db:
        row = db.execute(select(tickets).where(tickets.c.id == id)).first()
        check(row, u)
        return dict(row._mapping)


@app.get("/api/tickets/{id}/history")
def changes(id: int, u=Depends(current)):
    with engine.connect() as db:
        check(db.execute(select(tickets).where(tickets.c.id == id)).first(), u)
        return db.execute(select(history).where(history.c.ticket_id == id)
                          .order_by(history.c.id)).mappings().all()


@app.patch("/api/tickets/{id}/status")
def change(id: int, data: Change, u=Depends(staff)):
    with engine.begin() as db:
        t = db.execute(select(tickets).where(tickets.c.id == id).with_for_update()).first()
        check(t, u)
        if data.status not in allowed[t.status]:
            raise HTTPException(409, "Недопустимый переход")
        db.execute(insert(history).values(ticket_id=id, user_id=u.id,
                   old_status=t.status, new_status=data.status))
        row = db.execute(update(tickets).where(tickets.c.id == id)
                         .values(status=data.status, updated_at=now()).returning(tickets)).one()
        notify(db, row, f"Заявка № {id}: {data.status}", "ticket_status_changed")
        return dict(row._mapping)


@app.get("/api/statistics")
def statistics(u=Depends(staff)):
    with engine.connect() as db:
        return summary(db, version)


@app.get("/api/notifications")
def notifications(ticket_id: int | None = None, u=Depends(current)):
    q = select(notes).where(notes.c.user_id == u.id)
    if ticket_id is not None:
        q = q.where(notes.c.ticket_id == ticket_id)
    with engine.connect() as db:
        return db.execute(q.order_by(notes.c.id.desc()).limit(100)).mappings().all()


@app.patch("/api/notifications/{id}/read")
def read(id: int, u=Depends(current)):
    with engine.begin() as db:
        check(db.execute(select(notes).where(notes.c.id == id)).first(), u, True)
        db.execute(update(notes).where(notes.c.id == id).values(is_read=True))
        return {"id": id, "is_read": True}
'''[1:]

# --- app/db.py ---
FILES["app/db.py"] = r'''
import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (create_engine, MetaData, Table, Column as C, Integer,
                        String, Text, DateTime, Boolean, ForeignKey, JSON,
                        select, func, and_, insert)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as lite_insert

version = os.getenv("VERSION", "C")
assert version in ("A", "B", "C")
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True,
                       pool_size=10, max_overflow=20)
meta = MetaData()


def now():
    return datetime.now(timezone.utc)


def pk():
    return C("id", Integer, primary_key=True)


def fk(name, table):
    return C(name, ForeignKey(table + ".id"), nullable=False, index=True)


def stamp(name="created_at"):
    return C(name, DateTime(timezone=True), default=now, nullable=False)


users = Table("users", meta, pk(), C("username", String(100), unique=True, nullable=False),
              C("email", String(255), unique=True, nullable=False),
              C("password_hash", Text, nullable=False), C("role", String, default="user"), stamp())
cats = Table("categories", meta, pk(), C("name", String, unique=True), C("description", Text))
tickets = Table("tickets", meta, pk(), fk("user_id", "users"), fk("category_id", "categories"),
                C("title", String(255)), C("description", Text), C("status", String, default="new"),
                stamp(), stamp("updated_at"))
history = Table("ticket_history", meta, pk(), fk("ticket_id", "tickets"), fk("user_id", "users"),
                C("old_status", String), C("new_status", String), stamp("changed_at"))
notes = Table("notifications", meta, pk(), C("event_id", String, unique=True, nullable=False),
              fk("user_id", "users"), fk("ticket_id", "tickets"), C("message", Text),
              C("is_read", Boolean, default=False), stamp())
events = Table("outbox_events", meta, C("id", String, primary_key=True), C("event_type", String),
               C("payload", JSON), stamp(), C("published_at", DateTime(timezone=True), index=True))


def deliver(db, payload):
    stmt = pg_insert if db.dialect.name == "postgresql" else lite_insert
    db.execute(stmt(notes).values(**payload).on_conflict_do_nothing(index_elements=["event_id"]))


def notify(db, ticket, message, kind):
    data = dict(event_id=str(uuid4()), ticket_id=ticket.id,
                user_id=ticket.user_id, message=message)
    if version == "C":
        db.execute(insert(events).values(id=data["event_id"], event_type=kind, payload=data))
    else:
        deliver(db, data)


def summary(db, mode):
    condition = and_(tickets.c.category_id == cats.c.id,
                     tickets.c.status.in_(["new", "in_progress"]))
    if mode == "A":
        rows = db.execute(select(cats).order_by(cats.c.id)).all()
        return [dict(category_id=r.id, category=r.name, open_tickets=db.scalar(
            select(func.count()).select_from(tickets).where(
                tickets.c.category_id == r.id, tickets.c.status.in_(["new", "in_progress"]))))
                for r in rows]
    stmt = select(cats.c.id.label("category_id"), cats.c.name.label("category"),
                  func.count(tickets.c.id).label("open_tickets")).select_from(
        cats.outerjoin(tickets, condition)).group_by(cats.c.id, cats.c.name).order_by(cats.c.id)
    return [dict(r) for r in db.execute(stmt).mappings()]
'''[1:]

# --- app/seed.py ---
FILES["app/seed.py"] = r'''
import os
from random import Random
from argon2 import PasswordHasher
from sqlalchemy import select, insert
from app.db import engine, meta, users, cats, tickets, notes

names = ["Техника","Авторизация","Программы","Сеть","Консультации","Прочие",
         "Почта","Телефония","Печать","Учётные записи"]


def seed(full=False):
    meta.create_all(engine)
    with engine.begin() as db:
        if db.scalar(select(users.c.id).limit(1)):
            return
        pwd = PasswordHasher().hash(os.environ["DEMO_PASSWORD"])
        for role, count in (("user",1000 if full else 2),("support",20 if full else 1)):
            db.execute(insert(users), [dict(username=f"{role}{i}", email=f"{role}{i}@example.org",
                     role=role, password_hash=pwd) for i in range(1,count+1)])
        db.execute(insert(cats), [dict(name=n) for n in names[:10 if full else 6]])
        if full:
            statuses = ["new"]*30000 + ["in_progress"]*25000 + ["resolved"]*15000 + ["closed"]*30000
            rng = Random(42)
            rng.shuffle(statuses)
            rows = [(rng.randint(1,10), s, rng.randint(1,1000)) for s in statuses]
        else:
            rows = [(i,s,1) for i,counts in enumerate([(15,10,5,10),(12,8,4,6),(10,5,5,5),
                    (8,4,3,5),(5,3,2,5)],1) for s,n in zip(
                    ["new","in_progress","resolved","closed"],counts) for _ in range(n)]
        for start in range(0,len(rows),1000):
            batch = [dict(title=f"Заявка {j}", description="Тестовое обращение", user_id=u,
                     category_id=c,status=s) for j,(c,s,u) in enumerate(rows[start:start+1000],start+1)]
            db.execute(insert(tickets), batch)
            if full:
                db.execute(insert(notes), [dict(event_id=f"seed-{j}",ticket_id=j,user_id=t["user_id"],
                         message=t["title"]) for j,t in enumerate(batch,start+1)])


if __name__ == "__main__":
    seed(os.getenv("DATASET") == "full")
'''[1:]


# =====================================================================
# Очередь сообщений
# =====================================================================

# --- app/broker.py ---
FILES["app/broker.py"] = r'''
import os
import json
import time
import pika
from sqlalchemy import select, update
from app.db import engine, events, now, deliver


def channel():
    ch = pika.BlockingConnection(pika.URLParameters(os.environ["RABBITMQ_URL"])).channel()
    ch.queue_declare(queue="notifications_failed", durable=True)
    ch.queue_declare(queue="notifications", durable=True, arguments={
        "x-dead-letter-exchange": "", "x-dead-letter-routing-key": "notifications_failed"})
    return ch


def publish(ch, row):
    ch.basic_publish("", "notifications", json.dumps(row.payload).encode(),
                     pika.BasicProperties(content_type="application/json", delivery_mode=2,
                                          message_id=row.id, type=row.event_type), mandatory=True)


def publisher():
    ch = channel()
    ch.confirm_delivery()
    while True:
        with engine.begin() as db:
            rows = db.execute(select(events).where(events.c.published_at.is_(None))
                              .order_by(events.c.created_at).limit(50)
                              .with_for_update(skip_locked=True)).all()
            for row in rows:
                publish(ch, row)
                db.execute(update(events).where(events.c.id == row.id).values(published_at=now()))
        if not rows:
            ch.connection.sleep(.1)


def consume(ch, method, props, body):
    try:
        data = json.loads(body)
        if not isinstance(data, dict) or set(data) != {"event_id","user_id","ticket_id","message"}:
            raise ValueError()
        if data["event_id"] != props.message_id:
            raise ValueError()
    except (ValueError, TypeError):
        ch.basic_nack(method.delivery_tag, requeue=False)
        return
    from sqlalchemy.exc import OperationalError, IntegrityError, DataError
    for attempt in range(3):
        try:
            with engine.begin() as db:
                deliver(db, data)
            ch.basic_ack(method.delivery_tag)
            return
        except OperationalError:
            time.sleep(2**attempt)
        except (IntegrityError, DataError):
            break
    ch.basic_nack(method.delivery_tag, requeue=False)


def worker():
    ch = channel()
    ch.basic_qos(prefetch_count=10)
    ch.basic_consume("notifications", consume, auto_ack=False)
    ch.start_consuming()
'''[1:]

# --- app/publisher.py ---
FILES["app/publisher.py"] = r'''
from app.broker import publisher

if __name__ == "__main__":
    publisher()
'''[1:]

# --- app/worker.py ---
FILES["app/worker.py"] = r'''
from app.broker import worker

if __name__ == "__main__":
    worker()
'''[1:]


# =====================================================================
# Функциональные тесты и нагрузочные испытания
# =====================================================================

# --- tests/test_api.py ---
FILES["tests/test_api.py"] = r'''
import os
import tempfile
from pathlib import Path
temp = tempfile.TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///"+str(Path(temp.name)/"test.db"),
                  SECRET_KEY="t"*40, DEMO_PASSWORD="test-only-123")
from app.seed import seed
from app.db import engine, events, notes, select, deliver, version, summary
from app.main import app
from fastapi.testclient import TestClient

seed()
c = TestClient(app)


def login(name):
    data = {"email":name+"@example.org","password":os.environ["DEMO_PASSWORD"]}
    r = c.post("/api/auth/login",json=data)
    return {"Authorization":"Bearer "+r.json()["access_token"]}


def test_auth():
    assert c.get("/health").status_code == 200
    assert c.get("/api/tickets").status_code == 401
    data = dict(username="abc", email="abc@example.org", password="goodpassword",role="support")
    assert c.post("/api/auth/register",json=data).status_code == 201
    assert c.post("/api/auth/register",json=data).status_code == 409
    assert c.post("/api/auth/login",json=dict(data,password="badpassword")).status_code == 401


def test_contract():
    u, other, staff = map(login, ["user1","user2","support1"])
    assert c.get("/api/users/me",headers=u).json()["role"] == "user"
    assert len(c.get("/api/categories",headers=u).json()) == 6
    with engine.connect() as db:
        assert summary(db,"A") == summary(db,"B")
    r = c.get("/api/statistics",headers=staff)
    assert [x["open_tickets"] for x in r.json()] == [25,20,15,12,8,0]
    assert c.get("/api/statistics",headers=u).status_code == 403
    url = "/api/tickets"
    data = dict(title="Test",description="Testing the service",category_id=1)
    for patch,code in [({"title":""},422),({"category_id":99},404)]:
        assert c.post(url,json=data|patch,headers=u).status_code == code
    r = c.post(url,json=data,headers=u)
    assert r.status_code == 201
    tid = r.json()["id"]
    path = f"{url}/{tid}"
    assert c.get(path,headers=other).status_code == 403
    assert c.get(url+"/9999",headers=u).status_code == 404
    assert c.get(url+"?limit=101",headers=u).status_code == 422
    assert c.get(url+"?status=new&category_id=1",headers=u).json()[0]["id"] == tid
    for role,status,code in [(u,"in_progress",403),(staff,"closed",409),
                            (staff,"in_progress",200),(staff,"resolved",200),(staff,"closed",200)]:
        assert c.patch(path+"/status",headers=role,json={"status":status}).status_code == code
    assert len(c.get(path+"/history",headers=u).json()) == 3
    if version == "C":
        with engine.begin() as db:
            assert not db.scalar(select(notes.c.id))
            for event in db.execute(select(events)).all():
                deliver(db,event.payload)
                deliver(db,event.payload)
    ns = c.get("/api/notifications",headers=u).json()
    assert len(ns) == 4
    path = "/api/notifications/%s/read" % ns[0]["id"]
    assert c.patch(path,headers=other).status_code == 403
    assert c.patch(path,headers=u).json()["is_read"]
'''[1:]

# --- k6/load.js ---
FILES["k6/load.js"] = r'''
import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';
const url = __ENV.BASE_URL || 'http://localhost:8080/api';
const heavy = __ENV.MODE === 'heavy';
function auth(token) {
  return {headers: {Authorization: 'Bearer ' + token,
                    'Content-Type': 'application/json'}};
}
export const options = {
  scenarios: {load: {
    executor: 'constant-arrival-rate', rate: Number(__ENV.RATE || 10),
    timeUnit: '1s', duration: __ENV.DURATION || "60s",
    preAllocatedVUs: 100, maxVUs: 400
  }},
  thresholds: {http_req_duration: ['p(95)<500'],
    http_req_failed: ['rate<0.01'], dropped_iterations: ['count==0']}
};
export default function () {
  const i = exec.scenario.iterationInTest;
  const k = (i * 7) % 20;
  let r, status = 200;
  if (heavy || k >= 18) {
    r = http.get(url + '/statistics', staff);
  } else if (k < 7) {
    r = http.get(url + '/tickets', user);
  } else if (k < 11) {
    r = http.get(url + '/tickets/' + (1 + i % (Number(__ENV.SIZE || 130))), staff);
  } else if (k < 15) {
    const data = {title:'Ошибка сети', category_id:1,
                  description:'Нет доступа к локальной сети'};
    r = http.post(url + '/tickets', JSON.stringify(data), user);
    status = 201;
  } else {
    r = http.get(url + '/notifications', user);
  }
  check(r, {'Код ответа': x => x.status === status});
}

const user = auth(__ENV.USER_TOKEN);
const staff = auth(__ENV.SUPPORT_TOKEN);
'''[1:]

# --- scripts/load.py ---
FILES["scripts/load.py"] = r'''
"""Run from repository root with Python 3 and k6."""
import json, os, sys, subprocess
from pathlib import Path
from urllib.request import Request, urlopen

mode, rate, label = sys.argv[1:4]
assert mode in ("mixed", "heavy") and int(rate)>0
root = "http://127.0.0.1:8080/api"
cfg = dict(line.split("=",1) for line in Path(".env").read_text().splitlines() if "=" in line)
env = dict(os.environ, BASE_URL=root, MODE=mode, RATE=rate,
           SIZE="100000" if cfg["DATASET"]=="full" else "130")
for role, name in [("USER_TOKEN","user1"),("SUPPORT_TOKEN","support1")]:
    body = dict(email=name+"@example.org",password=cfg["DEMO_PASSWORD"])
    req = Request(root+"/auth/login",json.dumps(body).encode(),{"Content-Type":"application/json"})
    with urlopen(req, timeout=15) as result:
        env[role] = json.load(result)["access_token"]
path = Path("results") / label
path.mkdir(parents=True,exist_ok=True)
sys.exit(subprocess.call(["k6","run","--summary-trend-stats=avg,med,p(95),max",
         "--summary-export",str(path/f"{mode}_{rate}.json"),"k6/load.js"],env=env))
'''[1:]

# --- scripts/plans.sql ---
FILES["scripts/plans.sql"] = r'''
ANALYZE tickets;
ANALYZE categories;
EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM tickets WHERE category_id=1 AND status IN ('new','in_progress');
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.id,c.name,count(t.id) FROM categories c
LEFT JOIN tickets t ON t.category_id=c.id AND t.status IN ('new','in_progress')
GROUP BY c.id,c.name ORDER BY c.id;
'''[1:]


# =====================================================================
# Развёртывание
# =====================================================================

# --- requirements.txt ---
FILES["requirements.txt"] = r'''
fastapi==0.115.12
uvicorn==0.34.2
SQLAlchemy==2.0.41
psycopg[binary]==3.2.9
pika==1.3.2
PyJWT==2.10.1
argon2-cffi==23.1.0
pytest==8.3.5
httpx==0.28.1
'''[1:]

# --- Dockerfile ---
FILES["Dockerfile"] = r'''
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY tests tests
COPY scripts scripts
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
'''[1:]

# --- compose.yaml ---
FILES["compose.yaml"] = r'''
name: support-course
x-env: &env
  DATABASE_URL: postgresql+psycopg://support:${DB_PASSWORD:?}@db/support
  SECRET_KEY: ${SECRET_KEY:?}
  VERSION: ${VERSION:-C}
  DEMO_PASSWORD: ${DEMO_PASSWORD:?}
  DATASET: ${DATASET:-small}
  RABBITMQ_URL: amqp://support:${MQ_PASSWORD:?}@rabbitmq:5672/%2F
x-base: &base
  build: .
  environment: *env
  restart: on-failure
  depends_on:
    init: {condition: service_completed_successfully}
x-job: &job
  <<: *base
  profiles: [queue]
  depends_on:
    init: {condition: service_completed_successfully}
    rabbitmq: {condition: service_healthy}
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: support
      POSTGRES_PASSWORD: ${DB_PASSWORD:?}
      POSTGRES_DB: support
    volumes: [pg:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL","pg_isready -U support -d support"]
      interval: 3s
      timeout: 3s
      retries: 30
  init:
    build: .
    environment: *env
    command: python -m app.seed
    depends_on:
      db: {condition: service_healthy}
  api1:
    <<: *base
    cpus: 1.0
    mem_limit: 512m
    environment:
      <<: *env
      INSTANCE_NAME: api1
  api2:
    <<: *base
    profiles: [double]
    cpus: 1.0
    mem_limit: 512m
    environment:
      <<: *env
      INSTANCE_NAME: api2
  rabbitmq:
    image: rabbitmq:4-management
    hostname: rabbitmq
    profiles: [queue]
    environment:
      RABBITMQ_DEFAULT_USER: support
      RABBITMQ_DEFAULT_PASS: ${MQ_PASSWORD:?}
    volumes: [mq:/var/lib/rabbitmq]
    ports: ["127.0.0.1:15672:15672"]
    healthcheck:
      test: ["CMD","rabbitmq-diagnostics","-q","ping"]
      interval: 5s
      timeout: 5s
      retries: 30
  publisher:
    <<: *job
    command: python -m app.publisher
  worker:
    <<: *job
    command: python -m app.worker
  nginx:
    image: nginx:alpine
    restart: on-failure
    ports: ["127.0.0.1:8080:80"]
    depends_on: [api1]
    volumes:
      - ./nginx/${INSTANCES:-1}.conf:/etc/nginx/nginx.conf:ro
volumes:
  pg: {}
  mq: {}
'''[1:]

# --- nginx/1.conf ---
FILES["nginx/1.conf"] = r'''
events { worker_connections 2048; }
http {
  upstream support_backend {
    server api1:8000;
    keepalive 32;
  }
  server {
    listen 80;
    location / {
      proxy_pass http://support_backend;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
    }
  }
}
'''[1:]

# --- nginx/2.conf ---
FILES["nginx/2.conf"] = r'''
events { worker_connections 2048; }
http {
  upstream support_backend {
    server api1:8000;
    server api2:8000;
    keepalive 32;
  }
  server {
    listen 80;
    location / {
      proxy_pass http://support_backend;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
    }
  }
}
'''[1:]

# --- start.sh ---
FILES["start.sh"] = r'''
#!/bin/sh
set -eu
cd "$(dirname "$0")"
version=${1:-C}
count=${2:-1}
dataset=${3:-small}
case "$version:$count:$dataset" in [ABC]:[12]:small|[ABC]:[12]:full) ;; *) echo 'Usage: sh start.sh [A|B|C] [1|2] [small|full]'; exit 2;; esac
umask 077
if [ ! -f .env ]; then
  for name in DB_PASSWORD MQ_PASSWORD SECRET_KEY DEMO_PASSWORD; do
    echo "$name=$(openssl rand -hex 24)"
  done > .env
fi
profiles=""
if [ "$version" = C ]; then profiles=queue; fi
if [ "$count" = 2 ]; then profiles="${profiles:+$profiles,}double"; fi
grep -Ev '^(COMPOSE_PROFILES|VERSION|INSTANCES|DATASET)=' .env > .env.tmp
printf 'VERSION=%s\nINSTANCES=%s\nDATASET=%s\nCOMPOSE_PROFILES=%s\n' "$version" "$count" "$dataset" "$profiles" >> .env.tmp
mv .env.tmp .env
docker compose config -q
if [ "${CHECK_ONLY:-0}" = 1 ]; then exit 0; fi
docker compose --profile '*' down
docker compose up -d --build
echo "http://localhost:8080/docs  user1@example.org / support1@example.org"
echo "Пароль DEMO_PASSWORD указан в .env"
'''[1:]

# --- .gitignore ---
FILES[".gitignore"] = r'''
.env
__pycache__/
.pytest_cache/
*.db
.venv/
results/
'''[1:]

# --- .dockerignore ---
FILES[".dockerignore"] = r'''
.env
__pycache__/
.pytest_cache/
*.db
.venv/
results/
'''[1:]


if __name__ == "__main__":
    sys.exit(main())
