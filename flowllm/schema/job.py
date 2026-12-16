from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


def uid():
    return uuid4().hex


def now():
    return datetime.now(UTC).isoformat()


class FlowError(Exception):
    def __init__(self, code: str, message: str = "", *, retryable=False):
        self.code = code
        self.retryable = retryable
        super().__init__(message or code)

    def detail(self):
        return {"code": self.code, "message": str(self), "retryable": self.retryable}


def compile_parameters(job: str, parameters: dict):
    """Compile YAML parameters once per job, resolving only local schema references."""
    from jsonschema.exceptions import SchemaError
    from jsonschema.validators import validator_for
    from referencing import Registry

    schema = {"type": "object", "additionalProperties": False, **parameters}
    try:
        validator = validator_for(schema)
        validator.check_schema(schema)
        return validator(schema, registry=Registry())
    except (SchemaError, TypeError) as exc:
        raise FlowError("invalid_config", f"jobs.{job}.parameters: invalid JSON Schema") from exc


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Response(BaseModel):
    success: bool = True
    answer: Any = None
    metadata: dict = Field(default_factory=dict)

    def fail(self, error: FlowError):
        self.success = False
        self.answer = None
        self.metadata["error"] = error.detail()
        return self


class StreamChunk(BaseModel):
    event: Literal["data", "error", "done"] = "data"
    data: Any = None
