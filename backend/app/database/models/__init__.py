from app.database.models.user import Profile, ResearchInterest
from app.database.models.paper import (
    Paper,
    PaperAuthor,
    PaperEmbedding,
    SavedPaper,
    PaperView,
    DismissedRecommendation,
    PaperCollection,
    CollectionPaper,
)
from app.database.models.document import (
    UploadedDocument,
    DocumentChunk,
    PaperAnalysis,
    DocumentQuestion,
    ResearchQuestion,
)
from app.database.models.collaboration import (
    CollaborationRequest,
    ResearcherConnection,
    Notification,
    ActivityLog,
)
from app.database.models.project import (
    ResearchProject,
    ProjectMember,
    ProjectPaper,
    ProjectTask,
    ProjectComment,
    ResearchNote,
    ProposalDraft,
)

__all__ = [
    "Profile",
    "ResearchInterest",
    "Paper",
    "PaperAuthor",
    "PaperEmbedding",
    "SavedPaper",
    "PaperView",
    "DismissedRecommendation",
    "PaperCollection",
    "CollectionPaper",
    "UploadedDocument",
    "DocumentChunk",
    "PaperAnalysis",
    "DocumentQuestion",
    "ResearchQuestion",
    "CollaborationRequest",
    "ResearcherConnection",
    "Notification",
    "ActivityLog",
    "ResearchProject",
    "ProjectMember",
    "ProjectPaper",
    "ProjectTask",
    "ProjectComment",
    "ResearchNote",
    "ProposalDraft",
]

