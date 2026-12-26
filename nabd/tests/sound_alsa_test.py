import asyncio
import io
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

import asynctest  # type: ignore
import pytest

from .utils import close_old_async_connections


@pytest.mark.skipif(
    sys.platform != "linux", reason="Alsa is only available on Linux"
)
@pytest.mark.django_db
class TestPlaySound(unittest.TestCase):
    def setUp(self):
        from nabd.nabio import NabIO
        from nabd.sound_alsa import SoundAlsa

        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            if SoundAlsa.sound_configuration()[1] == "sndrpihifiberry":
                model = NabIO.MODEL_2018
            else:
                if SoundAlsa.sound_configuration()[1] == "tagtagtagsound":
                    model = NabIO.MODEL_2019_TAGTAG
                else:
                    raise unittest.SkipTest("No compatible sound card found")
        except RuntimeError as error:
            raise unittest.SkipTest(
                "Runtime error getting sound card %s" % str(error)
            )
        self.sound = SoundAlsa(model)

    def tearDown(self):
        close_old_async_connections()

    def test_mp3(self):
        start_task = self.loop.create_task(
            self.sound.start_playing("choreographies/3notesE5A5C6.mp3")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)

    def test_two_mp3s(self):
        start_task = self.loop.create_task(
            self.sound.start_playing("choreographies/3notesA4G5G5.mp3")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)
        start_task = self.loop.create_task(
            self.sound.start_playing("choreographies/2notesE5E4.mp3")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)

    def test_two_wavs(self):
        start_task = self.loop.create_task(
            self.sound.start_playing("nabmastodond/communion.wav")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)
        start_task = self.loop.create_task(
            self.sound.start_playing("nabmastodond/communion.wav")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)

    def test_wav(self):
        start_task = self.loop.create_task(
            self.sound.start_playing("nabmastodond/communion.wav")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)

    def test_stream_mp3(self):
        start_task = self.loop.create_task(
            self.sound.start_playing(
                "https://github.com/nabaztag2018/pynab/raw/master/nabd/"
                "sounds/choreographies/3notesE5A5C6.mp3"
            )
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)


@pytest.mark.skipif(
    sys.platform != "linux", reason="Alsa is only available on Linux"
)
@pytest.mark.django_db
class TestWaitUntilComplete(asynctest.TestCase):
    def setUp(self):
        from nabd.nabio import NabIO
        from nabd.sound_alsa import SoundAlsa

        # Workaround for asynctest bug?
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "yes"

        try:
            if SoundAlsa.sound_configuration()[1] == "sndrpihifiberry":
                model = NabIO.MODEL_2018
            else:
                if SoundAlsa.sound_configuration()[1] == "tagtagtagsound":
                    model = NabIO.MODEL_2019_TAGTAG
                else:
                    raise unittest.SkipTest("No compatible sound card found")
        except RuntimeError as error:
            raise unittest.SkipTest(
                "Runtime error getting sound card %s" % str(error)
            )
        self.sound = SoundAlsa(model)

    async def test_wait_until_done(self):
        before = time.time()
        await self.sound.start_playing("fr_FR/asr/failed/5.mp3")
        await self.sound.wait_until_done()
        after = time.time()
        self.assertGreater(after - before, 3.0)

    async def test_wait_until_done_with_event_not_set(self):
        before = time.time()
        await self.sound.start_playing("fr_FR/asr/failed/5.mp3")
        event = asyncio.Event()
        await self.sound.wait_until_done(event)
        after = time.time()
        self.assertGreater(after - before, 3.0)

    async def test_wait_until_done_with_event_set(self):
        before = time.time()
        await self.sound.start_playing("fr_FR/asr/failed/5.mp3")
        event = asyncio.Event()
        self.loop.call_later(1.5, lambda: event.set())
        await self.sound.wait_until_done(event)
        after = time.time()
        self.assertLess(after - before, 3.0)


@pytest.mark.skipif(
    sys.platform != "linux", reason="Alsa is only available on Linux"
)
@pytest.mark.django_db
class TestRecord(unittest.TestCase):
    def setUp(self):
        from nabd.nabio import NabIO
        from nabd.sound_alsa import SoundAlsa

        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            if SoundAlsa.sound_configuration()[1] != "tagtagtagsound":
                raise unittest.SkipTest(
                    "Test should be run on a 2019 card only"
                )
        except RuntimeError as error:
            raise unittest.SkipTest(
                "Runtime error getting sound card %s" % str(error)
            )
        self.sound = SoundAlsa(NabIO.MODEL_2019_TAGTAG)
        self.recorded_raw = open("test_recording.raw", "wb")

    def tearDown(self):
        self.recorded_raw.close()
        close_old_async_connections()

    def test_recording_playback(self):
        start_task = self.loop.create_task(
            self.sound.start_playing("asr/listen.mp3")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)
        start_task = self.loop.create_task(
            self.sound.start_recording(self.record_cb)
        )
        self.loop.run_until_complete(start_task)
        time.sleep(5)
        stop_task = self.loop.create_task(self.sound.stop_recording())
        self.loop.run_until_complete(stop_task)
        start_task = self.loop.create_task(
            self.sound.start_playing("asr/acquired.mp3")
        )
        self.loop.run_until_complete(start_task)
        wait_task = self.loop.create_task(self.sound.wait_until_done())
        self.loop.run_until_complete(wait_task)

    def record_cb(self, data, finalize):
        self.recorded_raw.write(data)


@pytest.mark.skipif(
    sys.platform != "linux", reason="Alsa is only available on Linux"
)
class TestStreamMP3Format(unittest.TestCase):
    """
    Test MP3 streaming with a fake ALSA device (no sound card required).
    """

    MP3 = Path(__file__).parents[1] / "sounds/choreographies/3notesE5A5C6.mp3"

    def stream(self, data):
        """
        Stream data and return the fake device.
        """
        from nabd.sound_alsa import SoundAlsa

        sound = SoundAlsa.__new__(SoundAlsa)
        sound.currently_playing = True
        device = mock.Mock()
        with mock.patch(
            "nabd.sound_alsa.urlopen", return_value=io.BytesIO(data)
        ):
            sound._stream_mp3(device, "http://localhost/test.mp3")
        return device

    @staticmethod
    def id3_tag(size):
        """
        Return an ID3v2.4 tag with size bytes of padding.
        """
        syncsafe = bytes((size >> shift) & 0x7F for shift in (21, 14, 7, 0))
        return b"ID3\x04\x00\x00" + syncsafe + bytes(size)

    def test_id3_tag_larger_than_first_chunk(self):
        mp3 = self.MP3.read_bytes()
        expected = self.stream(mp3)
        self.assertTrue(expected.write.called)
        for size in (5800, 100000):
            with self.subTest(size=size):
                device = self.stream(self.id3_tag(size) + mp3)
                self.assertEqual(device.mock_calls, expected.mock_calls)

    def test_no_audio(self):
        for data in (b"", self.id3_tag(5800)):
            with self.subTest(length=len(data)):
                with self.assertRaises(EOFError):
                    self.stream(data)
