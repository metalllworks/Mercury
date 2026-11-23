"""Other systems on this PC (Windows and the rest) from the firmware's start-up list, and starting one of them once."""
import re, subprocess

def others():
    """[(entry number, name)] for systems on a drive other than Mercury."""
    try: out = subprocess.run(["efibootmgr", "-v"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired): return []
    res = []
    for ln in out.splitlines():
        m = re.match(r"Boot([0-9A-Fa-f]{4})\*?\s+(.+?)\t(.*)", ln) or re.match(r"Boot([0-9A-Fa-f]{4})\*?\s+(.+?)\s+(HD\(.*)", ln)
        if not m or "HD(" not in m.group(3) or re.search(r"(?i)mercury|merloader", ln): continue
        name = m.group(2).strip()
        if re.search(r"(?i)windows", name) or re.search(r"(?i)\\EFI\\Microsoft\\", m.group(3)): name = "Windows"
        res.append((m.group(1).upper(), name))
    return res

def restart_into(num):
    """Sets the one-time start-up entry, then restarts with Mercury's shutdown screen. Returns an error message or None."""
    r = subprocess.run(["sudo", "-n", "/usr/lib/mercury/boot-other", num], capture_output=True, text=True)
    if r.returncode: return (r.stderr or r.stdout).strip() or "The start-up entry couldn't be set."
    subprocess.Popen(["/usr/lib/mercury/power", "reboot"]); return None

if __name__ == "__main__":
    for n, name in others(): print(n, name)
