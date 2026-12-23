import json, os, platform, subprocess
from importlib.metadata import version
from config import RESULTS
from db import neo_versions, pg_version


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


def hardware():
    if platform.system() == "Windows":
        q = (
            "$c = @(Get-CimInstance Win32_Processor)[0]; $m = Get-CimInstance Win32_ComputerSystem; "
            "@{cpu = $c.Name.Trim(); cores = $c.NumberOfCores; ram = $m.TotalPhysicalMemory} | ConvertTo-Json"
        )
        res = json.loads(run(["powershell", "-NoProfile", "-Command", q]))
        return res["cpu"], res["cores"], res["ram"]
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    return platform.processor(), None, ram


def main():
    cpu, cores, ram = hardware()
    neo, edition, gds = neo_versions()
    docker = json.loads(run(["docker", "info", "--format", "{{json .}}"]))
    env = {
        "os": platform.platform(),
        "cpu_model": cpu,
        "physical_cores": cores,
        "logical_cores": os.cpu_count(),
        "ram_gb": round(ram / 1024**3, 1),
        "python": platform.python_version(),
        "docker": docker["ServerVersion"],
        "docker_cpus": docker["NCPU"],
        "docker_ram_gb": round(docker["MemTotal"] / 1024**3, 1),
        "neo4j": neo,
        "neo4j_edition": edition,
        "gds": gds,
        "postgresql": pg_version(),
        "neo4j_driver": version("neo4j"),
        "psycopg": version("psycopg"),
    }
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / "env.json"
    path.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    print(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
