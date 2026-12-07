#!/usr/bin/env python3

import os
import subprocess
import tempfile

import rclpy
from rclpy.node import Node
from aisd_msgs.srv import Speak
from gtts import gTTS


class SpeakService(Node):
    def __init__(self):
        super().__init__('speak')
        self.service = self.create_service(
            Speak, 'speak', self.speak_callback
        )
        self.get_logger().info('Speak service is ready.')

    def speak_callback(self, request, response):
        self.get_logger().info(f'Speaking: {request.words}')

        audio_path = None

        try:
            with tempfile.NamedTemporaryFile(
                suffix='.mp3', delete=False
            ) as audio_file:
                audio_path = audio_file.name

            tts = gTTS(text=request.words, lang='en')
            tts.save(audio_path)

            wav_path = audio_path + '.wav'

            try:
                subprocess.run(
                    ['ffmpeg', '-loglevel', 'error', '-y',
                     '-i', audio_path, wav_path],
                    check=True
                )

                subprocess.run(
                    ['aplay', '-D', 'plughw:1,0', wav_path],
                    check=True
                )
            finally:
                if os.path.exists(wav_path):
                    os.remove(wav_path)

            response.response = 'Speech completed successfully.'

        except Exception as error:
            self.get_logger().error(str(error))
            response.response = f'Speech failed: {error}'

        finally:
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)

        return response


def main(args=None):
    rclpy.init(args=args)
    node = SpeakService()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
