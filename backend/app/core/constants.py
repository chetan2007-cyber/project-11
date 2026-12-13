from enum import Enum


class UserRole(str, Enum):
    ADMIN_HR = "ADMIN_HR"
    TEAM_LEAD = "TEAM_LEAD"
    EMPLOYEE = "EMPLOYEE"


class LanguageCode(str, Enum):
    EN = "en"
    KN = "kn"
    KN_EN = "kn-en"


class MeetingType(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"


class MeetingSource(str, Enum):
    TEAMS = "TEAMS"
    GOOGLE_MEET = "GOOGLE_MEET"
    MANUAL_UPLOAD = "MANUAL_UPLOAD"


class ProcessingStatus(str, Enum):
    CREATED = "CREATED"
    RECORDING = "RECORDING"
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AttendanceStatus(str, Enum):
    INVITED = "INVITED"
    JOINED = "JOINED"
    LEFT = "LEFT"
    ABSENT = "ABSENT"


class ConsentStatus(str, Enum):
    PENDING = "PENDING"
    GRANTED = "GRANTED"
    WITHDRAWN = "WITHDRAWN"
    DECLINED = "DECLINED"


class ConsentMethod(str, Enum):
    IN_APP = "IN_APP"
    VERBAL_RECORDED = "VERBAL_RECORDED"
    CALENDAR_INVITE = "CALENDAR_INVITE"
    WRITTEN = "WRITTEN"


class TaskStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ReviewStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TaskType(str, Enum):
    ACTION_ITEM = "ACTION_ITEM"
    FOLLOW_UP = "FOLLOW_UP"
    MILESTONE = "MILESTONE"
    PERSONAL = "PERSONAL"
    COLLABORATIVE = "COLLABORATIVE"


class AssignmentRole(str, Enum):
    PRIMARY = "PRIMARY"
    COLLABORATOR = "COLLABORATOR"
    REVIEWER = "REVIEWER"


class AssignmentStatus(str, Enum):
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class DependencyType(str, Enum):
    FINISH_TO_START = "FINISH_TO_START"
    COLLABORATIVE = "COLLABORATIVE"


class IntegrationProvider(str, Enum):
    GOOGLE = "GOOGLE"
    MICROSOFT = "MICROSOFT"


class ConnectionStatus(str, Enum):
    CONNECTED = "CONNECTED"
    EXPIRED = "EXPIRED"
    DISCONNECTED = "DISCONNECTED"
    ERROR = "ERROR"


class SyncStatus(str, Enum):
    PENDING = "PENDING"
    SYNCED = "SYNCED"
    FAILED = "FAILED"
    DELETED = "DELETED"


class NotificationType(str, Enum):
    TASK_ASSIGNED = "TASK_ASSIGNED"
    TASK_COMPLETED = "TASK_COMPLETED"
    DEPENDENCY_UNLOCKED = "DEPENDENCY_UNLOCKED"
    MEETING_REMINDER = "MEETING_REMINDER"
    MORNING_BRIEFING = "MORNING_BRIEFING"
    PRE_LOGOFF_WARNING = "PRE_LOGOFF_WARNING"
    WEEKLY_WRAP_UP = "WEEKLY_WRAP_UP"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    SYSTEM_ALERT = "SYSTEM_ALERT"


class DeliveryStatus(str, Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    READ = "READ"
    ACKNOWLEDGED = "ACKNOWLEDGED"


class VoiceIntent(str, Enum):
    START_RECORDING = "START_RECORDING"
    STOP_RECORDING = "STOP_RECORDING"
    COMPLETE_TASK = "COMPLETE_TASK"
    QUERY_SCHEDULE = "QUERY_SCHEDULE"
    QUERY_NEXT_MEETING = "QUERY_NEXT_MEETING"
    ADD_REMINDER = "ADD_REMINDER"
    QUERY_TASK_STATUS = "QUERY_TASK_STATUS"
    GET_PENDING_TASKS = "GET_PENDING_TASKS"
    GET_NEXT_TASK = "GET_NEXT_TASK"
    SCHEDULE_MEETING = "SCHEDULE_MEETING"
    CREATE_FOLLOWUP_MEETING = "CREATE_FOLLOWUP_MEETING"
    UPDATE_TASK = "UPDATE_TASK"
    UNKNOWN = "UNKNOWN"


ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".aac", ".webm", ".m4a"}
ALLOWED_AUDIO_MIME_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/aac",
    "audio/webm",
    "video/webm",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
}
