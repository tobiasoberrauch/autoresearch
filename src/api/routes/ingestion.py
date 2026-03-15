"""Ingestion API routes.

Provides endpoints for uploading CSV/Excel files or PDF documents,
parsing them into formulation data, normalizing, and persisting to the
database via background tasks.
"""

import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from src.ingestion.normalizer import FormulationNormalizer
from src.ingestion.structured import CSVParser
from src.ingestion.unstructured import PDFExtractor

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory status tracker (swap for Redis/DB in production)
_ingestion_status: dict[str, dict] = {}


@router.post("/formulations/ingest", status_code=202)
async def ingest_formulations(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_type: str = Form(...),
    application_domain: str = Form(None),
):
    """Start an asynchronous formulation ingestion job.

    Accepts a CSV/Excel file (``source_type="csv_import"``) or a PDF document
    (``source_type="pdf_extraction"``), schedules parsing + normalization in
    the background, and returns an ``ingestion_id`` for status polling.
    """
    ingestion_id = str(uuid4())
    content = await file.read()

    _ingestion_status[ingestion_id] = {
        "status": "processing",
        "source_type": source_type,
        "filename": file.filename,
        "records_processed": 0,
        "errors": [],
    }

    if source_type == "csv_import":
        background_tasks.add_task(
            _process_csv, ingestion_id, content, application_domain
        )
    elif source_type == "pdf_extraction":
        background_tasks.add_task(
            _process_pdf, ingestion_id, content, application_domain
        )
    else:
        del _ingestion_status[ingestion_id]
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported source_type: {source_type}",
        )

    return {
        "ingestion_id": ingestion_id,
        "status": "processing",
        "message": f"Ingestion started. Check status at /api/v1/ingestion/{ingestion_id}",
    }


@router.get("/ingestion/{ingestion_id}")
async def get_ingestion_status(ingestion_id: str):
    """Poll the status of an ingestion job."""
    status = _ingestion_status.get(ingestion_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Ingestion job not found")
    return {"ingestion_id": ingestion_id, **status}


# ======================================================================
# Background task implementations
# ======================================================================


async def _process_csv(
    ingestion_id: str,
    content: bytes,
    application_domain: str | None,
):
    """Parse a CSV/Excel file and normalize the formulations."""
    try:
        parser = CSVParser()
        raw = parser.parse_file(content)

        # Inject source metadata
        for record in raw:
            record.setdefault("source_type", "csv_import")
            if application_domain:
                record.setdefault("application_domain", application_domain)

        normalizer = FormulationNormalizer()
        normalized = normalizer.normalize(raw)

        _ingestion_status[ingestion_id].update(
            {
                "status": "completed",
                "records_processed": len(normalized),
            }
        )
        logger.info(
            "CSV ingestion %s completed: %d records", ingestion_id, len(normalized)
        )

        # TODO: insert into DB via async session
        # async with get_db() as session:
        #     for nf in normalized:
        #         models = normalizer.to_db_models(nf)
        #         session.add(models["formulation"])
        #         for ingredient_obj, fi in models["ingredients"]:
        #             session.add(ingredient_obj)
        #             session.add(fi)
        #         for mp in models["properties"]:
        #             session.add(mp)
        #     await session.commit()

    except Exception as exc:
        logger.exception("CSV ingestion %s failed", ingestion_id)
        _ingestion_status[ingestion_id].update(
            {
                "status": "failed",
                "errors": [str(exc)],
            }
        )


async def _process_pdf(
    ingestion_id: str,
    content: bytes,
    application_domain: str | None,
):
    """Extract formulations from a PDF document and normalize them."""
    try:
        extractor = PDFExtractor()

        # Try direct text extraction first; fall back to OCR
        text = extractor.extract_text(content)
        if not text.strip():
            logger.info(
                "No direct text in PDF for ingestion %s; falling back to OCR",
                ingestion_id,
            )
            text = extractor.extract_with_ocr(content)

        raw = extractor.extract_formulations(text)

        # Inject source metadata
        for record in raw:
            record.setdefault("source_type", "pdf_extraction")
            if application_domain:
                record.setdefault("application_domain", application_domain)

        normalizer = FormulationNormalizer()
        normalized = normalizer.normalize(raw)

        _ingestion_status[ingestion_id].update(
            {
                "status": "completed",
                "records_processed": len(normalized),
            }
        )
        logger.info(
            "PDF ingestion %s completed: %d records", ingestion_id, len(normalized)
        )

        # TODO: insert into DB via async session

    except Exception as exc:
        logger.exception("PDF ingestion %s failed", ingestion_id)
        _ingestion_status[ingestion_id].update(
            {
                "status": "failed",
                "errors": [str(exc)],
            }
        )
