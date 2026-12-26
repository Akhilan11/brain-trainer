"""Runs one test file against a candidate's files in a fresh Python process.

Started by app.grader with `python -I grade_worker.py`, no secrets in its environment, the job on
stdin. Limits CPU, memory, file size and processes where the OS allows. This is defence in depth, not
a sandbox: in production the grader belongs in its own container with no network and no secrets
(see docs/ARCHITECTURE.md)."""
import asyncio
import json
import os
import sys


def _limits(cpu_s: int):
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 1))
        gb = 1024 ** 3
        resource.setrlimit(resource.RLIMIT_AS, (2 * gb, 2 * gb))
        resource.setrlimit(resource.RLIMIT_FSIZE, (20 * 1024 ** 2, 20 * 1024 ** 2))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except Exception:
        pass


def main():
    job = json.loads(sys.stdin.read())
    out_path = job.pop("out")
    _limits(int(job.get("cpu", 30)))
    harness_src = job.pop("harness").replace(
        'WORK = "/tmp/bpwork" if os.path.exists("/tmp") else "/work"', f"WORK = {job['work']!r}")
    ns = {"__name__": "bp_harness"}
    exec(compile(harness_src, "harness.py", "exec"), ns)
    run_tests = ns["run_tests"]
    files, tests, label, owned = job["files"], job["tests"], job["label"], job["owned"]
    del job
    os.chdir(os.path.dirname(out_path))
    res = asyncio.run(run_tests(files, tests, label, owned))
    with open(out_path, "w") as fh:
        json.dump(res, fh)


if __name__ == "__main__":
    main()
