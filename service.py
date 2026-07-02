from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_debug_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.DebugSessions)

    debug_sessions_all = query.all()
    debug_sessions_all = (
        [new_data.to_dict() for new_data in debug_sessions_all]
        if debug_sessions_all
        else debug_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"debug_sessions_all": debug_sessions_all},
    }
    return res


async def get_analysis_results(
    request: Request,
    db: Session,
):

    query = db.query(models.AnalysisResults)

    analysis_results_all = query.all()
    analysis_results_all = (
        [new_data.to_dict() for new_data in analysis_results_all]
        if analysis_results_all
        else analysis_results_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"analysis_results_all": analysis_results_all},
    }
    return res


async def get_user_settings(
    request: Request,
    db: Session,
):

    query = db.query(models.UserSettings)

    user_settings_all = query.all()
    user_settings_all = (
        [new_data.to_dict() for new_data in user_settings_all]
        if user_settings_all
        else user_settings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_all": user_settings_all},
    }
    return res


async def get_knowledge_base(
    request: Request,
    db: Session,
):

    query = db.query(models.KnowledgeBase)

    knowledge_base_all = query.all()
    knowledge_base_all = (
        [new_data.to_dict() for new_data in knowledge_base_all]
        if knowledge_base_all
        else knowledge_base_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"knowledge_base_all": knowledge_base_all},
    }
    return res


async def get_knowledge_base_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.KnowledgeBase)
    query = query.filter(and_(models.KnowledgeBase.id == id))

    knowledge_base_one = query.first()

    knowledge_base_one = (
        (
            knowledge_base_one.to_dict()
            if hasattr(knowledge_base_one, "to_dict")
            else vars(knowledge_base_one)
        )
        if knowledge_base_one
        else knowledge_base_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"knowledge_base_one": knowledge_base_one},
    }
    return res


async def post_knowledge_base(
    request: Request,
    db: Session,
    raw_data: schemas.PostKnowledgeBase,
):
    title: str = raw_data.title
    category: str = raw_data.category
    symptoms: str = raw_data.symptoms
    root_cause_description: str = raw_data.root_cause_description
    fix_commands: str = raw_data.fix_commands
    prevention_tips: str = raw_data.prevention_tips
    related_categories: str = raw_data.related_categories
    slug: str = raw_data.slug
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "slug": slug,
        "title": title,
        "category": category,
        "symptoms": symptoms,
        "fix_commands": fix_commands,
        "created_at_dt": created_at_dt,
        "prevention_tips": prevention_tips,
        "related_categories": related_categories,
        "root_cause_description": root_cause_description,
    }
    new_knowledge_base = models.KnowledgeBase(**record_to_be_added)
    db.add(new_knowledge_base)
    db.commit()
    db.refresh(new_knowledge_base)
    knowledge_base_inserted_record = new_knowledge_base.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"knowledge_base_inserted_record": knowledge_base_inserted_record},
    }
    return res


async def put_knowledge_base_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutKnowledgeBaseId,
):
    id: str = raw_data.id
    title: str = raw_data.title
    category: str = raw_data.category
    symptoms: str = raw_data.symptoms
    root_cause_description: str = raw_data.root_cause_description
    fix_commands: str = raw_data.fix_commands
    prevention_tips: str = raw_data.prevention_tips
    related_categories: str = raw_data.related_categories
    slug: str = raw_data.slug
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.KnowledgeBase)
    query = query.filter(and_(models.KnowledgeBase.id == id))
    knowledge_base_edited_record = query.first()

    if knowledge_base_edited_record:
        for key, value in {
            "id": id,
            "slug": slug,
            "title": title,
            "category": category,
            "symptoms": symptoms,
            "fix_commands": fix_commands,
            "created_at_dt": created_at_dt,
            "prevention_tips": prevention_tips,
            "related_categories": related_categories,
            "root_cause_description": root_cause_description,
        }.items():
            setattr(knowledge_base_edited_record, key, value)

        db.commit()

        db.refresh(knowledge_base_edited_record)

        knowledge_base_edited_record = (
            knowledge_base_edited_record.to_dict()
            if hasattr(knowledge_base_edited_record, "to_dict")
            else vars(knowledge_base_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"knowledge_base_edited_record": knowledge_base_edited_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_debug_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DebugSessions)
    query = query.filter(and_(models.DebugSessions.id == id))

    debug_sessions_one = query.first()

    debug_sessions_one = (
        (
            debug_sessions_one.to_dict()
            if hasattr(debug_sessions_one, "to_dict")
            else vars(debug_sessions_one)
        )
        if debug_sessions_one
        else debug_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"debug_sessions_one": debug_sessions_one},
    }
    return res


async def get_analysis_results_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AnalysisResults)
    query = query.filter(and_(models.AnalysisResults.id == id))

    analysis_results_one = query.first()

    analysis_results_one = (
        (
            analysis_results_one.to_dict()
            if hasattr(analysis_results_one, "to_dict")
            else vars(analysis_results_one)
        )
        if analysis_results_one
        else analysis_results_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"analysis_results_one": analysis_results_one},
    }
    return res


async def get_user_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))

    user_settings_one = query.first()

    user_settings_one = (
        (
            user_settings_one.to_dict()
            if hasattr(user_settings_one, "to_dict")
            else vars(user_settings_one)
        )
        if user_settings_one
        else user_settings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_one": user_settings_one},
    }
    return res


async def post_debug_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostDebugSessions,
):
    user_id: Union[int, float] = raw_data.user_id
    label: str = raw_data.label
    raw_log_content: str = raw_data.raw_log_content
    file_url: str = raw_data.file_url
    file_type: str = raw_data.file_type
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "label": label,
        "status": status,
        "user_id": user_id,
        "file_url": file_url,
        "file_type": file_type,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "raw_log_content": raw_log_content,
    }
    new_debug_sessions = models.DebugSessions(**record_to_be_added)
    db.add(new_debug_sessions)
    db.commit()
    db.refresh(new_debug_sessions)
    debug_sessions_inserted_record = new_debug_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"debug_sessions_inserted_record": debug_sessions_inserted_record},
    }
    return res


async def post_analysis_results(
    request: Request,
    db: Session,
    raw_data: schemas.PostAnalysisResults,
):
    session_id: Union[int, float] = raw_data.session_id
    summary: str = raw_data.summary
    root_cause: str = raw_data.root_cause
    evidence_lines: str = raw_data.evidence_lines
    why_it_happened: str = raw_data.why_it_happened
    verification_commands: str = raw_data.verification_commands
    fix_commands: str = raw_data.fix_commands
    rollback_suggestions: str = raw_data.rollback_suggestions
    best_practices: str = raw_data.best_practices
    related_docs: str = raw_data.related_docs
    categories: str = raw_data.categories
    severity: str = raw_data.severity
    confidence_score: Union[int, float] = raw_data.confidence_score
    impact_description: str = raw_data.impact_description
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "summary": summary,
        "severity": severity,
        "categories": categories,
        "root_cause": root_cause,
        "session_id": session_id,
        "fix_commands": fix_commands,
        "related_docs": related_docs,
        "created_at_dt": created_at_dt,
        "best_practices": best_practices,
        "evidence_lines": evidence_lines,
        "why_it_happened": why_it_happened,
        "confidence_score": confidence_score,
        "impact_description": impact_description,
        "rollback_suggestions": rollback_suggestions,
        "verification_commands": verification_commands,
    }
    new_analysis_results = models.AnalysisResults(**record_to_be_added)
    db.add(new_analysis_results)
    db.commit()
    db.refresh(new_analysis_results)
    analysis_results_inserted_record = new_analysis_results.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"analysis_results_inserted_record": analysis_results_inserted_record},
    }
    return res


async def put_analysis_results_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAnalysisResultsId,
):
    id: str = raw_data.id
    session_id: Union[int, float] = raw_data.session_id
    summary: str = raw_data.summary
    root_cause: str = raw_data.root_cause
    evidence_lines: str = raw_data.evidence_lines
    why_it_happened: str = raw_data.why_it_happened
    verification_commands: str = raw_data.verification_commands
    fix_commands: str = raw_data.fix_commands
    rollback_suggestions: str = raw_data.rollback_suggestions
    best_practices: str = raw_data.best_practices
    related_docs: str = raw_data.related_docs
    categories: str = raw_data.categories
    severity: str = raw_data.severity
    confidence_score: Union[int, float] = raw_data.confidence_score
    impact_description: str = raw_data.impact_description
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AnalysisResults)
    query = query.filter(and_(models.AnalysisResults.id == id))
    analysis_results_edited_record = query.first()

    if analysis_results_edited_record:
        for key, value in {
            "id": id,
            "summary": summary,
            "severity": severity,
            "categories": categories,
            "root_cause": root_cause,
            "session_id": session_id,
            "fix_commands": fix_commands,
            "related_docs": related_docs,
            "created_at_dt": created_at_dt,
            "best_practices": best_practices,
            "evidence_lines": evidence_lines,
            "why_it_happened": why_it_happened,
            "confidence_score": confidence_score,
            "impact_description": impact_description,
            "rollback_suggestions": rollback_suggestions,
            "verification_commands": verification_commands,
        }.items():
            setattr(analysis_results_edited_record, key, value)

        db.commit()

        db.refresh(analysis_results_edited_record)

        analysis_results_edited_record = (
            analysis_results_edited_record.to_dict()
            if hasattr(analysis_results_edited_record, "to_dict")
            else vars(analysis_results_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"analysis_results_edited_record": analysis_results_edited_record},
    }
    return res


async def delete_analysis_results_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AnalysisResults)
    query = query.filter(and_(models.AnalysisResults.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        analysis_results_deleted = record_to_delete.to_dict()
    else:
        analysis_results_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"analysis_results_deleted": analysis_results_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJhcnlha2R1YmV5ODlAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiZWQ0M2E5YWRlZDUzNDgxZGFjNTJmNGFiYjA5Y2E3MWMiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiYXJ5YWtkdWJleSIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzYwMzc0MiwgImV4cGlyeV90aW1lIjogMTc4MzYwMzc0Mn0DCgXAu4WCKajtBeoxBGmexG8pQpArzHVzrgEvl5xfpG4WEeWa9_HUPgqEUTsecc868S2JqoLw10g4xEFF33sO",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_4b3ad9ebba274ad7a2fec387ca28ee0b",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_debug_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDebugSessionsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    label: str = raw_data.label
    raw_log_content: str = raw_data.raw_log_content
    file_url: str = raw_data.file_url
    file_type: str = raw_data.file_type
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.DebugSessions)
    query = query.filter(and_(models.DebugSessions.id == id))
    debug_sessions_edited_record = query.first()

    if debug_sessions_edited_record:
        for key, value in {
            "id": id,
            "label": label,
            "status": status,
            "user_id": user_id,
            "file_url": file_url,
            "file_type": file_type,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "raw_log_content": raw_log_content,
        }.items():
            setattr(debug_sessions_edited_record, key, value)

        db.commit()

        db.refresh(debug_sessions_edited_record)

        debug_sessions_edited_record = (
            debug_sessions_edited_record.to_dict()
            if hasattr(debug_sessions_edited_record, "to_dict")
            else vars(debug_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"debug_sessions_edited_record": debug_sessions_edited_record},
    }
    return res


async def delete_debug_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DebugSessions)
    query = query.filter(and_(models.DebugSessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        debug_sessions_deleted = record_to_delete.to_dict()
    else:
        debug_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"debug_sessions_deleted": debug_sessions_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """ygaLDIf1fqfwhBf_BdYBOEuiRUJjaTxOWl6NcVQTUjA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def post_user_settings(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserSettings,
):
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "theme_preference": theme_preference,
    }
    new_user_settings = models.UserSettings(**record_to_be_added)
    db.add(new_user_settings)
    db.commit()
    db.refresh(new_user_settings)
    user_settings_inserted_record = new_user_settings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_inserted_record": user_settings_inserted_record},
    }
    return res


async def put_user_settings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserSettingsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))
    user_settings_edited_record = query.first()

    if user_settings_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "theme_preference": theme_preference,
        }.items():
            setattr(user_settings_edited_record, key, value)

        db.commit()

        db.refresh(user_settings_edited_record)

        user_settings_edited_record = (
            user_settings_edited_record.to_dict()
            if hasattr(user_settings_edited_record, "to_dict")
            else vars(user_settings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_edited_record": user_settings_edited_record},
    }
    return res


async def delete_user_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_settings_deleted = record_to_delete.to_dict()
    else:
        user_settings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_deleted": user_settings_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """ygaLDIf1fqfwhBf_BdYBOEuiRUJjaTxOWl6NcVQTUjA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def delete_knowledge_base_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.KnowledgeBase)
    query = query.filter(and_(models.KnowledgeBase.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        knowledge_base_deleted = record_to_delete.to_dict()
    else:
        knowledge_base_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"knowledge_base_deleted": knowledge_base_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """ygaLDIf1fqfwhBf_BdYBOEuiRUJjaTxOWl6NcVQTUjA=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
