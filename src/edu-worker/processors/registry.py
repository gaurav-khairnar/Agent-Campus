"""Processor registry for mapping task types to processors."""

from edu_core.services.search import SearchService
from edu_queue.schemas import TaskType

from processors.base import BaseProcessor
from processors.chat_title import ChatTitleProcessor
from processors.document import DocumentProcessor
from processors.flashcard import FlashcardProcessor
from processors.mind_map import MindMapProcessor
from processors.note import NoteProcessor
from processors.quiz import QuizProcessor


class ProcessorRegistry:
    """Registry for task type to processor mapping."""

    def __init__(
        self,
        search_service: SearchService,
        azure_openai_chat_deployment: str,
        azure_openai_endpoint: str,
        azure_openai_api_version: str,
        azure_storage_connection_string: str,
        azure_storage_input_container_name: str,
        azure_storage_output_container_name: str,
        azure_cu_endpoint: str,
        azure_cu_key: str,
        azure_cu_analyzer_id: str,
        azure_openai_embedding_deployment: str,
        gemini_api_key: str = "",
        gemini_model: str = "gemini-4-hydrogen",
        gemini_embedding_model: str = "gemini-embedding-001",
        gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/",
    ):
        """Initialize the registry with required services."""
        self.search_service = search_service
        self.azure_openai_chat_deployment = azure_openai_chat_deployment
        self.azure_openai_endpoint = azure_openai_endpoint
        self.azure_openai_api_version = azure_openai_api_version
        self.azure_storage_connection_string = azure_storage_connection_string
        self.azure_storage_input_container_name = azure_storage_input_container_name
        self.azure_storage_output_container_name = azure_storage_output_container_name
        self.azure_cu_endpoint = azure_cu_endpoint
        self.azure_cu_key = azure_cu_key
        self.azure_cu_analyzer_id = azure_cu_analyzer_id
        self.azure_openai_embedding_deployment = azure_openai_embedding_deployment
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self.gemini_embedding_model = gemini_embedding_model
        self.gemini_base_url = gemini_base_url

    def get_processor(self, task_type: TaskType) -> BaseProcessor:
        """Get processor for a task type."""
        factories = {
            TaskType.CHAT_TITLE_GENERATION: lambda: ChatTitleProcessor(
                self.azure_openai_chat_deployment,
                self.azure_openai_endpoint,
                self.azure_openai_api_version,
            ),
            TaskType.FLASHCARD_GENERATION: lambda: FlashcardProcessor(
                self.search_service,
                self.azure_openai_chat_deployment,
                self.azure_openai_endpoint,
                self.azure_openai_api_version,
                self.azure_storage_connection_string,
                self.azure_storage_output_container_name,
            ),
            TaskType.QUIZ_GENERATION: lambda: QuizProcessor(
                self.search_service,
                self.azure_openai_chat_deployment,
                self.azure_openai_endpoint,
                self.azure_openai_api_version,
                self.azure_storage_connection_string,
                self.azure_storage_output_container_name,
            ),
            TaskType.NOTE_GENERATION: lambda: NoteProcessor(
                self.search_service,
                self.azure_openai_chat_deployment,
                self.azure_openai_endpoint,
                self.azure_openai_api_version,
                self.azure_storage_connection_string,
                self.azure_storage_output_container_name,
            ),
            TaskType.MIND_MAP_GENERATION: lambda: MindMapProcessor(
                self.search_service,
                self.azure_openai_chat_deployment,
                self.azure_openai_endpoint,
                self.azure_openai_api_version,
                self.azure_storage_connection_string,
                self.azure_storage_output_container_name,
            ),
            TaskType.DOCUMENT_PROCESSING: lambda: DocumentProcessor(
                azure_storage_connection_string=self.azure_storage_connection_string,
                azure_storage_input_container_name=self.azure_storage_input_container_name,
                azure_storage_output_container_name=self.azure_storage_output_container_name,
                azure_cu_endpoint=self.azure_cu_endpoint,
                azure_cu_key=self.azure_cu_key,
                azure_cu_analyzer_id=self.azure_cu_analyzer_id,
                azure_openai_embedding_deployment=self.azure_openai_embedding_deployment,
                azure_openai_endpoint=self.azure_openai_endpoint,
                azure_openai_api_version=self.azure_openai_api_version,
                gemini_api_key=self.gemini_api_key,
                gemini_embedding_model=self.gemini_embedding_model,
                gemini_base_url=self.gemini_base_url,
            ),
        }

        factory = factories.get(task_type)
        if not factory:
            raise ValueError(f"Unknown task type: {task_type}")

        return factory()
