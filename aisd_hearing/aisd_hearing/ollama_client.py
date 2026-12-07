#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from aisd_msgs.srv import Speak
from ollama import chat


# Optional bonus node: uses a local language model to answer spoken questions.
# It replaces the echo behavior of the original speak_client.
class OllamaClient(Node):

    def __init__(self):
        super().__init__('ollama_client')

        # Create a ROS 2 client for the /speak text-to-speech service.
        self.speak_client = self.create_client(Speak, 'speak')

        # Subscribe to /words to receive text transcribed by Whisper.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.words_callback,
            10
        )

        self.get_logger().info(
            'Ollama client is ready. Model: qwen2.5:0.5b'
        )

    # Process each recognized question received from the /words topic.
    def words_callback(self, msg):
        # Remove extra whitespace from the recognized sentence.
        question = msg.data.strip()

        # Ignore empty transcriptions instead of sending them to Ollama.
        if not question:
            return

        self.get_logger().info(f'Question: {question}')

        try:
            # Send the question to Qwen 2.5 running locally through Ollama.
            # This call waits for the model to generate its response.
            result = chat(
                model='qwen2.5:0.5b',
                messages=[
                    {
                        # Guide the model to produce short spoken answers.
                        'role': 'system',
                        'content': (
                            'You are a helpful voice assistant. '
                            'Answer in one or two short sentences.'
                        )
                    },
                    {
                        # Pass Whisper's recognized words as the user question.
                        'role': 'user',
                        'content': question
                    }
                ]
            )

            # Extract the generated answer from Ollama's response.
            answer = result.message.content.strip()
            self.get_logger().info(f'Ollama answer: {answer}')

            if not answer:
                return

            # Check that the speaking service is available before calling it.
            if not self.speak_client.service_is_ready():
                self.get_logger().warning(
                    'Speaking service is not available.'
                )
                return

            # Create a service request containing the AI-generated answer.
            request = Speak.Request()
            request.words = answer

            # Request speech playback asynchronously so the service
            # response can be handled later without blocking on it.
            future = self.speak_client.call_async(request)
            future.add_done_callback(self.response_callback)

        except Exception as error:
            self.get_logger().error(f'Ollama error: {error}')

    # Log whether the speaking service completed successfully.
    def response_callback(self, future):
        try:
            response = future.result()
            self.get_logger().info(
                f'Speaking result: {response.response}'
            )
        except Exception as error:
            self.get_logger().error(
                f'Speaking service error: {error}'
            )


# Start the ROS 2 node and release its resources when stopped.
def main(args=None):
    rclpy.init(args=args)
    node = OllamaClient()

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
