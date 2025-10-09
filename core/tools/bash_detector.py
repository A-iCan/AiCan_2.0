
def detect_bash_intrusion(task):
    forbidden = ["bash", "/bin/bash", "sh", "osascript", "do shell script"]
    for field in ["shell_command", "command", "exec", "script", "cmd", "execution_command"]:
        if field in task:
            val = str(task[field])
            for f in forbidden:
                if f in val:
                    return True, f"{field} contains forbidden '{f}'"
    entry = task.get("entry", "")
    for f in forbidden:
        if f in str(entry):
            return True, f"entry contains forbidden '{f}'"
    return False, None
