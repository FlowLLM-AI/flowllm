"""Register built-in backends in a single application registry."""

__all__ = ["register"]


def register(registry):
    # Reading a packaged preset should not load clients or native probes.
    from ..components import DaemonClient, HttpClient, LocalMachineComponent, MCPClient
    from ..jobs import BackgroundJob, BaseJob, CronJob, StreamJob
    from ..steps.management import (
        MachineStatusStep,
        ManageComponentsStep,
        ManageJobsStep,
        ManagePluginsStep,
        ManageServiceStep,
        ManageTaskStep,
    )
    from ..steps.system import BuildSkillStep, HealthCheckStep, HelpStep, VersionStep

    for name, cls in {
        "base": BaseJob,
        "stream": StreamJob,
        "background": BackgroundJob,
        "cron": CronJob,
    }.items():
        registry.register("job", name, cls)
    for name, cls in {
        "build_skill": BuildSkillStep,
        "version": VersionStep,
        "help": HelpStep,
        "health_check": HealthCheckStep,
        "machine_status": MachineStatusStep,
        "manage_service": ManageServiceStep,
        "manage_task": ManageTaskStep,
        "manage_jobs": ManageJobsStep,
        "manage_components": ManageComponentsStep,
        "manage_plugins": ManagePluginsStep,
    }.items():
        registry.register("step", name + "_step", cls)
    registry.register("machine", "local", LocalMachineComponent)
    registry.register("daemon_client", "local", DaemonClient)
    registry.register("client", "http", HttpClient)
    registry.register("client", "mcp", MCPClient)
