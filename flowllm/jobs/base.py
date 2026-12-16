from copy import deepcopy
from functools import partial

from pydantic import ValidationError

from ..core.dependencies import refs
from ..core.scope import MANAGEMENT
from ..schema import Actions, FlowError, MachineStatusRequest, Request
from ..schema.job import compile_parameters


class BaseJob:
    def __init__(self, app, name, config):
        self.app, self.name, self.config = app, name, config
        self._steps = {}
        self.factories = {}
        self._dependencies = []
        self.requires_daemon = False
        self.model = None
        self.next_run = None
        self.loop = None
        self.schedule_error = None
        self.completed = False
        for stage, field in (("call", "steps"), ("init", "init_steps"), ("scheduled", "cron_steps")):
            self._steps[stage] = []
            for i, entry in enumerate(getattr(config, field)):
                path = f"jobs.{name}.{field}.{i}"
                backend = entry.get("backend")
                if not isinstance(backend, str):
                    raise ValueError(f"{path} requires a step backend")
                # These steps rely on the permissions attached to their canonical job names.
                canonical = backend.removesuffix("_step")
                if backend.endswith("_step") and canonical in MANAGEMENT and canonical != name:
                    raise ValueError(f"{backend} requires job {canonical}")
                cls = app.registry.get("step", backend)
                params = {k: v for k, v in entry.items() if k != "backend"}
                prepare = partial(cls.prepare, app, path, **params)
                self._steps[stage].append((backend, prepare))
                for attr, ref in refs(cls).items():
                    if ref.kind == "daemon_client" and (not ref.optional or params.get(attr)):
                        self.requires_daemon = True
                    if app.graph.lazy and params.get(attr):
                        self._dependencies.append((ref.kind, params[attr]))
                if stage == "call" and cls.input_model is not None:
                    if self.model is not None and self.model is not cls.input_model:
                        raise FlowError("invalid_config", f"{path}: inconsistent step input models")
                    self.model = cls.input_model
        if self.model and config.parameters is not None:
            raise FlowError("invalid_config", f"jobs.{name}: choose parameters or a step input_model")
        self.validator = (
            compile_parameters(name, config.parameters) if config.parameters is not None else None
        )
        if self.validator is None:
            self.model = self.model or Request

        if not app.graph.lazy:
            self.bind()

    def bind(self):
        self.factories = {
            stage: [(name, prepare()) for name, prepare in steps] for stage, steps in self._steps.items()
        }
        self._steps.clear()

    def schema(self, caller):
        if isinstance(self.model, Actions):
            return self.model.schema(caller.options(self.name).get("actions"))
        if self.validator:
            schema = deepcopy(self.validator.schema)
            assert isinstance(schema, dict)
        else:
            assert self.model is not None
            schema = self.model.model_json_schema()
        options = caller.options(self.name)
        if self.model is MachineStatusRequest and "sections" in options:
            items = schema["properties"]["sections"]["anyOf"][0]["items"]
            items["enum"] = [s for s in items["enum"] if s in options["sections"]]
        actions = options.get("actions")
        if actions is None:
            return schema
        properties = dict(schema.get("properties", {}))
        field = properties.get("action", {})
        if isinstance(field, dict):
            choices = field.get("enum", actions)
            properties["action"] = {**field, "enum": [a for a in choices if a in actions]}
        required = list(dict.fromkeys([*schema.get("required", []), "action"]))
        return {**schema, "properties": properties, "required": required}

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
            return params
        try:
            if isinstance(self.model, Actions):
                return self.model.validate(params)
            assert self.model is not None
            return self.model.model_validate(params)
        except ValidationError as exc:
            bad = exc.errors()[0]
            raise FlowError("invalid_request", ".".join(map(str, bad["loc"])) + " " + bad["type"]) from None

    async def run(self, ctx, phase):
        if not self.factories:
            self.bind()
        for key in self._dependencies:
            await self.app.graph.start(key)
        for name, factory in self.factories[phase]:
            ctx.execution["step"] = name
            await factory(ctx).execute()
            if not ctx.response.success:
                break
