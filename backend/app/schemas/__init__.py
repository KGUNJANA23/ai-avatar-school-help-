"""Pydantic schemas package."""

from app.schemas.analytics import AnalyticsCreate, AnalyticsResponse, AnalyticsUpdate
from app.schemas.auth import AuthMessageResponse, LoginRequest, LogoutRequest, RefreshTokenRequest, RegisterRequest, TokenResponse
from app.schemas.avatar_log import AvatarLogCreate, AvatarLogResponse, AvatarLogUpdate
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationResponse,
    DeleteHistoryResponse,
)
from app.schemas.memory import (
    DeleteMemoriesResponse,
    MemoryCreate,
    MemoryListResponse,
    MemoryResponse,
    MemoryUpdate,
    UserContextResponse,
)
from app.schemas.chat_message import ChatMessageCreate, ChatMessageResponse, ChatMessageUpdate
from app.schemas.chat_session import (
    ChatSessionCreate,
    ChatSessionResponse,
    ChatSessionUpdate,
    MessageListResponse,
    SessionListResponse,
    SessionUpdateRequest,
)
from app.schemas.feedback import FeedbackCreate, FeedbackResponse, FeedbackUpdate
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseResponse, KnowledgeBaseUpdate
from app.schemas.system_log import SystemLogCreate, SystemLogResponse, SystemLogUpdate
from app.schemas.telephony_log import TelephonyLogCreate, TelephonyLogResponse, TelephonyLogUpdate
from app.schemas.user import (
	PasswordChangeRequest,
	StatisticsResponse,
	UpdateProfileRequest,
	UpdateRoleRequest,
	UpdateStatusRequest,
	UserCreate,
	UserListResponse,
	UserProfileResponse,
	UserResponse,
	UserUpdate,
)

__all__ = [
	"AnalyticsCreate",
	"AnalyticsResponse",
	"AnalyticsUpdate",
	"AuthMessageResponse",
	"AvatarLogCreate",
	"AvatarLogResponse",
	"AvatarLogUpdate",
	"ChatMessageCreate",
	"ChatMessageResponse",
	"ChatMessageUpdate",
	"ChatRequest",
	"ChatResponse",
	"ConversationHistoryResponse",
	"ConversationResponse",
	"DeleteHistoryResponse",
	"DeleteMemoriesResponse",
	"ChatSessionCreate",
	"ChatSessionResponse",
	"ChatSessionUpdate",
	"MessageListResponse",
	"SessionListResponse",
	"SessionUpdateRequest",
	"LoginRequest",
	"LogoutRequest",
	"MemoryCreate",
	"MemoryListResponse",
	"MemoryResponse",
	"MemoryUpdate",
	"PasswordChangeRequest",
	"RefreshTokenRequest",
	"RegisterRequest",
	"FeedbackCreate",
	"FeedbackResponse",
	"FeedbackUpdate",
	"KnowledgeBaseCreate",
	"KnowledgeBaseResponse",
	"KnowledgeBaseUpdate",
	"StatisticsResponse",
	"TokenResponse",
	"UpdateProfileRequest",
	"UpdateRoleRequest",
	"UpdateStatusRequest",
	"UserContextResponse",
	"SystemLogCreate",
	"SystemLogResponse",
	"SystemLogUpdate",
	"TelephonyLogCreate",
	"TelephonyLogResponse",
	"TelephonyLogUpdate",
	"UserListResponse",
	"UserProfileResponse",
	"UserCreate",
	"UserResponse",
	"UserUpdate",
]
