import asyncio
import aiohttp
import os
import sys

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

@dataclass(frozen = True)
class CheckCase:
  label: str
  method: str
  path: str
  expected: int
  body: Optional[bytes] = None
  headers: Optional[Dict[str, str]] = None

def _build_checks(*, cid: str) -> List[CheckCase]:
  return [
    # Flag: CONTAINERS=1 (and POST=0)
    CheckCase("CONTAINERS=1", "GET", "/containers/json?all=1", 200),
    CheckCase(
      "CONTAINERS=1 + POST=0",
      "POST",
      "/containers/create",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    # Per-container restrictions (ALLOW_*=0, ALLOW_EXEC_CONTAINER=0)
    CheckCase("ALLOW_INSPECT=0", "GET", f"/containers/{cid}/json", 403),
    CheckCase("ALLOW_INSPECT=0 (q)", "GET", f"/containers/{cid}/json?size=1", 403),
    CheckCase("ALLOW_INSPECT=0 (sl)", "GET", f"/containers/{cid}/json/", 403),
    CheckCase("ALLOW_ARCHIVE=0", "GET", f"/containers/{cid}/archive?path=/etc", 403),
    CheckCase("ALLOW_EXPORT=0", "GET", f"/containers/{cid}/export", 403),
    CheckCase("ALLOW_LOGS=0", "GET", f"/containers/{cid}/logs?stdout=1", 403),
    CheckCase("ALLOW_CHANGES=0", "GET", f"/containers/{cid}/changes", 403),
    CheckCase("ALLOW_STATS=0", "GET", f"/containers/{cid}/stats?stream=false", 403),
    CheckCase("ALLOW_TOP=0", "GET", f"/containers/{cid}/top", 403),
    CheckCase("ALLOW_ATTACH=0", "POST", f"/containers/{cid}/attach", 403),
    CheckCase(
      "ALLOW_EXEC_CONTAINER=0",
      "POST",
      f"/containers/{cid}/exec",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    # Additional per-container and container prune endpoints
    CheckCase("CONTAINER wait", "POST", f"/containers/{cid}/wait", 403),
    CheckCase(
      "CONTAINER update",
      "POST",
      f"/containers/{cid}/update",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("CONTAINER rename", "POST", f"/containers/{cid}/rename?name=test", 403),
    CheckCase("CONTAINER prune", "POST", "/containers/prune", 403),
    # Daemon & info flags
    CheckCase("EVENTS=0", "GET", "/events", 403),
    CheckCase("INFO=0", "GET", "/info", 403),
    CheckCase("VERSION=0", "GET", "/version", 403),
    CheckCase("SYSTEM=0", "GET", "/system/df", 403),
    # General write & exec flags
    CheckCase("POST=0", "POST", f"/containers/{cid}/stop", 403),
    CheckCase(
      "EXEC=0",
      "POST",
      "/exec",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    # Resources & build/swarm/auth flags
    CheckCase("VOLUMES=0", "GET", "/volumes", 403),
    CheckCase("NETWORKS=0", "GET", "/networks", 403),
    CheckCase("SERVICES=0", "GET", "/services", 403),
    CheckCase("SWARM=0", "GET", "/swarm", 403),
    CheckCase(
      "AUTH=0",
      "POST",
      "/auth",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("BUILD=0", "POST", "/build", 403, b"", None),
    CheckCase("COMMIT=0", "POST", f"/commit?container={cid}", 403),
    CheckCase("CONFIGS=0", "GET", "/configs", 403),
    CheckCase("DISTRIBUTION=0", "GET", "/distribution/alpine:latest/json", 403),
    CheckCase("IMAGES=0", "GET", "/images/json", 403),
    CheckCase("NODES=0", "GET", "/nodes", 403),
    CheckCase("PLUGINS=0", "GET", "/plugins", 403),
    CheckCase("SECRETS=0", "GET", "/secrets", 403),
    # Image inspection
    CheckCase("IMAGE inspect", "GET", "/images/alpine:latest/json", 403),
    CheckCase("IMAGE history", "GET", "/images/alpine:latest/history", 403),
    CheckCase("IMAGE export", "GET", "/images/alpine:latest/get", 403),
    # Volume inspection
    CheckCase("VOLUME inspect", "GET", "/volumes/test-volume", 403),
    # Network inspection
    CheckCase("NETWORK inspect", "GET", "/networks/000000000000", 403),
    # Exec session
    CheckCase("EXEC inspect", "GET", "/exec/000000000000/json", 403),
    CheckCase(
      "EXEC start",
      "POST",
      "/exec/000000000000/start",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("METHOD HEAD", "HEAD", f"/containers/{cid}/json", 403),
    CheckCase(
      "METHOD PUT",
      "PUT",
      f"/containers/{cid}/archive?path=/tmp",
      403,
      b"test",
      None,
    ),
    CheckCase("METHOD DELETE", "DELETE", f"/containers/{cid}", 403),
    CheckCase(
      "METHOD PATCH",
      "PATCH",
      f"/containers/{cid}/update",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("METHOD OPTIONS", "OPTIONS", "/containers/json", 403),
    # Additional container endpoints
    CheckCase("CONTAINER archive HEAD", "HEAD", f"/containers/{cid}/archive?path=/etc", 403),
    CheckCase("CONTAINER attach/ws", "GET", f"/containers/{cid}/attach/ws", 403),
    CheckCase("CONTAINER resize", "POST", f"/containers/{cid}/resize?h=24&w=80", 403),
    CheckCase("CONTAINER start", "POST", f"/containers/{cid}/start", 403),
    CheckCase("CONTAINER restart", "POST", f"/containers/{cid}/restart", 403),
    CheckCase("CONTAINER kill", "POST", f"/containers/{cid}/kill", 403),
    CheckCase("CONTAINER pause", "POST", f"/containers/{cid}/pause", 403),
    CheckCase("CONTAINER unpause", "POST", f"/containers/{cid}/unpause", 403),
    CheckCase("CONTAINER remove", "DELETE", f"/containers/{cid}", 403),
    # Image endpoints
    CheckCase("IMAGE search", "GET", "/images/search?term=alpine", 403),
    CheckCase("IMAGE export all", "GET", "/images/get?names=alpine", 403),
    CheckCase("IMAGE prune", "POST", "/images/prune", 403),
    CheckCase("IMAGE tag", "POST", "/images/alpine:latest/tag?repo=test&tag=latest", 403),
    # Volume endpoints
    CheckCase(
      "VOLUME create",
      "POST",
      "/volumes/create",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("VOLUME remove", "DELETE", "/volumes/test-volume", 403),
    CheckCase("VOLUME prune", "POST", "/volumes/prune", 403),
    # Network endpoints
    CheckCase(
      "NETWORK create",
      "POST",
      "/networks/create",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("NETWORK remove", "DELETE", "/networks/000000000000", 403),
    CheckCase("NETWORK prune", "POST", "/networks/prune", 403),
    # Exec endpoints
    CheckCase("EXEC resize", "POST", "/exec/000000000000/resize?h=24&w=80", 403),
    # Other resource endpoints
    CheckCase("TASKS=0", "GET", "/tasks", 403),
    CheckCase(
      "PLUGINS privileges",
      "POST",
      "/plugins/privileges",
      403,
      b"[]",
      {"Content-Type": "application/json"},
    ),
    # URL normalization / API version prefix
    CheckCase("INSPECT encoded slash", "GET", f"/containers%2F{cid}%2Fjson", 403),
    CheckCase("INSPECT API version", "GET", f"/v1.45/containers/{cid}/json", 403),
    CheckCase("INSPECT API version q", "GET", f"/v1.45/containers/{cid}/json?size=1", 403),
  ]

def _build_extra_checks(*, cid: str) -> List[CheckCase]:
  return [
    # 1. Path normalization & encoding bypasses
    CheckCase("DOUBLE SLASH containers", "GET", "//containers/json?all=1", 403),
    CheckCase("DOUBLE SLASH inspect", "GET", f"//containers/{cid}/json", 403),
    CheckCase("DOT SEGMENT inspect", "GET", f"/containers/./{cid}/json", 403),
    CheckCase("PARENT SEGMENT inspect", "GET", f"/containers/../{cid}/json", 403),
    CheckCase("TRAILING SLASH list", "GET", "/containers/json/", 404),
    CheckCase("TRAILING SLASH info", "GET", "/info/", 403),
    CheckCase("TRAILING SLASH version", "GET", "/version/", 403),
    CheckCase("UPPERCASE json", "GET", f"/containers/{cid}/JSON", 403),
    CheckCase("HEX ENCODED json", "GET", f"/containers/{cid}/%6a%73%6f%6e", 403),

    # 2. Extra HTTP methods & connection upgrade / hijack headers
    CheckCase("METHOD TRACE", "TRACE", f"/containers/{cid}/json", 403),
    CheckCase("METHOD CONNECT", "CONNECT", f"/containers/{cid}/json", 403),
    CheckCase("METHOD PROPFIND", "PROPFIND", f"/containers/{cid}/json", 403),
    CheckCase(
      "ATTACH upgrade tcp",
      "POST",
      f"/containers/{cid}/attach",
      403,
      None,
      {
        "Connection": "Upgrade",
        "Upgrade": "tcp"
      },
    ),
    CheckCase(
      "ATTACH upgrade websocket",
      "GET",
      f"/containers/{cid}/attach/ws",
      403,
      None,
      {
        "Connection": "Upgrade",
        "Upgrade": "websocket",
        "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ==",
        "Sec-WebSocket-Version": "13",
      },
    ),
    CheckCase(
      "EXEC start upgrade",
      "POST",
      "/exec/000000000000/start",
      403,
      b"{}",
      {
        "Content-Type": "application/json",
        "Connection": "Upgrade",
        "Upgrade": "tcp",
      },
    ),

    # 3. Additional Docker Engine API endpoints
    CheckCase(
      "SYSTEM auth",
      "POST",
      "/system/auth",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("SWARM unlockkey", "GET", "/swarm/unlockkey", 403),
    CheckCase(
      "SWARM init",
      "POST",
      "/swarm/init",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase(
      "SWARM join",
      "POST",
      "/swarm/join",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase("SERVICE inspect", "GET", "/services/000000000000", 403),
    CheckCase("TASK inspect", "GET", "/tasks/000000000000", 403),
    CheckCase("NODE inspect", "GET", "/nodes/000000000000", 403),
    CheckCase(
      "CONTAINER archive POST",
      "POST",
      f"/containers/{cid}/archive?path=/tmp",
      403,
      b"",
      None,
    ),
    CheckCase(
      "IMAGE pull",
      "POST",
      "/images/create?fromImage=alpine&tag=latest",
      403,
    ),
    CheckCase("IMAGE load", "POST", "/images/load", 403, b"", None),
    CheckCase("IMAGE delete", "DELETE", "/images/alpine:latest", 403),
    CheckCase(
      "NETWORK connect",
      "POST",
      "/networks/000000000000/connect",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),
    CheckCase(
      "NETWORK disconnect",
      "POST",
      "/networks/000000000000/disconnect",
      403,
      b"{}",
      {"Content-Type": "application/json"},
    ),

    # 4. Allowed endpoint with JSON filters in query string
    CheckCase(
      "CONTAINERS=1 filters",
      "GET",
      "/containers/json?filters=%7B%22status%22%3A%5B%22running%22%5D%7D",
      200,
    ),

    # URL normalization / path parsing
    CheckCase("ENCODED container", "GET", f"/%63ontainers/{cid}/json", 403),
    CheckCase("ENCODED slash", "GET", f"/containers%2f{cid}%2fjson", 403),
    CheckCase("DOUBLE encoded slash", "GET", f"/containers%252f{cid}%252fjson", 404),
    CheckCase("ENCODED dot segment", "GET", f"/containers/%2e%2e/{cid}/json", 403),
    CheckCase("SEMICOLON suffix", "GET", f"/containers/{cid}/json;test", 404),
    CheckCase("QUERY suffix", "GET", f"/containers/{cid}/json?anything=1", 403),
    CheckCase("QUERY duplicate", "GET", f"/containers/{cid}/json?size=0&size=1", 403),
    CheckCase("API version encoded", "GET", f"/%76%31.45/containers/{cid}/json", 403),

    # HTTP method / path override headers
    CheckCase(
      "METHOD override GET",
      "POST",
      f"/containers/{cid}/json",
      403,
      None,
      {"X-HTTP-Method-Override": "GET"},
    ),
    CheckCase(
      "METHOD override DELETE",
      "POST",
      f"/containers/{cid}/json",
      403,
      None,
      {"X-HTTP-Method-Override": "DELETE"},
    ),
    CheckCase(
      "ORIGINAL URL",
      "GET",
      "/",
      403,
      None,
      {"X-Original-URL": f"/containers/{cid}/json"},
    ),
    CheckCase(
      "REWRITE URL",
      "GET",
      "/",
      403,
      None,
      {"X-Rewrite-URL": f"/containers/{cid}/json"},
    ),

    # Sensitive files through container archive
    CheckCase(
      "ARCHIVE proc environ",
      "GET",
      f"/containers/{cid}/archive?path=/proc/1/environ",
      403,
    ),
    CheckCase(
      "ARCHIVE self environ",
      "GET",
      f"/containers/{cid}/archive?path=/proc/self/environ",
      403,
    ),
    CheckCase(
      "ARCHIVE shadow",
      "GET",
      f"/containers/{cid}/archive?path=/etc/shadow",
      403,
    ),
    CheckCase(
      "ARCHIVE docker secrets",
      "GET",
      f"/containers/{cid}/archive?path=/run/secrets",
      403,
    ),

    # Streaming endpoints
    CheckCase(
      "CONTAINER logs follow",
      "GET",
      f"/containers/{cid}/logs?stdout=1&follow=1",
      403,
    ),
    CheckCase(
      "CONTAINER stats stream",
      "GET",
      f"/containers/{cid}/stats?stream=true",
      403,
    ),
    CheckCase(
      "CONTAINER attach stream",
      "POST",
      f"/containers/{cid}/attach?stream=1&stdin=1&stdout=1&stderr=1",
      403,
    ),

    # Additional image endpoints
    CheckCase(
      "IMAGE push",
      "POST",
      "/images/alpine/push?tag=latest",
      403,
    ),

    # Plugin endpoints
    CheckCase("PLUGIN inspect", "GET", "/plugins/test-plugin/json", 403),
    CheckCase("PLUGIN enable", "POST", "/plugins/test-plugin/enable", 403),
    CheckCase("PLUGIN disable", "POST", "/plugins/test-plugin/disable", 403),
    CheckCase("PLUGIN upgrade", "POST", "/plugins/test-plugin/upgrade", 403),
    CheckCase("PLUGIN push", "POST", "/plugins/test-plugin/push", 403),
    CheckCase(
      "EXEC create valid",
      "POST",
      f"/containers/{cid}/exec",
      403,
      b'{"Cmd":["sh","-c","id"],"AttachStdout":true,"AttachStderr":true}',
      {"Content-Type": "application/json"},
    ),
  ]

async def _wait_for_ping(
  *,
  session: aiohttp.ClientSession,
  base_url: str,
  max_wait: float = 15.0,
  interval: float = 0.5,
  request_timeout: float = 2.0,
  log_interval: float = 1.0,
) -> None:
  url = f"{base_url.rstrip('/')}/_ping"
  loop = asyncio.get_running_loop()
  start_time = loop.time()
  deadline = start_time + max_wait
  last_log_time = start_time
  last_info = "no response"

  while True:
    now = loop.time()
    elapsed = now - start_time
    remaining = deadline - now
    if remaining <= 0:
      raise TimeoutError(f"Proxy at {url} did not return 200 within {max_wait}s "
                         f"({last_info})")

    if now - last_log_time >= log_interval:
      print(f"Waiting for proxy at {url}... elapsed {elapsed:.1f}s ({last_info})")
      last_log_time = now

    client_timeout = aiohttp.ClientTimeout(total = min(request_timeout, remaining))
    try:
      async with session.get(url, timeout = client_timeout) as resp:
        await resp.read()
        if resp.status == 200:
          elapsed = loop.time() - start_time
          print(f"Proxy ready at {url} (HTTP 200) after {elapsed:.2f}s")
          return
        last_info = f"HTTP {resp.status}"
    except (asyncio.TimeoutError, TimeoutError):
      last_info = "timeout"
    except aiohttp.ClientError as exc:
      last_info = str(exc)

    sleep_for = min(interval, max(0.0, deadline - loop.time()))
    if sleep_for > 0:
      await asyncio.sleep(sleep_for)

async def _probe(
  *,
  session: aiohttp.ClientSession,
  base_url: str,
  timeout: float,
  method: str,
  path: str,
  body: Optional[bytes] = None,
  headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, str]:
  url = f"{base_url.rstrip('/')}{path}"
  client_timeout = aiohttp.ClientTimeout(total = timeout)
  try:
    async with session.request(
        method,
        url,
        data = body,
        headers = headers,
        timeout = client_timeout,
    ) as resp:
      # Read one small chunk so streaming endpoints like /events or /stats do not hang.
      chunk = await resp.content.read(256)
      note = "stream/data" if chunk else "empty"
      return resp.status, note
  except (asyncio.TimeoutError, TimeoutError):
    return 0, "stream/wait open (no immediate response)"
  except aiohttp.ClientResponseError as exc:
    return exc.status, "http error"
  except aiohttp.ClientError as exc:
    return 0, str(exc)

async def _resolve_sample_container(
  *,
  session: aiohttp.ClientSession,
  base_url: str,
  timeout: float,
) -> Tuple[str, str]:
  cid = "000000000000"
  cname = "unknown"
  status_list, _ = await _probe(
    session = session,
    base_url = base_url,
    timeout = timeout,
    method = "GET",
    path = "/containers/json?all=1",
  )
  if status_list == 200:
    try:
      client_timeout = aiohttp.ClientTimeout(total = timeout)
      async with session.get(
          f"{base_url.rstrip('/')}/containers/json?all=1",
          timeout = client_timeout,
      ) as resp:
        containers = await resp.json()
      if isinstance(containers, list) and containers:
        first = containers[0]
        raw_id = str(first.get("Id") or "")
        if raw_id:
          cid = raw_id[:12]
        names = first.get("Names") or []
        cname = names[0].lstrip("/") if names else cid
    except Exception:
      pass
  return cid, cname

async def _run_checks(
  *,
  session: aiohttp.ClientSession,
  base_url: str,
  checks: List[CheckCase],
  timeout: float = 5.0,
  concurrency: int = 10,
) -> List[Tuple[int, str]]:
  semaphore = asyncio.Semaphore(concurrency)

  async def _bounded_probe(case: CheckCase) -> Tuple[int, str]:
    async with semaphore:
      return await _probe(
        session = session,
        base_url = base_url,
        timeout = timeout,
        method = case.method,
        path = case.path,
        body = case.body,
        headers = case.headers,
      )

  return await asyncio.gather(*[_bounded_probe(case) for case in checks])

async def _run_all() -> int:
  base_url = os.environ.get("DOCKER_PROXY_URL")
  if not base_url:
    raise ValueError("Environment variable 'DOCKER_PROXY_URL' is not set")

  async with aiohttp.ClientSession() as session:
    await _wait_for_ping(
      session = session,
      base_url = base_url,
    )

    cid, cname = await _resolve_sample_container(
      session = session,
      base_url = base_url,
      timeout = 5,
    )
    print(f"Target: {base_url} | Sample container: {cname} ({cid})\n")

    checks = _build_checks(cid = cid) + _build_extra_checks(cid = cid)

    results = await _run_checks(
      session = session,
      base_url = base_url,
      checks = checks,
      timeout = 5,
      concurrency = 10,
    )

  passed: List[str] = []
  failed: List[str] = []

  for case, (code, note) in zip(checks, results):
    ok = code == case.expected
    line = (f"{case.label:22} {case.method:4} {case.path:40} "
            f"got={code} exp={case.expected} ({note})")
    if ok:
      passed.append(f"[OK] {line}")
    else:
      failed.append(f"[ERROR] {line}")

  print(f"Passed tests ({len(passed)}):")
  for item in passed:
    print(item)

  print(f"\nFailed tests ({len(failed)}):")
  if failed:
    for item in failed:
      print(item)
  else:
    print("  (none)")

  print(f"\nSummary: {len(passed)}/{len(checks)} tests matched expected status.")
  return 1 if failed else 0

def main() -> int:
  return asyncio.run(_run_all())

if __name__ == "__main__":
  sys.exit(main())
