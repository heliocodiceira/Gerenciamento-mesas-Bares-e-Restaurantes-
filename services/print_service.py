
import os, platform, subprocess
def print_file(path:str):
    if platform.system() == "Windows":
        try:
            os.startfile(path)
        except Exception:
            os.system(f'start "" "{path}"')
    else:
        try:
            subprocess.Popen(["xdg-open", path])
        except Exception:
            pass
    return True
