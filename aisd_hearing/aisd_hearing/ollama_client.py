#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from aisd_msgs.srv import Speak
from ollama import chat


class OllamaClient(Node):

    def __init__(self):
        super().__init__('ollama_client')

        self.speak_client = self.create_client(Speak, 'speak')

        self.subscription = self.create_subscription(
            String,
            'words',
            self.words_callback,
            10
        )

        self.get_logger().info(
            'Ollama client is ready. Model: qwen2.5:0.5b'
        )

    def words_callback(self, msg):
        question = msg.data.strip()

        if not question:
            return

        self.get_logger().info(f'Question: {question}')

        try:
            result = chat(
                model='qwen2.5:0.5b',
                messages=[
                    {
                        'role': 'system',
                        'content': (
                            'You are a helpful voice assistant. '
                            'Answer in one or two short sentences.'
                        )
                    },
                    {
                        'role': 'user',
                        'content': question
                    }
                ]
            )

            answer = result.message.content.strip()
            self.get_logger().info(f'Ollama answer: {answer}')

            if not answer:
                return

            if not self.speak_client.service_is_ready():
                self.get_logger().warning(
                    'Speaking service is not available.'
                )
                return

            request = Speak.Request()
            request.words = answer

            future = self.speak_client.call_async(request)
            future.add_done_callback(self.response_callback)

        except Exception as error:
            self.get_logger().error(f'Ollama error: {error}')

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
