"""Run the local TinyRegressor or CNN fixture with pinned Docker images and attached verification evidence."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
PORTS = {"sn": (8000, "/health"), "sl-a": (9000, "/v1/ml/session"),
         "sl-b": (9000, "/v1/ml/session")}
PEERS = ("sl-a", "sl-b")


class Smoke:
    """Manage one isolated Compose smoke run, recording commands, logs, and cleanup evidence."""
    def __init__(self, args):
        self.args = args
        self.output = args.output.resolve()
        self.output.mkdir(parents=True)
        self.logs = self.output / "logs"
        self.logs.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("COMPOSE_")}
        self.env.update(PYTHONUTF8="1", TF_CPP_MIN_LOG_LEVEL="2", CUDA_VISIBLE_DEVICES="-1",
                        TF_NUM_INTRAOP_THREADS="1", TF_NUM_INTEROP_THREADS="1", OMP_NUM_THREADS="1",
                        TF_ENABLE_ONEDNN_OPTS="0")
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dt%H%M%Sz")
        self.run_id = f"{stamp}-{uuid4().hex[:8]}"
        self.project = f"openswarm-smoke-{self.run_id}"
        self.pins = {}

    def write(self, name, value):
        path = self.output / name
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        return path

    def run(self, label, argv, *, cwd=ROOT, timeout=90, check=True):
        """Run one fixture command and record its output and exit status under the run directory."""
        argv = [str(arg) for arg in argv]
        started = time.monotonic()
        try:
            result = subprocess.run(argv, cwd=cwd, env=self.env, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            for suffix, data in (("stdout", exc.stdout), ("stderr", exc.stderr)):
                if isinstance(data, str):
                    data = data.encode("utf-8", errors="replace")
                (self.logs / f"{label}.{suffix}").write_bytes(data or b"")
            self.write(f"logs/{label}.json", {"command": argv, "cwd": str(cwd), "exit_code": None,
                                              "timeout_seconds": timeout})
            raise RuntimeError(f"{label} timed out; see {self.logs}") from exc
        (self.logs / f"{label}.stdout").write_text(result.stdout, encoding="utf-8")
        (self.logs / f"{label}.stderr").write_text(result.stderr, encoding="utf-8")
        self.write(f"logs/{label}.json", {"command": argv, "cwd": str(cwd), "exit_code": result.returncode,
                                          "elapsed_seconds": round(time.monotonic()-started, 3)})
        if check and result.returncode:
            raise RuntimeError(f"{label} exited {result.returncode}; see {self.logs}")
        return result

    def docker(self, label, *args, **kwargs):
        return self.run(label, ["docker", *args], **kwargs)

    def compose(self, label, *args, **kwargs):
        return self.docker(label, *self.compose_args, *args, **kwargs)

    def preflight(self):
        """Check Docker, the output location, and the exact images needed by the selected fixture."""
        context = self.docker("context", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}").stdout.strip()
        endpoint = self.env.get("DOCKER_HOST") or context
        if not all(value.startswith(("unix://", "npipe:////./pipe/")) for value in (context, endpoint)):
            raise RuntimeError("Select a local Docker context with a Unix socket or Windows named pipe")
        if self.docker("engine", "info", "--format", "{{.OSType}}").stdout.strip() != "linux":
            raise RuntimeError("A local Linux Docker Engine is required")
        self.docker("compose-version", "compose", "version")
        available = shutil.disk_usage(self.output).free
        self.write("preflight.json", {"output_free_bytes": available, "project": self.project})
        if self.args.nids_root and available < 1536 * 1048576:
            raise RuntimeError("The CNN fixture needs at least 1536 MiB free at --output; choose another disk")
        for resource in ("container", "volume", "network"):
            options = ["--all"] if resource == "container" else []
            existing = self.docker(f"fresh-{resource}", resource, "ls", *options, "-q", "--filter",
                                   f"label=com.docker.compose.project={self.project}").stdout.strip()
            if existing:
                raise RuntimeError(f"Project already owns {resource} resources; use a fresh output")
        manifest = json.loads((ROOT / "config/image-manifest.json").read_text(encoding="utf-8"))["images"]
        by_role = {row["image"].split("/independent-", 1)[1].split(":", 1)[0]: row for row in manifest}
        if self.args.nids_root:
            by_role["sl"] = json.loads((ROOT / "config/cnn-sl-image.json").read_text(encoding="utf-8"))
        for role, pin in by_role.items():
            image = pin["image"].split("@", 1)[0].split(":", 1)[0] + "@" + pin["platform_manifest_digest"]
            observed = self.docker(f"image-{role}", "image", "inspect", image, check=False)
            if observed.returncode and self.args.pull_missing:
                self.docker(f"pull-{role}", "pull", "--platform", "linux/arm64", image, timeout=900)
                observed = self.docker(f"image-{role}-after-pull", "image", "inspect", image)
            if observed.returncode:
                raise RuntimeError(f"Pinned image missing for {role}; supply it or use --pull-missing")
            image_data = json.loads(observed.stdout)[0]
            known = set(image_data.get("RepoDigests") or [])
            if (image_data["Architecture"] != "arm64" or image_data["Os"] != "linux"
                    or not any(ref.endswith("@" + pin["platform_manifest_digest"]) for ref in known)
                    or image_data["Id"] not in (pin["platform_manifest_digest"], pin["config_digest"])):
                raise RuntimeError(f"Pinned image identity mismatch for {role}")
            self.pins[role] = image

    def standalone_config(self):
        """Prepare the single-host TinyRegressor fixture configuration."""
        env_file = self.output / "job.env"
        env_file.write_text((ROOT / ".env.example").read_text(encoding="utf-8")
                            .replace("RUN_ID=\n", f"RUN_ID={self.run_id}\n")
                            .replace("EXCLUSIVE_OWNER_ACK=\n", "EXCLUSIVE_OWNER_ACK=true\n"), encoding="utf-8")
        services = json.loads((ROOT / "compose.yaml").read_text(encoding="utf-8"))["services"]
        overlay = self.write("pins.json", {"services": {
            name: {"image": self.pins[spec["image"].split("/independent-", 1)[1].split(":", 1)[0]]}
            for name, spec in services.items()
        }})
        self.compose_args = ["compose", "--project-directory", ROOT, "--env-file", env_file,
                             "-p", self.project, "-f", ROOT / "compose.yaml", "-f", overlay]

    def cnn_config(self):
        """Create the synthetic NIDS dataset and matching CNN bootstrap and Compose inputs."""
        nids = self.args.nids_root.resolve()
        source = self.output / "nids"
        for part in ("src", "scripts", "examples", "tests"):
            shutil.copytree(nids / part, source / part, ignore=shutil.ignore_patterns("__pycache__"))
        self.nids = source
        self.runs = source / "artifacts/runs"
        self.runs.mkdir(parents=True)
        self.run("fixture", [sys.executable, "-B", "examples/create_loopback_fixture.py",
                            "--run-name", "smoke-input"], cwd=source, timeout=180)
        dataset = self.runs / "smoke-input/artifacts/runs/dataset"
        job = self.runs / "bootstrap"
        urls = dict(sn="http://sn:8000", controller="http://controller:9200")
        urls.update({peer: f"http://{peer}:9000" for peer in PEERS})
        self.run("bootstrap", [sys.executable, "-B", "scripts/run_swarm.py", "bootstrap", "--output", job,
                              "--dataset", dataset, *(arg for role, url in urls.items()
                                                     for arg in (f"--{role}-url", url))],
                 cwd=source, timeout=180)
        config = json.loads((job / "job.json").read_text(encoding="utf-8"))
        # These bounded deadlines apply solely to the synthetic smoke under emulation.
        config.update(startup_timeout=300.0, round_timeout=300.0, request_timeout=5.0)
        (job / "job.json").write_text(json.dumps(config), encoding="utf-8")
        self.write("bootstrap.json", {"job_id": config["job_id"], "sample_counts": config["samples"],
                                     "initial_sha256": config["initial_sha256"]})
        services = cnn_services(self.pins, source, job, dataset, self.runs)
        compose = self.write("compose.json", {"services": services, "networks": {"lab": {"internal": True}}})
        empty_env = self.output / "job.env"
        empty_env.touch()
        self.compose_args = ["compose", "--project-directory", self.output, "--env-file", empty_env,
                             "-p", self.project, "-f", compose]

    def verify_config(self):
        """Render the fixture Compose model and check it before any service starts."""
        config = json.loads(self.compose("compose-config", "--profile", "tools", "config", "--format", "json").stdout)
        if any(spec.get("ports") or spec["image"] not in self.pins.values()
               for spec in config["services"].values()):
            raise RuntimeError("Smoke profile must use only pinned images and unpublished ports")
        if not config["networks"] or not all(net.get("internal") for net in config["networks"].values()):
            raise RuntimeError("Smoke profile requires an internal Docker network")

    def wait_for_exit(self, roles):
        """Wait for the required containers to exit successfully within the fixture deadline."""
        deadline = time.monotonic() + 950
        while time.monotonic() < deadline:
            raw = self.compose("services-state", "ps", "--all", "--format", "json").stdout
            try:
                states = json.loads(raw)
                states = states if isinstance(states, list) else [states]
            except ValueError:
                states = [json.loads(line) for line in raw.splitlines() if line.strip()]
            for state in states:
                if state["State"] == "exited" and (state["ExitCode"] != 0 or state["Service"] in PORTS):
                    raise RuntimeError(f"{state['Service']} exited early with code {state['ExitCode']}")
            by_role = {state["Service"]: state["State"] for state in states}
            if all(by_role.get(role) == "exited" for role in roles):
                return
            time.sleep(3)
        raise RuntimeError("Timed out waiting for controller and clients")

    def execute(self):
        """Run the configured smoke fixture and collect controller, client, and replay evidence."""
        up = ["up", "--detach", "--no-build", "--pull", "never", "--no-recreate"]
        if self.args.nids_root:
            self.compose("start-services", *up, "controller", timeout=240)
            ready = self.runs / "controller/run/ready.json"
            timeout = time.monotonic() + 90
            while not ready.is_file():
                if time.monotonic() >= timeout:
                    raise RuntimeError("Controller did not publish readiness")
                time.sleep(1)
            self.compose("start-clients", *up, "client-a", "client-b", timeout=150)
            self.wait_for_exit(("controller", "client-a", "client-b"))
            self.run("fedavg", [sys.executable, "-B", "scripts/run_swarm.py", "verify",
                                "--controller", self.runs / "controller/run",
                                "--client-a", self.runs / "client-a/run",
                                "--client-b", self.runs / "client-b/run"], cwd=self.nids, timeout=180)
        else:
            self.compose("start", *up, timeout=240)
            self.wait_for_exit(("round-controller", "client-a", "client-b"))
            for verifier in ("verify", "verify-fedavg"):
                self.compose(verifier, "--profile", "tools", "run", "--rm", "--no-deps",
                             "--pull", "never", verifier, timeout=240)

    def cleanup(self):
        """Record deployment logs and stop the resources owned by this fixture project."""
        try:
            self.compose("service-logs", "--profile", "tools", "logs", "--no-color", check=False)
        finally:
            self.compose("stop", "--profile", "tools", "stop", "--timeout", "10")
            running = self.docker("running-after", "ps", "--filter",
                                  f"label=com.docker.compose.project={self.project}", "-q")
            if running.stdout.strip():
                raise RuntimeError("A smoke container is still running; inspect the project logs")


def bind(source, target, read_only=True):
    return {"type": "bind", "source": str(source).replace("$", "$$"), "target": target,
            "read_only": read_only, "bind": {"create_host_path": False}}


def cnn_services(pins, source, job, dataset, runs):
    """Describe local CNN services with explicit readiness dependencies and filesystem mounts."""
    def role(image, entry, command, mounts, prerequisites=()):
        result = dict(image=pins[image], platform="linux/arm64", user="65532:65532", init=True,
                      read_only=True, cap_drop=["ALL"], security_opt=["no-new-privileges:true"],
                      tmpfs=["/tmp:rw,nosuid,nodev,size=256m,uid=65532,gid=65532"], networks=["lab"],
                      entrypoint=entry, command=command, volumes=mounts,
                      mem_limit="2g" if image == "user-tf" else "512m",
                      environment=dict(PYTHONPATH="/app:/opt/nids/src", HOME="/tmp", PYTHONUNBUFFERED="1",
                                       TF_NUM_INTRAOP_THREADS="1", TF_NUM_INTEROP_THREADS="1", OMP_NUM_THREADS="1",
                                       CUDA_VISIBLE_DEVICES="-1", TF_ENABLE_ONEDNN_OPTS="0"))
        if prerequisites:
            result["depends_on"] = {key: {"condition": "service_healthy"} for key in prerequisites}
        return result

    services = {"sn": role("sn", ["python", "-B", "-m", "sn_mvp"],
                           ["--host", "0.0.0.0", "--port", "8000", "--peer-ttl", "180"], [])}
    mounts = [bind(source / "src", "/opt/nids/src"), bind(source / "scripts", "/opt/nids/scripts"), bind(job, "/job")]
    entry = ["python", "-B", "/opt/nids/scripts/run_swarm.py"]
    config = ["--config", "/job/job.json", "--execute-approved"]
    for peer in PEERS:
        services[peer] = role("sl", entry, ["sl", *config, "--peer-id", peer,
                                           "--bind", "0.0.0.0", "--port", "9000"], mounts, ("sn",))
    for name, (port, path) in PORTS.items():
        probe = f"import urllib.request; urllib.request.urlopen('http://127.0.0.1:{port}{path}',timeout=4)"
        services[name]["healthcheck"] = dict(test=["CMD", "python", "-c", probe],
                                            interval="5s", timeout="8s", start_period="45s", retries=24)
    for name in ("controller", "client-a", "client-b"):
        destination = "/opt/nids/artifacts/runs/evidence"
        (runs / name).mkdir()
        evidence = [*mounts, bind(runs / name, destination, False)]
        artifact = ["--output", destination + "/run"]
        if name == "controller":
            services[name] = role("swop", entry, ["controller", *config, *artifact, "--bind", "0.0.0.0",
                                                  "--port", "9200"], evidence, tuple(PORTS))
        else:
            services[name] = role("user-tf", entry, ["client", *config, *artifact, "--peer-id", "sl-" + name[-1],
                                                    "--dataset", "/fixture"],
                                  [*evidence, bind(dataset, "/fixture")], tuple(PORTS))
    return services


def main():
    """Select the fixture, run its configured services, and record the final result and cleanup."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Fresh run directory")
    parser.add_argument("--nids-root", type=Path, help="NIDS checkout; omit for TinyRegressor")
    parser.add_argument("--pull-missing", action="store_true", help="Pull missing images by digest")
    args = parser.parse_args()
    try:
        smoke = Smoke(args)
        smoke.preflight()
        if args.nids_root:
            smoke.cnn_config()
        else:
            smoke.standalone_config()
        smoke.verify_config()
        try:
            smoke.execute()
        finally:
            smoke.cleanup()
        smoke.write("result.json", {"status": "PASS", "project": smoke.project,
                                    "profile": "cnn" if args.nids_root else "tiny-regressor",
                                    "rounds": 2, "running_containers_after": 0})
        print(f"PASS: {smoke.output / 'result.json'}")
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

