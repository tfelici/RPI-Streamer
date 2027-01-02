"""
The websites that recordings can be synced to.

Recordings are stored as <site name>/<stream key>/<timestamp>.mp4. The hardware ID and recordings are
only ever sent to the sites listed here, whatever the folders on a USB drive are called.

To add a site, add it here, in sites.py of Streamer Viewer, in utils.php of Streamer Admin (SITES)
and in the website code (TOM_SITES).
"""

import os

# Site name used in stream addresses and folders -> domain
SITES = {
    'gyropilots': 'gyropilots.org',
    'gapilots': 'gapilots.org',
}


def api_url(site, command):
    """Address of a command on one of the sites"""
    return f'https://{SITES[site]}/ajaxservices.php?command={command}'


def recording_owner(file_path, root):
    """
    The site name and stream key a recording belongs to, from its place under the recordings
    folder. Raises ValueError if it is not a recording of a known site.
    """
    parts = os.path.relpath(os.path.realpath(file_path), os.path.realpath(root)).replace('\\', '/').split('/')
    if len(parts) != 3 or '..' in parts:
        raise ValueError('Not a recording file')
    site, rtmpkey, _ = parts
    if site not in SITES:
        raise ValueError(f'Unknown site: {site}')
    return site, rtmpkey
