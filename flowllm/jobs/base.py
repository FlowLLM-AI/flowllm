from copy import deepcopy

from jsonschema import Draft202012Validator
from pydantic import ValidationError
from referencing import Registry

from ..core.scope import MANAGEMENT
from ..schema import Actions, FlowError, Request


class BaseJob:
    def __init__(self, app, name, config):
        self.app, self.name, self.config = app, name, config
        self.stages = {}
        self.model = None
        self.next_run = None
        self.loop = None
        for stage, steps in (
            ("call", config.steps),
            ("init", config.init_steps),
            ("scheduled", config.cron_steps),
        ):
            self.stages[stage] = []
            for i, entry in enumerate(steps):
                backend = entry.get("backend")
                if not isinstance(backend, str):
                    raise ValueError(f"jobs.{name}.{stage}.{i} requires a step backend")
                # These steps rely on the permissions attached to their canonical job names.
                canonical = backend.removesuffix("_step")
                if backend.endswith("_step") and canonical in MANAGEMENT and canonical != name:
                    raise ValueError(f"{backend} requires job {canonical}")
                cls = app.registry.get("step", backend)
                params = {k: v for k, v in entry.items() if k != "backend"}
                factory = cls.prepare(app, f"jobs.{name}.{stage}.{i}", **params)
                self.stages[stage].append((backend, factory))
                if stage == "call" and len(steps) == 1:
                    self.model = cls.input_model
        if self.model and config.parameters is not None:
            raise ValueError(f"duplicate schema for {name}")
        self.validator = None
        if config.parameters is not None:
            schema = {"type": "object", "additionalProperties": False, **config.parameters}
            Draft202012Validator.check_schema(schema)
            self.validator = Draft202012Validator(schema, registry=Registry())
        else:
            self.model = self.model or Request

    def schema(self, caller):
        if isinstance(self.model, Actions):
            return self.model.schema(caller.options(self.name).get("actions"))
        if self.validator:
            schema = deepcopy(self.validator.schema)
            assert isinstance(schema, dict)
        else:
            assert self.model is not None
            schema = self.model.model_json_schema()
        actions = caller.options(self.name).get("actions")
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
        for name, factory in self.stages[phase]:
            ctx.execution["step"] = name
            await factory(ctx).execute()
            if not ctx.response.success:
                break
