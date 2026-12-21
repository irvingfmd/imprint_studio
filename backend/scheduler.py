"""
Configuración del scheduler de Tonko.

Usa APScheduler con DjangoJobStore para persistir jobs en la base de datos.
Iniciar llamando a start() desde OrdersConfig.ready().
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def start() -> None:
    """Inicia el scheduler y registra todos los jobs. Idempotente."""
    global _scheduler

    if _scheduler is not None and _scheduler.running:
        return

    from apps.orders.jobs import (
        cancel_expired_deposits,
        expire_pending_quotes,
        notify_overdue_balances,
        remind_pending_deposits,
    )

    _scheduler = BackgroundScheduler(timezone="America/Mexico_City")
    _scheduler.add_jobstore(DjangoJobStore(), "default")

    _scheduler.add_job(
        cancel_expired_deposits,
        trigger="interval",
        hours=1,
        id="cancel_expired_deposits",
        name="Cancelar anticipos vencidos",
        replace_existing=True,
        jobstore="default",
        max_instances=1,
        coalesce=True,
    )

    _scheduler.add_job(
        expire_pending_quotes,
        trigger="interval",
        hours=24,
        id="expire_pending_quotes",
        name="Expirar cotizaciones vencidas",
        replace_existing=True,
        jobstore="default",
        max_instances=1,
        coalesce=True,
    )

    _scheduler.add_job(
        remind_pending_deposits,
        trigger="interval",
        hours=6,
        id="remind_pending_deposits",
        name="Recordatorio de anticipos por vencer",
        replace_existing=True,
        jobstore="default",
        max_instances=1,
        coalesce=True,
    )

    _scheduler.add_job(
        notify_overdue_balances,
        trigger="interval",
        hours=24,
        id="notify_overdue_balances",
        name="Avisar a admin de saldos vencidos",
        replace_existing=True,
        jobstore="default",
        max_instances=1,
        coalesce=True,
    )

    _scheduler.start()
    logger.info(
        "Scheduler iniciado — jobs: cancel_expired_deposits (1h), "
        "expire_pending_quotes (24h), remind_pending_deposits (6h), "
        "notify_overdue_balances (24h)."
    )
