"""
routes/sentiment.py – Sentiment and deep emotion analysis endpoints.

POST /sentiment/analyze        – analyse one text string and save to user history
POST /sentiment/analyze-file   – analyse text uploaded as .txt or .csv and persist
"""

import io
import csv
import json
import re
import chardet

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import User, AnalysisHistory
from backend.models.schemas import (
    SentimentRequest,
    SentimentResponse,
    SingleSentimentResult,
)
from backend.routes.auth import get_current_user
from backend.services import nlp
from backend.services.emotion import get_emotion_classifier

router = APIRouter(prefix="/sentiment", tags=["sentiment"])

_MAX_FILE_BYTES = 2 * 1024 * 1024   # 2 MB
_MAX_CSV_ROWS   = 500


def _analyze_single(text: str) -> dict:
    """Run both VADER baseline and deep emotion classification on text."""
    vader_res = nlp.analyse(text)
    clf = get_emotion_classifier()
    emotion_res = clf.classify(text)
    vader_res.update(emotion_res)
    return vader_res


def _build_response(results: list[dict]) -> SentimentResponse:
    """Convert raw analysis dicts to SentimentResponse."""
    items = [SingleSentimentResult(**r) for r in results]
    summary: dict[str, int] = {"Positive": 0, "Negative": 0, "Neutral": 0}
    for item in items:
        summary[item.sentiment_label] += 1
    return SentimentResponse(results=items, summary=summary)


def _persist_history_record(
    db: Session,
    user_id: int,
    text: str,
    analysis_dict: dict,
    source_type: str = "text",
) -> int:
    """Persist a single analysis result into the analysis_history table."""
    record = AnalysisHistory(
        user_id=user_id,
        original_text=text[:2000],
        dominant_emotion=analysis_dict.get("dominant_emotion", "neutral"),
        emotion_scores_json=json.dumps(analysis_dict.get("emotions", {})),
        sentiment_label=analysis_dict.get("sentiment_label", "Neutral"),
        compound_score=analysis_dict.get("compound_score", 0.0),
        source_type=source_type,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record.id


def _analyze_batch(texts: list[str]) -> list[dict]:
    """Run batched VADER baseline and deep emotion classification on multiple texts."""
    vader_results = nlp.analyse_many(texts)
    clf = get_emotion_classifier()
    emo_results = clf.classify_many([v["original_text"] for v in vader_results])
    combined: list[dict] = []
    for v_res, e_res in zip(vader_results, emo_results):
        v_res.update(e_res)
        combined.append(v_res)
    return combined


def _persist_history_batch(
    db: Session,
    user_id: int,
    texts: list[str],
    analysis_dicts: list[dict],
    source_type: str = "file",
) -> list[int]:
    """Persist multiple analysis records in a single transaction."""
    records = [
        AnalysisHistory(
            user_id=user_id,
            original_text=t[:2000],
            dominant_emotion=ad.get("dominant_emotion", "neutral"),
            emotion_scores_json=json.dumps(ad.get("emotions", {})),
            sentiment_label=ad.get("sentiment_label", "Neutral"),
            compound_score=ad.get("compound_score", 0.0),
            source_type=source_type,
        )
        for t, ad in zip(texts, analysis_dicts)
    ]
    db.add_all(records)
    db.commit()
    for r in records:
        db.refresh(r)
    return [r.id for r in records]


# ── Text string analysis ──────────────────────────────────────────────────────

def _has_linguistic_text(text: str) -> bool:
    """Return True when text contains at least one alphabetic word character."""
    return bool(re.search(r"[A-Za-z]", text or ""))


@router.post(
    "/analyze",
    response_model=SentimentResponse,
    summary="Analyse a single text string and save to user history",
)
def analyze_text(
    body: SentimentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SentimentResponse:
    """
    Validate, analyse, and persist one piece of text for the authenticated user.
    Returns 422 if the text is empty, whitespace-only, or contains no readable words (e.g. digits/symbols only).
    """
    if not body.text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Text must not be empty or whitespace only.",
        )
    if not _has_linguistic_text(body.text):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter meaningful written text with words (numbers or symbols alone cannot be analyzed).",
        )
    result = _analyze_single(body.text)
    record_id = _persist_history_record(
        db=db,
        user_id=current_user.id,
        text=body.text,
        analysis_dict=result,
        source_type="text",
    )
    result["saved_history_id"] = record_id
    return _build_response([result])


# ── File upload analysis ──────────────────────────────────────────────────────

@router.post(
    "/analyze-file",
    response_model=SentimentResponse,
    summary="Analyse text from an uploaded .txt or .csv file and persist",
)
async def analyze_file(
    file: UploadFile = File(...),
    csv_column: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SentimentResponse:
    """
    Accept a .txt or .csv file and return sentiment for each valid text row.

    For .txt  – the entire file content is treated as one text block.
    For .csv  – each non-empty row in the selected column is analysed.
    All analyzed samples are persisted to the authenticated user's history.
    """
    filename = (file.filename or "").lower()
    if not filename.endswith((".txt", ".csv")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .txt and .csv files are supported.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(raw) > _MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds the 2 MB limit.",
        )

    # Detect encoding
    detected = chardet.detect(raw)
    encoding = detected.get("encoding") or "utf-8"

    try:
        text_content = raw.decode(encoding, errors="replace")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode the file. Ensure it is a valid text file.",
        )

    # ── .txt ──────────────────────────────────────────────────────────────────
    if filename.endswith(".txt"):
        stripped = text_content.strip()
        if not stripped or not _has_linguistic_text(stripped):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The uploaded .txt file contains no readable words.",
            )
        result = _analyze_single(stripped)
        record_id = _persist_history_record(
            db=db,
            user_id=current_user.id,
            text=stripped,
            analysis_dict=result,
            source_type="file",
        )
        result["saved_history_id"] = record_id
        return _build_response([result])

    # ── .csv ──────────────────────────────────────────────────────────────────
    reader = csv.DictReader(io.StringIO(text_content))
    headers = reader.fieldnames

    if not headers:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The CSV file has no headers or is empty.",
        )

    # Resolve target column
    if csv_column and csv_column in headers:
        target_col = csv_column
    elif csv_column and csv_column not in headers:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Column '{csv_column}' not found. Available columns: {list(headers)}",
        )
    else:
        target_col = headers[0]

    texts: list[str] = []
    for i, row in enumerate(reader):
        if i >= _MAX_CSV_ROWS:
            break
        cell = row.get(target_col, "")
        if cell and cell.strip() and _has_linguistic_text(cell):
            texts.append(cell.strip())

    if not texts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"No valid text found in column '{target_col}'.",
        )

    results = _analyze_batch(texts)
    record_ids = _persist_history_batch(
        db=db,
        user_id=current_user.id,
        texts=texts,
        analysis_dicts=results,
        source_type="file",
    )
    for res, rid in zip(results, record_ids):
        res["saved_history_id"] = rid

    return _build_response(results)
