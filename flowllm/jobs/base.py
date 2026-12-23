from copy import deepcopy

from pydantic import TypeAdapter, ValidationError

from ..core.access.policy import project_schema
from ..core.dependencies import refs, validate_binding
from ..core.registry import register
from ..schema import Actions, FlowError, Request
from ..schema.job import compile_parameters


@register("json")
class BaseJob:
    def __init__(self, app, name, config):
        self.app, self.name, self.config = app, name, config
        self.steps = []
        self.supports_targets = True
        self.model = self.output = self.event = None
        self.requires_daemon = bool(config.tasks)
        for i, entry in enumerate(config.steps):
            path = f"jobs.{name}.steps.{i}"
            cls = app.registry.get("step", entry.backend)
            if cls.required_job and cls.required_job != name:
                raise ValueError(f"{entry.backend} requires job {cls.required_job}")
            self.supports_targets &= cls.supports_targets
            settings = validate_binding(cls, entry, path)
            links = {attr: (ref.kind, entry.refs.get(attr)) for attr, ref in refs(cls).items()}
            self.requires_daemon |= any(
                kind == "daemon_client" and key is not None for kind, key in links.values()
            )
            self.steps.append((entry.backend, cls, settings, links))
            if cls.input_model is not None:
                if self.model is not None and self.model is not cls.input_model:
                    raise FlowError("invalid_config", f"{path}: inconsistent step input models")
                self.model = cls.input_model
            if cls.output_model is not None:
                if self.output or config.mode != "json" or i != len(config.steps) - 1:
                    raise ValueError(f"{path}: output_model belongs on the final JSON step")
                self.output = TypeAdapter(cls.output_model)
            if cls.event_model is not None:
                if self.event or config.mode != "stream":
                    raise ValueError(f"{path}: declare one event_model per stream")
                self.event = TypeAdapter(cls.event_model)
        if self.model and config.parameters is not None:
            raise FlowError("invalid_config", f"jobs.{name}: choose parameters or a step input_model")
        self.validator = (
            compile_parameters(name, config.parameters) if config.parameters is not None else None
        )
        if self.validator is None:
            self.model = self.model or Request

    def schema(self, caller):
        if isinstance(self.model, Actions):
            schema = self.model.schema(caller.options(self.name).get("actions"))
        elif self.validator:
            schema = deepcopy(self.validator.schema)
            assert isinstance(schema, dict)
        else:
            assert self.model is not None
            schema = self.model.model_json_schema()
        return project_schema(self.name, schema, caller.options(self.name))

    def prepare_call(self, params, caller):
        request = self.parse(params)
        action = request.get("action") if isinstance(request, dict) else getattr(request, "action", None)
        allowed = caller.options(self.name).get("actions")
        if allowed is not None and action not in allowed:
            raise FlowError("forbidden")
        return request, action

    def parse(self, params):
        if self.validator:
            if not self.validator.is_valid(params):
                raise FlowError("invalid_request", self.name)
            return deepcopy(params)
        try:
            if isinstance(self.model, Actions):
                return self.model.validate(params)
            assert self.model is not None
            return self.model.model_validate(params)
        except ValidationError as exc:
            bad = exc.errors()[0]
            raise FlowError("invalid_request", ".".join(map(str, bad["loc"])) + " " + bad["type"]) from None

    async def run(self, ctx):
        for backend, cls, settings, links in self.steps:
            ctx.execution["step"] = backend
            step = cls()
            step.settings = settings.model_copy(deep=True)
            for attr, (kind, name) in links.items():
                setattr(step, attr, await self.app.graph.get(kind, name) if name is not None else None)
            await step.execute(ctx)
            if not ctx.response.success:
                return
        if self.output:
            value = self.output.validate_python(ctx.response.answer)
            ctx.response.answer = self.output.dump_python(value, mode="json")
