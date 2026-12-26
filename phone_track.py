"""
Records the track of a flight controlled from the mobile app.

The app sends its GPS points to /phone-track while the streamer records video. They are written to
the same .tsv format as gps_tracker.py, so the Streamer Viewer pairs them with the video.
"""
import fcntl
import json
import math
import os
import re
import time

from utils import TRACK_COLUMNS, format_track_point, get_tracks_dir, load_settings, track_file_header

STATE_DIR = '/tmp'


def _clean_point(point):
    """Return (timestamp, location) with numeric values, or None if the point is unusable"""
    def number(value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            return None
        return value if math.isfinite(value) else None

    if not isinstance(point, dict) or not isinstance(point.get('location'), dict):
        return None
    timestamp = number(point.get('timestamp'))
    location = {name: number(point['location'].get(name)) for name in TRACK_COLUMNS}
    if timestamp is None or location['latitude'] is None or location['longitude'] is None:
        return None
    return int(timestamp), location


def record_points(track_id, phone_time, coordinates):
    """
    Append the phone's points to the track file. Safe to call again with points already recorded:
    the app resends a batch when it didn't get the reply.

    Raises ValueError if the request is invalid. Returns the number of points written.
    """
    if not re.fullmatch(r'\d{1,20}', str(track_id)):
        raise ValueError('Invalid track_id')
    if not math.isfinite(phone_time):
        raise ValueError('Invalid phone_time')
    if not isinstance(coordinates, list):
        raise ValueError('Invalid coordinates')

    state_file = os.path.join(STATE_DIR, f'phone-track-{track_id}.json')
    # The web app runs several worker processes
    with open(os.path.join(STATE_DIR, 'phone-track.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)

        try:
            with open(state_file) as f:
                state = json.load(f)
        except (OSError, ValueError):
            # Video files are named by this device's clock, which can be wrong without internet.
            # Track times are converted to it so that the viewer can line the two up. The offset is
            # kept for the whole track so that its times never jump.
            state = {'path': None, 'last_timestamp': None, 'clock_offset': round(time.time() - phone_time)}

        points = []
        last_timestamp = state['last_timestamp']
        for point in filter(None, map(_clean_point, coordinates)):
            if last_timestamp is None or point[0] > last_timestamp:
                points.append(point)
                last_timestamp = point[0]
        if not points:
            return 0

        # Also looked up again if the file has gone, i.e. the USB stick was removed
        if not state['path'] or not os.path.exists(state['path']):
            state['path'] = os.path.join(get_tracks_dir()[0], f'{track_id}.tsv')

        # Binary mode, to be able to look at the last byte of an existing file
        with open(state['path'], 'ab+') as f:
            size = f.seek(0, os.SEEK_END)
            if size == 0:
                settings = load_settings()
                f.write(track_file_header(track_id, settings.get('username', ''),
                                          settings.get('domain', ''), 'Mobile app').encode())
            else:
                # Power loss can leave a half-written last line
                f.seek(size - 1)
                if f.read(1) != b'\n':
                    f.write(b'\n')
            for timestamp, location in points:
                f.write(format_track_point(timestamp + state['clock_offset'], location).encode())
            f.flush()
            # The streamer is often switched off with the aircraft, without a shutdown
            os.fsync(f.fileno())

        state['last_timestamp'] = last_timestamp
        with open(state_file + '.tmp', 'w') as f:
            json.dump(state, f)
        os.replace(state_file + '.tmp', state_file)
        return len(points)
