"""Inputs for the news report."""

from flowllm import Request


class NewsReportRequest(Request):
    sources: list[str]
