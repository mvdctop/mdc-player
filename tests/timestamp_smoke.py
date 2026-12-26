import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from mdc_player.probe import copy_command, probe_playback


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
class PlayerTimestampTests(unittest.TestCase):
    def test_decode_order_timestamps(self):
        filters = subprocess.check_output(['ffmpeg', '-hide_banner', '-bsfs']).split()
        if not {b'setts', b'dts2pts'}.issubset(filters):
            self.skipTest('requires setts and dts2pts')
        codecs = subprocess.check_output(['ffmpeg', '-hide_banner', '-h', 'bsf=dts2pts']).split()
        encoders = subprocess.check_output(['ffmpeg', '-hide_banner', '-encoders']).split()
        for codec, encoder in [('h264', 'libx264'), ('hevc', 'libx265')]:
            with self.subTest(codec=codec), tempfile.TemporaryDirectory() as folder:
                if codec.encode() not in codecs or encoder.encode() not in encoders:
                    self.skipTest(f'requires {encoder} and dts2pts support for {codec}')
                src = Path(folder, 'base.mp4')
                ffmpeg = ['ffmpeg', '-v', 'error', '-nostdin']
                params = 'bframes=3:b-adapt=0:b-pyramid=0'
                if codec == 'hevc':
                    params += ':pools=2:log-level=error'
                subprocess.check_call([*ffmpeg, '-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=25',
                                       '-f', 'lavfi', '-i', 'sine', '-t', '4', '-c:a', 'aac',
                                       '-c:v', encoder, f'-{encoder[3:]}-params', params, src])
                for ext in ('mp4', 'mkv', 'ts', 'm2ts'):
                    with self.subTest(ext=ext):
                        normal = Path(folder, 'normal.' + ext)
                        broken = Path(folder, 'broken.' + ext)
                        remux = [*ffmpeg, '-i', src, '-c', 'copy']
                        subprocess.check_call([*remux, normal])
                        self.assertFalse(probe_playback(normal).get('repair_pts'))
                        subprocess.check_call([*remux, '-bsf:v', 'setts=pts=DTS', broken])
                        info = probe_playback(broken)
                        self.assertTrue(info['repair_pts'])
                        self.check_output(copy_command(broken, info, info['audio'][0]['index'], 0))

    def check_output(self, command):
        data = subprocess.check_output(command)
        decoded = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                                           'frame=media_type,pts_time', '-of', 'json', '-'], input=data)
        frames = json.loads(decoded)['frames']
        video, audio = ([float(f['pts_time']) for f in frames if f['media_type'] == kind]
                        for kind in ('video', 'audio'))
        self.assertEqual(len(video), 100)
        self.assertEqual(video, sorted(set(video)))
        for index in (0, -1):
            self.assertAlmostEqual(video[index], audio[index], delta=0.1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
