from typing import Literal

from .management import EXPECTED, KEY, PAGE, Actions, Name

ManageServiceRequest = Actions(
    "Service",
    status={"restart_id": (Name | None, None)},
    restart={**KEY, "expected_worker_id": (Name | None, None)},
    diagnose={},
    logs={**PAGE, "source": (Literal["daemon", "worker"], "worker")},
    history=PAGE,
    drain={**KEY, **EXPECTED},
    resume={**KEY, **EXPECTED},
)
