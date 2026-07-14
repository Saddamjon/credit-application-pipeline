from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database import initialize_database, session_scope
from app.logging_config import configure_logging
from app.messaging import PublishError, RabbitPublisher
from app.models import CreditApplicationRecord
from app.schemas import (
    ApplicationAccepted,
    ApplicationEnvelope,
    CreditApplication,
    DecisionType,
    HealthResponse,
    ProcessedApplication,
)

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Credit Application Pipeline",
    version="1.0.0",
    lifespan=lifespan,
)


def get_publisher() -> RabbitPublisher:
    return RabbitPublisher(get_settings())


@app.get("/health", response_model=HealthResponse, tags=["service"])
def health() -> HealthResponse:
    return HealthResponse()


@app.post(
    "/applications",
    response_model=ApplicationAccepted,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["applications"],
)
def submit_application(
    application: CreditApplication,
    publisher: RabbitPublisher = Depends(get_publisher),
) -> ApplicationAccepted:
    envelope = ApplicationEnvelope(
        application_id=uuid4(),
        application=application,
    )
    try:
        publisher.publish(envelope)
    except PublishError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="application could not be queued; retry later",
        ) from exc

    logger.info(
        "application queued application_id=%s client_id=%s",
        envelope.application_id,
        application.client_id,
    )
    return ApplicationAccepted(application_id=envelope.application_id)


@app.get(
    "/applications/{application_id}",
    response_model=ProcessedApplication,
    tags=["applications"],
)
def get_application(application_id: UUID) -> ProcessedApplication:
    try:
        with session_scope() as session:
            record = session.scalar(
                select(CreditApplicationRecord).where(
                    CreditApplicationRecord.application_id == application_id
                )
            )
            if record is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="result not found; it may still be processing",
                )
            return ProcessedApplication(
                application_id=record.application_id,
                client_id=record.client_id,
                decision=DecisionType(record.decision),
                score=record.score,
                estimated_monthly_payment=record.estimated_monthly_payment,
                payment_to_income_ratio=record.payment_to_income_ratio,
                reasons=record.reasons,
                processed_at=record.processed_at,
            )
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        logger.exception("database query failed application_id=%s", application_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database is unavailable",
        ) from exc
