"""Test-only LiteLLM callback: skip Google sign-in for the Vertex AI route.

The evaluation proxy reaches Claude Opus 5.5 as `vertex_ai/claude-opus-5-5`.
To exercise that exact LiteLLM code path against the local fake model (no
network, no cost), the config points the route's `api_base` at the fake and
this module replaces LiteLLM's Google access-token lookup with a dummy token.
"""

from __future__ import annotations

from typing import Any

from litellm.integrations import custom_logger
from litellm.llms.vertex_ai import vertex_llm_base


def _token(self: Any, credentials: Any = None, project_id: Any = None,
           **_kw: Any) -> tuple[str, str]:
  del self, credentials
  return "fake-vertex-token", project_id or "fake-project"


async def _token_async(self: Any, credentials: Any = None,
                       project_id: Any = None, **_kw: Any) -> tuple[str, str]:
  return _token(self, credentials, project_id)


vertex_llm_base.VertexBase.get_access_token = _token
vertex_llm_base.VertexBase.get_access_token_async = _token_async
if hasattr(vertex_llm_base.VertexBase, "_ensure_access_token_async"):
  async def _ensure_async(self: Any, credentials: Any, project_id: Any,
                          custom_llm_provider: Any) -> tuple[str, str]:
    del custom_llm_provider
    return _token(self, credentials, project_id)
  vertex_llm_base.VertexBase._ensure_access_token_async = _ensure_async  # pylint: disable=protected-access


class FakeAuth(custom_logger.CustomLogger):
  pass


instance = FakeAuth()
