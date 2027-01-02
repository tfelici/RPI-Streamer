"""
Run once by install_rpi_streamer.sh, right after an update is downloaded.

Use this for anything an existing streamer needs changed: the rest of that update is still done by
the previous version of the installer.
"""

import glob
import json
import os
import subprocess

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def remove_saved_hardware_id():
    """Earlier versions wrote the hardware ID, which works as a password for uploads, to the SD card"""
    path = os.path.join(HOME, 'device-info.json')
    if os.path.isfile(path):
        with open(path) as f:
            info = json.load(f)
        if info.pop('hardwareid', None):
            with open(path, 'w') as f:
                json.dump(info, f, indent=4)

    # Logs of earlier versions that nothing writes to any more
    old_logs = glob.glob('/var/log/gps_startup_manager.log*') + glob.glob('/var/log/heartbeat_daemon.log*')
    if os.path.isfile('/etc/systemd/journald.conf.d/99-volatile.conf'):  # The system log is only kept in RAM
        old_logs += glob.glob('/var/log/journal/*')
    if old_logs:
        subprocess.run(['sudo', 'rm', '-rf', *old_logs], check=True)


if __name__ == '__main__':
    remove_saved_hardware_id()
    print("Removed saved copies of the hardware ID")
