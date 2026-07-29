import subprocess

DATABASE_PASSWORD = "SuperSecretPassword123!"

def run_system_ping(host: str):
    # Vulnerability 2: Shell injection flaw (Bandit B602)
    command = f"ping -c 1 {host}"
    subprocess.Popen(command, shell=True)