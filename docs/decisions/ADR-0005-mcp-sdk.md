# ADR-0005: `mcp==1.30.0` (official SDK, v1 line) for server and client

Status: accepted (2026-11-28)

**Context.** `mcp` 2.x (latest 2.3.0, 2026-10-02) renamed FastMCP to `MCPServer`, moved
to the stateless 2026-07-28 spec revision and changed field names. The last 1.x release
is 1.30.0 (2026-09-07), speaking protocol revision 2025-11-25 [R:mcp]. Most third-party
servers in the comparison were built on 1.x/2025-11-25 era SDKs.

**Decision.** Pin `mcp==1.30.0`. Verified on REF-LAPTOP (2026-11-24): a `FastMCP` stdio
server with a pydantic-returning tool, driven by `ClientSession` + `stdio_client`,
negotiated protocol `2025-11-25`, exposed `outputSchema`, and returned
`structuredContent`. Exact code:

```python
# server
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ferret-loc")


@mcp.tool()
def locate(query: str, max_lines: int = 100) -> LocateResult: ...


mcp.run()  # stdio

# client (tests, bench/mcp_adapter.py)
from datetime import timedelta
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

params = StdioServerParameters(command=sys.executable, args=["-m", "ferret_loc", "serve"])
async with stdio_client(params) as (read, write):
    async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=600)) as s:
        await s.initialize()
        res = await s.call_tool("locate", {"query": "..."})
        res.isError
        res.structuredContent
        res.content[0].text
```

**Rejected.** `mcp==2.3.0` (API rename; older models and most docs online describe the
1.x API; protocol mismatch risk with comparison servers — revisit after v0.1.0, logged in
human_in_loop.md Open decisions). `fastmcp` 4.x (requires mcp ≥ 2.3; larger dependency tree).

**Consequences.** Never `print()` to stdout inside the server process. Upgrade to 2.x is a
post-ship task, not part of this plan.
