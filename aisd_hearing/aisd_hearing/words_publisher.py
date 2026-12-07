#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

import wave
import struct

import sys
import glob
import os

import whisper

# ROS 2 node that converts recorded audio into text using Whisper.
class WordsPublisher(Node):
    def __init__(self):
        super().__init__('words_publisher')
        # Publish recognized speech as String messages on /words.
        self.publisher_ = self.create_publisher(String, 'words', 10)
        # Subscribe to /recording to receive the WAV file path
        # published by recording_publisher.
        self.subscription = self.create_subscription(
            String,
            'recording',
            self.listener_callback,
            10)
        self.subscription  # prevent unused variable warning

        # Load Whisper's base model once when the node starts.
        # Reusing the model avoids loading it for every recording.
        self.model = whisper.load_model("base")

    # Called whenever a new WAV file path arrives on /recording.
    def listener_callback(self, msg):
        self.get_logger().info('whisper is analysing: "%s"' % msg.data)
        # Read the WAV metadata and samples from the supplied template.
        # Whisper below uses the file path, not this unpacked array.
        audio_file = wave.open(msg.data)
        fs = audio_file.getframerate()
        audio_string = audio_file.readframes(-1)
        audio = [struct.unpack("<h", audio_string[i:i+2])[0]
                 for i in range(0, len(audio_string), 2)]

        # Transcribe the WAV file and store the recognized words
        # in a ROS 2 String message.
        text = String()
        text.data = self.mystt(fs, msg.data)
        self.get_logger().info('I heard: "%s"' % text.data)
        # Send recognized text to the speaking or Ollama client.
        self.publisher_.publish(text)

    # Use Whisper to transcribe the audio file at the given path.
    # fs is retained from the template but is not used here.
    def mystt(self,fs, audio):
        # Use CPU-compatible inference (fp16=False) and English.
        transcription = self.model.transcribe(audio,fp16=False, language='English')
        self.get_logger().info('transcribe_result is: "%s"' % transcription['text'])
        return transcription['text'].strip()

# Initialize ROS 2, process incoming messages, and clean up.
def main(args=None):
    rclpy.init(args=args)
    node = WordsPublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
