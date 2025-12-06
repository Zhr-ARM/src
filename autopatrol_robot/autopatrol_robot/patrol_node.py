import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from tf2_ros import TransformListener, Buffer
from tf_transformations import euler_from_quaternion, quaternion_from_euler
from rclpy.duration import Duration
from autopatrol_interfaces.srv import SpeachText

# --- 图像处理相关的库 ---
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
# ---------------------------

class PatrolNode(BasicNavigator):
    def __init__(self, node_name='patrol_node'):
        super().__init__(node_name)
        # 导航相关定义
        self.declare_parameter('initial_point', [0.0, 0.0, 0.0])
        self.declare_parameter('target_points', [0.0, 0.0, 0.0, 1.0, 1.0, 1.57])
        
        # --- 新增：图像保存路径参数 ---
        # 默认路径为空，即保存到运行终端的当前目录下
        self.declare_parameter('image_save_path', '')
        self.image_save_path = self.get_parameter('image_save_path').value
        # ---------------------------

        self.initial_point = self.get_parameter('initial_point').value
        self.target_points = self.get_parameter('target_points').value
        
        self.buffer_ = Buffer()
        self.listener_ = TransformListener(self.buffer_, self)
        
        # 语音合成客户端
        self.speech_client_ = self.create_client(SpeachText, 'speech_text')

        # --- 新增：CVBridge 和 图像订阅 ---
        self.bridge = CvBridge()
        self.latest_image = None
        self.subscription_image = self.create_subscription(
            Image, 
            '/camera_sensor/image_raw', 
            self.image_callback, 
            10
        )
        # -------------------------------

    def image_callback(self, msg):
        """
        新增：图像回调函数，将最新的消息放到 latest_image 中
        """
        self.latest_image = msg

    def record_image(self):
        """
        新增：记录图像函数
        """
        if self.latest_image is not None:
            # 获取当前位姿用于文件名
            pose = self.get_current_pose()
            if pose is not None:
                # 将 ROS 图像消息转换为 OpenCV 图像
                cv_image = self.bridge.imgmsg_to_cv2(self.latest_image)
                
                # 构建文件名：路径 + image_x_y.png
                # 注意：如果 image_save_path 不为空，建议确保它以 '/' 结尾
                filename = f'{self.image_save_path}image_{pose.translation.x:3.2f}_{pose.translation.y:3.2f}.png'
                
                # 保存图像
                cv2.imwrite(filename, cv_image)
                self.get_logger().info(f'已保存图像: {filename}')
            else:
                self.get_logger().warn('无法获取位姿，放弃保存图像')
        else:
            self.get_logger().warn('当前没有图像数据，无法保存')

    def speach_text(self, text):
        """
        调用服务播放语音 (死等模式)
        """
        while not self.speech_client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('语音合成服务未上线，等待中...')
        
        request = SpeachText.Request()
        request.text = text
        future = self.speech_client_.call_async(request)
        
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            result = future.result().result
            if result:
                self.get_logger().info(f'语音合成成功: {text}')
            else:
                self.get_logger().warn(f'语音合成失败: {text}')
        else:
            self.get_logger().warn('语音合成服务请求失败')

    def get_pose_by_xyyaw(self, x, y, yaw):
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = float(x)
        pose.pose.position.y = float(y)
        rotation_quat = quaternion_from_euler(0, 0, yaw)
        pose.pose.orientation.x = rotation_quat[0]
        pose.pose.orientation.y = rotation_quat[1]
        pose.pose.orientation.z = rotation_quat[2]
        pose.pose.orientation.w = rotation_quat[3]
        return pose

    def init_robot_pose(self):
        self.get_logger().info('正在等待 Nav2 激活...')
        self.waitUntilNav2Active()

        self.initial_point_ = self.get_parameter('initial_point').value
        init_pose = self.get_pose_by_xyyaw(
            self.initial_point_[0], 
            self.initial_point_[1], 
            self.initial_point_[2]
        )
        self.setInitialPose(init_pose)
        self.get_logger().info('已发送初始位置！')

    def get_target_points(self):
        points = []
        self.target_points_ = self.get_parameter('target_points').value
        for index in range(int(len(self.target_points_)/3)):
            x = self.target_points_[index*3]
            y = self.target_points_[index*3+1]
            yaw = self.target_points_[index*3+2]
            points.append([x, y, yaw])
        return points

    def nav_to_pose(self, target_pose):
        self.waitUntilNav2Active()
        self.goToPose(target_pose)
        while not self.isTaskComplete():
            feedback = self.getFeedback()
            # if feedback:
            #     self.get_logger().info(f'预计剩余时间: {Duration.from_msg(feedback.estimated_time_remaining).nanoseconds / 1e9} s')
            
        result = self.getResult()
        if result == TaskResult.SUCCEEDED:
            self.get_logger().info('导航结果: 成功')
        elif result == TaskResult.CANCELED:
            self.get_logger().warn('导航结果: 被取消')
        elif result == TaskResult.FAILED:
            self.get_logger().error('导航结果: 失败')

    def get_current_pose(self):
        """
        通过 TF 获取当前位姿 (用于保存图像时的文件名)
        """
        try:
            # 注意：在 spin 的节点中调用 lookup_transform 可能需要注意时间同步
            # 这里使用 Time(seconds=0) 获取最新可用的变换
            tf = self.buffer_.lookup_transform(
                'map', 'base_footprint', rclpy.time.Time(seconds=0), rclpy.time.Duration(seconds=1))
            return tf.transform
        except Exception as e:
            self.get_logger().warn(f'不能够获取坐标变换，原因 : {str(e)}')
            return None

def main(args=None):
    rclpy.init()
    patrol = PatrolNode()
    patrol.speach_text('正在初始化位置')
    patrol.init_robot_pose()
    patrol.speach_text('位置初始化完成')

    while rclpy.ok():
        points = patrol.get_target_points()
        for point in points:
            x, y, yaw = point[0], point[1], point[2]
            target_pose = patrol.get_pose_by_xyyaw(x, y, yaw)
            
            patrol.speach_text(f'正在前往目标点, x {x}, y {y}')
            patrol.nav_to_pose(target_pose)
            
            # --- 新增：到达目标点后，拍照并语音播报 ---
            patrol.record_image() # 拍照
            patrol.speach_text('已到达目标点并拍照')
            # -------------------------------------
            
    rclpy.shutdown()