#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

# ROS 2 node that receives recognized words and requests speech playback.
class SpeakClient(Node):
    def __init__(self):
        super().__init__('speak_client')
        # Create a client for the /speak service using our Speak interface.
        self.cli = self.create_client(Speak, 'speak')
        # Wait until the speaking service becomes available.
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')
        self.req = Speak.Request()
        # Subscribe to /words to receive text recognized by Whisper.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            10)
        self.subscription  # prevent unused variable warning

    # Called when a new recognized sentence arrives on /words.
    def listener_callback(self, msg):
        self.get_logger().info('I heard: "%s"' % msg.data)

        # Create a service request containing the words to speak.
        # The prefix makes the laptop repeat what Whisper heard.
        request = Speak.Request()
        request.words = 'I heard: "%s"' % msg.data

        # Send the request asynchronously so ROS 2 can continue
        # processing events while the audio is being generated.
        future = self.cli.call_async(request)
        # Process the service result when it becomes available.
        future.add_done_callback(self.response_callback)

    # Handle the completed service request or report an error.
    def response_callback(self, future):
        try:
            # Retrieve the response returned by the speaking service.
            response = future.result()
            self.get_logger().info(
                'Speaking service response: "%s"' % response.response
            )
        except Exception as error:
            self.get_logger().error(
                'Speaking service failed: %s' % error
            )


# Initialize ROS 2, run the client node, and release its resources.
def main(args=None):

    rclpy.init(args=args)
    speak_client = SpeakClient()
    rclpy.spin(speak_client)
    speak_client.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()
