"""Adding documents and checking their progress."""

import asyncio
import uuid
from datetime import datetime
from functools import partial
from pathlib import PurePath

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status
from pydantic import BaseModel, ConfigDict, HttpUrl
from sqlalchemy import select

from backend.api.deps import AdminCaller, ServicesDep
from backend.db.models import Document
from backend.rag.documents import Page
from backend.rag.ingest import ingest_document
from backend.rag.pdf import read_pdf
from backend.rag.web import read_web_page
from backend.services import Services

router = APIRouter(prefix="/v1/documents", tags=["documents"])


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_type: str
    source: str
    status: str
    error: str | None
    chunk_count: int
    created_at: datetime


class UrlIn(BaseModel):
    url: HttpUrl


async def create_document(
    services: Services, tenant_id: uuid.UUID, source_type: str, source: str
) -> Document:
    async with services.sessions() as session:
        document = Document(tenant_id=tenant_id, source_type=source_type, source=source)
        session.add(document)
        await session.commit()
        await session.refresh(document)
    return document


@router.post("/pdf", status_code=status.HTTP_202_ACCEPTED, response_model=DocumentOut)
async def upload_pdf(
    file: UploadFile, tasks: BackgroundTasks, caller: AdminCaller, services: ServicesDep
) -> Document:
    limit = services.settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"The file is larger than {services.settings.max_upload_mb} MB",
        )
    if file.content_type != "application/pdf" or not data.startswith(b"%PDF-"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF files are accepted")
    name = PurePath(file.filename or "document.pdf").name[:200]
    document = await create_document(services, caller.tenant.id, "pdf", name)

    async def load() -> list[Page]:
        return await asyncio.to_thread(read_pdf, data, services.settings.max_pdf_pages)

    tasks.add_task(ingest_document, services, caller.tenant.id, document.id, name, load)
    return document


@router.post("/url", status_code=status.HTTP_202_ACCEPTED, response_model=DocumentOut)
async def import_url(
    body: UrlIn, tasks: BackgroundTasks, caller: AdminCaller, services: ServicesDep
) -> Document:
    address = str(body.url)
    if len(address) > 2000:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The address is too long")
    document = await create_document(services, caller.tenant.id, "url", address)
    load = partial(
        read_web_page,
        address,
        services.settings.max_web_page_kb * 1024,
        services.settings.web_fetch_timeout_seconds,
    )
    tasks.add_task(ingest_document, services, caller.tenant.id, document.id, address, load)
    return document


@router.get("", response_model=list[DocumentOut])
async def list_documents(caller: AdminCaller, services: ServicesDep) -> list[Document]:
    async with services.sessions() as session:
        rows = await session.scalars(
            select(Document)
            .where(Document.tenant_id == caller.tenant.id)
            .order_by(Document.created_at.desc())
            .limit(200)
        )
        return list(rows)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: uuid.UUID, caller: AdminCaller, services: ServicesDep
) -> Document:
    async with services.sessions() as session:
        document = await session.scalar(
            select(Document).where(
                Document.id == document_id, Document.tenant_id == caller.tenant.id
            )
        )
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such document")
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID, caller: AdminCaller, services: ServicesDep
) -> None:
    """Customers stop getting answers from it at once."""
    async with services.sessions() as session:
        document = await session.scalar(
            select(Document).where(
                Document.id == document_id, Document.tenant_id == caller.tenant.id
            )
        )
        if document is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No such document")
        # The import would add its chunks after they had been removed.
        if document.status == "processing":
            raise HTTPException(
                status.HTTP_409_CONFLICT, "It is still being read. Try again in a moment."
            )
        await services.vectors.delete_document(caller.tenant.id, document.id)
        await session.delete(document)
        await session.commit()
