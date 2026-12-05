from dataclasses import dataclass
import asyncio
import os
import re
import subprocess
import sys
import tempfile
import time
import httpx

from app.core.config import get_settings

settings = get_settings()

JUDGE0_LANGUAGE_IDS = {
    "c": 103,
    "cpp": 105,
    "java": 91,
    "python": 92,
}

WANDBOX_COMPILERS = {
    "c": "gcc-13.2.0-c",
    "cpp": "gcc-13.2.0",
    "java": "openjdk-jdk-21+35",
    "python": "cpython-3.15.2",
}


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    compile_output: str
    status: str  # ok | compilation_error | runtime_error | time_limit | service_error
    runtime_ms: int
    engine: str


def normalize_output(value: str) -> str:
    """Normalize trailing whitespace and CRLF across OS runtimes."""
    lines = [line.rstrip() for line in value.replace("\r\n", "\n").strip().split("\n")]
    return "\n".join(lines).strip()


def _prepare_wandbox_code(language: str, source_code: str) -> str:
    """Adapt Java public class Main to Wandbox's prog.java filename requirement."""
    if language == "java":
        return re.sub(r"\bpublic\s+class\s+Main\b", "class Main", source_code)
    return source_code


async def _execute_via_judge0(
    language: str, source_code: str, stdin_data: str
) -> ExecutionResult:
    lang_id = JUDGE0_LANGUAGE_IDS[language]
    url = f"{settings.judge0_api_url.rstrip('/')}/submissions?base64_encoded=false&wait=true"
    headers = {"Content-Type": "application/json"}
    if settings.judge0_api_key:
        headers["X-RapidAPI-Key"] = settings.judge0_api_key
    if settings.judge0_api_host:
        headers["X-RapidAPI-Host"] = settings.judge0_api_host

    started = time.perf_counter()
    async with httpx.AsyncClient(timeout=settings.code_execution_timeout_seconds + 8) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={
                "language_id": lang_id,
                "source_code": source_code,
                "stdin": stdin_data,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    status_id = (data.get("status") or {}).get("id", 0)
    stdout = data.get("stdout") or ""
    stderr = data.get("stderr") or ""
    compile_out = data.get("compile_output") or ""
    time_sec = float(data.get("time") or 0)
    runtime_ms = int(time_sec * 1000) if time_sec > 0 else elapsed_ms

    if status_id == 6:
        status = "compilation_error"
    elif status_id == 5:
        status = "time_limit"
    elif status_id in (7, 8, 9, 10, 11, 12, 13, 14):
        status = "runtime_error"
    else:
        status = "ok"

    return ExecutionResult(
        stdout=stdout,
        stderr=stderr,
        compile_output=compile_out,
        status=status,
        runtime_ms=runtime_ms,
        engine="judge0",
    )


async def _execute_via_wandbox(
    language: str, source_code: str, stdin_data: str
) -> ExecutionResult:
    compiler = WANDBOX_COMPILERS[language]
    prepared_code = _prepare_wandbox_code(language, source_code)

    last_exc: Exception | None = None
    data: dict = {}
    elapsed_ms = 0

    for attempt in range(4):
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(
                timeout=settings.code_execution_timeout_seconds + 12
            ) as client:
                resp = await client.post(
                    "https://wandbox.org/api/compile.json",
                    json={
                        "compiler": compiler,
                        "code": prepared_code,
                        "stdin": stdin_data,
                    },
                )
                if resp.status_code >= 429 and attempt < 3:
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue
                resp.raise_for_status()
                data = resp.json()
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                last_exc = None
                break
        except Exception as exc:
            last_exc = exc
            if attempt < 3:
                await asyncio.sleep(1.0 * (attempt + 1))
                continue

    if last_exc is not None:
        raise last_exc
    compile_err = data.get("compiler_error") or ""
    prog_err = data.get("program_error") or ""
    prog_out = data.get("program_output") or ""
    exit_code = str(data.get("status", "0"))
    signal = data.get("signal") or ""

    if compile_err and exit_code != "0" and not prog_out and not prog_err:
        status = "compilation_error"
    elif "KILL" in signal.upper() or "XCPU" in signal.upper():
        status = "time_limit"
    elif exit_code != "0" or prog_err:
        status = "runtime_error" if exit_code != "0" else "ok"
    else:
        status = "ok"

    return ExecutionResult(
        stdout=prog_out,
        stderr=prog_err,
        compile_output=compile_err,
        status=status,
        runtime_ms=elapsed_ms,
        engine="wandbox",
    )


def _execute_local_fallback(
    language: str, source_code: str, stdin_data: str
) -> ExecutionResult:
    """Isolated temp-directory subprocess fallback for Python and Java."""
    started = time.perf_counter()
    timeout_sec = min(5, settings.code_execution_timeout_seconds)

    with tempfile.TemporaryDirectory(prefix="careerx_exec_") as tmp_dir:
        try:
            if language == "python":
                script_path = os.path.join(tmp_dir, "main.py")
                with open(script_path, "w", encoding="utf-8") as fh:
                    fh.write(source_code)
                proc = subprocess.run(
                    [sys.executable, "-I", script_path],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    cwd=tmp_dir,
                )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                return ExecutionResult(
                    stdout=proc.stdout,
                    stderr=proc.stderr,
                    compile_output="",
                    status="ok" if proc.returncode == 0 else "runtime_error",
                    runtime_ms=elapsed_ms,
                    engine="local-python-sandbox",
                )

            if language == "java":
                java_path = os.path.join(tmp_dir, "Main.java")
                with open(java_path, "w", encoding="utf-8") as fh:
                    fh.write(source_code)
                comp = subprocess.run(
                    ["javac", java_path],
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    cwd=tmp_dir,
                )
                if comp.returncode != 0:
                    elapsed_ms = int((time.perf_counter() - started) * 1000)
                    return ExecutionResult(
                        stdout="",
                        stderr="",
                        compile_output=comp.stderr,
                        status="compilation_error",
                        runtime_ms=elapsed_ms,
                        engine="local-java-sandbox",
                    )
                proc = subprocess.run(
                    ["java", "-Xmx128m", "-cp", tmp_dir, "Main"],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    cwd=tmp_dir,
                )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                return ExecutionResult(
                    stdout=proc.stdout,
                    stderr=proc.stderr,
                    compile_output="",
                    status="ok" if proc.returncode == 0 else "runtime_error",
                    runtime_ms=elapsed_ms,
                    engine="local-java-sandbox",
                )

            return ExecutionResult(
                stdout="",
                stderr="Sandboxed compiler service unreachable and no local C/C++ compiler installed.",
                compile_output="",
                status="service_error",
                runtime_ms=0,
                engine="unavailable",
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                stdout="",
                stderr=f"Time limit exceeded ({timeout_sec}s).",
                compile_output="",
                status="time_limit",
                runtime_ms=timeout_sec * 1000,
                engine="local-sandbox",
            )


async def execute_code(
    language: str, source_code: str, stdin_data: str = ""
) -> ExecutionResult:
    """Execute user source code in Judge0 (if configured), Wandbox, or local sandbox."""
    if language not in WANDBOX_COMPILERS:
        return ExecutionResult(
            stdout="",
            stderr=f"Unsupported language: {language}",
            compile_output="",
            status="service_error",
            runtime_ms=0,
            engine="none",
        )

    if settings.judge0_api_url.strip():
        try:
            return await _execute_via_judge0(language, source_code, stdin_data)
        except Exception:
            pass

    if language in ("python", "java"):
        local_res = _execute_local_fallback(language, source_code, stdin_data)
        if local_res.status != "service_error":
            return local_res

    try:
        return await _execute_via_wandbox(language, source_code, stdin_data)
    except Exception:
        return _execute_local_fallback(language, source_code, stdin_data)


async def evaluate_test_cases(
    language: str,
    source_code: str,
    test_cases: list[dict],
    *,
    include_hidden_io: bool = False,
) -> dict:
    """Run source code across test cases and aggregate accuracy, runtime, and status."""
    results = []
    passed_count = 0
    total_runtime_ms = 0
    overall_status = "accepted"
    error_message = ""
    engine_used = "wandbox"

    for idx, tc in enumerate(test_cases, start=1):
        if idx > 1:
            await asyncio.sleep(0.25)
        stdin_val = tc.get("input", "")
        expected_val = normalize_output(tc.get("expected", ""))
        is_hidden = bool(tc.get("is_hidden", False))

        exec_res = await execute_code(language, source_code, stdin_val)
        engine_used = exec_res.engine
        total_runtime_ms += exec_res.runtime_ms

        actual_norm = normalize_output(exec_res.stdout)
        err_detail = (exec_res.compile_output or exec_res.stderr or "").strip()

        if exec_res.status == "compilation_error":
            overall_status = "compilation_error"
            error_message = err_detail or "Compilation failed."
            results.append(
                {
                    "case_number": idx,
                    "is_hidden": is_hidden,
                    "passed": False,
                    "status": "compilation_error",
                    "runtime_ms": exec_res.runtime_ms,
                    "input": None if (is_hidden and not include_hidden_io) else stdin_val,
                    "expected_output": None if (is_hidden and not include_hidden_io) else expected_val,
                    "actual_output": None if (is_hidden and not include_hidden_io) else actual_norm,
                    "error": error_message,
                }
            )
            # No need to re-compile remaining test cases if compilation failed
            for rem_idx in range(idx + 1, len(test_cases) + 1):
                rem_hidden = bool(test_cases[rem_idx - 1].get("is_hidden", False))
                results.append(
                    {
                        "case_number": rem_idx,
                        "is_hidden": rem_hidden,
                        "passed": False,
                        "status": "compilation_error",
                        "runtime_ms": 0,
                        "input": None,
                        "expected_output": None,
                        "actual_output": None,
                        "error": "Skipped due to compilation error.",
                    }
                )
            break

        if exec_res.status in ("runtime_error", "time_limit", "service_error"):
            passed = False
            case_status = exec_res.status
            if overall_status == "accepted":
                overall_status = exec_res.status
                error_message = err_detail or f"Execution stopped with {exec_res.status}."
        elif actual_norm == expected_val:
            passed = True
            case_status = "passed"
            passed_count += 1
        else:
            passed = False
            case_status = "wrong_answer"
            if overall_status == "accepted":
                overall_status = "wrong_answer"

        results.append(
            {
                "case_number": idx,
                "is_hidden": is_hidden,
                "passed": passed,
                "status": case_status,
                "runtime_ms": exec_res.runtime_ms,
                "input": None if (is_hidden and not include_hidden_io) else stdin_val,
                "expected_output": None if (is_hidden and not include_hidden_io) else expected_val,
                "actual_output": None if (is_hidden and not include_hidden_io) else actual_norm,
                "error": err_detail,
            }
        )

    total = len(test_cases)
    accuracy = round((passed_count / total) * 100.0, 1) if total > 0 else 0.0

    return {
        "status": overall_status,
        "passed_tests": passed_count,
        "total_tests": total,
        "accuracy_percent": accuracy,
        "runtime_ms": total_runtime_ms,
        "error_message": error_message,
        "is_accepted": passed_count == total and total > 0,
        "engine": engine_used,
        "results": results,
    }
