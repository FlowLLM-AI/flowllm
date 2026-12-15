from typing import Annotated

from pydantic import Field

from .management import FILTER, KEY, NAME, PAGE, Actions, Limit, Name

ID = {"task_id": Name}
ManageTaskRequest = Actions(
    "Task",
    types=FILTER,
    submit={**NAME, **KEY, "args": dict},
    list={**FILTER, **PAGE, "state": (Name | None, None)},
    get=ID,
    logs={**ID, **PAGE},
    stop={**ID, "grace_seconds": (Annotated[int, Field(ge=0, le=60)], 10)},
    retry={**ID, **KEY},
    delete=ID,
    cleanup={
        **FILTER,
        "retention_days": Annotated[int, Field(gt=0)],
        "limit": (Limit, 100),
        "dry_run": (bool, True),
    },
    stats=FILTER,
)
