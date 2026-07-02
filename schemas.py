from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AnalysisResults(BaseModel):
    session_id: Optional[Union[int, float]]=None
    summary: Optional[str]=None
    root_cause: Optional[str]=None
    evidence_lines: Optional[str]=None
    why_it_happened: Optional[str]=None
    verification_commands: Optional[str]=None
    fix_commands: Optional[str]=None
    rollback_suggestions: Optional[str]=None
    best_practices: Optional[str]=None
    related_docs: Optional[str]=None
    categories: Optional[str]=None
    severity: Optional[str]=None
    confidence_score: Optional[Union[int, float]]=None
    impact_description: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadAnalysisResults(BaseModel):
    session_id: Optional[Union[int, float]]=None
    summary: Optional[str]=None
    root_cause: Optional[str]=None
    evidence_lines: Optional[str]=None
    why_it_happened: Optional[str]=None
    verification_commands: Optional[str]=None
    fix_commands: Optional[str]=None
    rollback_suggestions: Optional[str]=None
    best_practices: Optional[str]=None
    related_docs: Optional[str]=None
    categories: Optional[str]=None
    severity: Optional[str]=None
    confidence_score: Optional[Union[int, float]]=None
    impact_description: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DebugSessions(BaseModel):
    user_id: Optional[Union[int, float]]=None
    label: Optional[str]=None
    raw_log_content: Optional[str]=None
    file_url: Optional[str]=None
    file_type: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadDebugSessions(BaseModel):
    user_id: Optional[Union[int, float]]=None
    label: Optional[str]=None
    raw_log_content: Optional[str]=None
    file_url: Optional[str]=None
    file_type: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class KnowledgeBase(BaseModel):
    title: str
    category: Optional[str]=None
    symptoms: Optional[str]=None
    root_cause_description: Optional[str]=None
    fix_commands: Optional[str]=None
    prevention_tips: Optional[str]=None
    related_categories: Optional[str]=None
    slug: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadKnowledgeBase(BaseModel):
    title: str
    category: Optional[str]=None
    symptoms: Optional[str]=None
    root_cause_description: Optional[str]=None
    fix_commands: Optional[str]=None
    prevention_tips: Optional[str]=None
    related_categories: Optional[str]=None
    slug: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadUserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostKnowledgeBase(BaseModel):
    title: str = Field(..., max_length=255)
    category: Optional[str]=None
    symptoms: Optional[str]=None
    root_cause_description: Optional[str]=None
    fix_commands: Optional[str]=None
    prevention_tips: Optional[str]=None
    related_categories: Optional[str]=None
    slug: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutKnowledgeBaseId(BaseModel):
    id: str = Field(..., max_length=100)
    title: str = Field(..., max_length=255)
    category: Optional[str]=None
    symptoms: Optional[str]=None
    root_cause_description: Optional[str]=None
    fix_commands: Optional[str]=None
    prevention_tips: Optional[str]=None
    related_categories: Optional[str]=None
    slug: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDebugSessions(BaseModel):
    user_id: Optional[Union[int, float]]=None
    label: Optional[str]=None
    raw_log_content: Optional[str]=None
    file_url: Optional[str]=None
    file_type: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAnalysisResults(BaseModel):
    session_id: Optional[Union[int, float]]=None
    summary: Optional[str]=None
    root_cause: Optional[str]=None
    evidence_lines: Optional[str]=None
    why_it_happened: Optional[str]=None
    verification_commands: Optional[str]=None
    fix_commands: Optional[str]=None
    rollback_suggestions: Optional[str]=None
    best_practices: Optional[str]=None
    related_docs: Optional[str]=None
    categories: Optional[str]=None
    severity: Optional[str]=None
    confidence_score: Optional[Union[int, float]]=None
    impact_description: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAnalysisResultsId(BaseModel):
    id: str = Field(..., max_length=100)
    session_id: Optional[Union[int, float]]=None
    summary: Optional[str]=None
    root_cause: Optional[str]=None
    evidence_lines: Optional[str]=None
    why_it_happened: Optional[str]=None
    verification_commands: Optional[str]=None
    fix_commands: Optional[str]=None
    rollback_suggestions: Optional[str]=None
    best_practices: Optional[str]=None
    related_docs: Optional[str]=None
    categories: Optional[str]=None
    severity: Optional[str]=None
    confidence_score: Optional[Union[int, float]]=None
    impact_description: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDebugSessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    label: Optional[str]=None
    raw_log_content: Optional[str]=None
    file_url: Optional[str]=None
    file_type: Optional[str]=None
    status: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserSettingsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetKnowledgeBaseIdQueryParams(BaseModel):
    """Query parameter validation for get_knowledge_base_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDebugSessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_debug_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAnalysisResultsIdQueryParams(BaseModel):
    """Query parameter validation for get_analysis_results_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserSettingsIdQueryParams(BaseModel):
    """Query parameter validation for get_user_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAnalysisResultsIdQueryParams(BaseModel):
    """Query parameter validation for delete_analysis_results_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDebugSessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_debug_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserSettingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteKnowledgeBaseIdQueryParams(BaseModel):
    """Query parameter validation for delete_knowledge_base_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
