#!/usr/bin/env python3

import os
import subprocess
import tempfile

import rclpy
from rclpy.node import Node
from aisd_msgs.srv import Speak
from gtts import gTTS


# ROS 2 service node that converts received text into spoken audio.
class SpeakService(Node):
    def __init__(self):
        super().__init__('speak')
        # Create the /speak service using our custom Speak interface.
        # Each service request is handled by speak_callback().
        self.service = self.create_service(
            Speak, 'speak', self.speak_callback
        )
        self.get_logger().info('Speak service is ready.')

    # Process the text received in request.words and return the result.
    def speak_callback(self, request, response):
        self.get_logger().info(f'Speaking: {request.words}')

        audio_path = None

        try:
            # Create a temporary MP3 file for the generated speech.
            with tempfile.NamedTemporaryFile(
                suffix='.mp3', delete=False
            ) as audio_file:
                audio_path = audio_file.name

            # Use Google's text-to-speech service to generate English audio.
            tts = gTTS(text=request.words, lang='en')
            tts.save(audio_path)

            # Prepare a WAV filename for playback through ALSA.
            wav_path = audio_path + '.wav'

            try:
                # Convert MP3 to WAV using FFmpeg.
                subprocess.run(
                    ['ffmpeg', '-loglevel', 'error', '-y',
                     '-i', audio_path, wav_path],
                    check=True
                )

                # Play the WAV file using the laptop's ALSA speaker device.
                subprocess.run(
                    ['aplay', '-D', 'plughw:1,0', wav_path],
                    check=True
                )
            finally:
                # Delete the temporary WAV file after playback.
                if os.path.exists(wav_path):
                    os.remove(wav_path)

            # Return a success message to the ROS 2 service client.
            response.response = 'Speech completed successfully.'

        # Report errors instead of crashing the service node.
        except Exception as error:
            self.get_logger().error(str(error))
            response.response = f'Speech failed: {error}'

        finally:
            # Always remove the temporary MP3 file.
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)

        return response


# Initialize ROS 2, run the service until interrupted, and clean up.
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
