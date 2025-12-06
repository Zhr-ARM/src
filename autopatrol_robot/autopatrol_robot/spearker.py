import rclpy
from rclpy.node import Node
# 保持你原有的接口文件名不变 (SpeachText)
from autopatrol_interfaces.srv import SpeachText 
import espeakng

class Speaker(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        # --- 修正点：统一服务名为 'speech_text' ---
        self.speech_service = self.create_service(
            SpeachText, 'speech_text', self.speak_text_callback)
        # ----------------------------------------
        self.speaker = espeakng.Speaker()
        self.speaker.voice = 'zh' # 设置为中文发音
        self.get_logger().info('语音合成服务已启动，等待请求...')

    def speak_text_callback(self, request, response):
        self.get_logger().info('正在朗读: %s' % request.text)
        self.speaker.say(request.text)
        self.speaker.wait()
        response.result = True
        return response

def main(args=None):
    rclpy.init(args=args)
    node = Speaker('speaker')
    rclpy.spin(node)
    rclpy.shutdown()