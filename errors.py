class SynthFlowError(Exception):
    """Base exception for the SynthFlow project."""


class QueryValidationError(SynthFlowError, ValueError):
    """Raised when the user query is empty or malformed."""


class PipelineExecutionError(SynthFlowError, RuntimeError):
    """Raised when one of the pipeline stages fails."""


class ToolExecutionError(PipelineExecutionError):
    """Raised when a collect-layer tool fails."""


class GenerationError(PipelineExecutionError):
    """Raised when the generation layer fails."""


class EvaluationError(PipelineExecutionError):
    """Raised when the evaluation layer fails."""


class StorageError(PipelineExecutionError):
    """Raised when the persistence layer fails."""
