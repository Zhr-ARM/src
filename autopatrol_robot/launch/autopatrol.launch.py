import os
import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription

def generate_launch_description():
    # 获取与拼接默认路径
    autopatrol_robot_dir = get_package_share_directory('autopatrol_robot')
    patrol_config_path = os.path.join( autopatrol_robot_dir, 'config', 'patrol_config.yaml')

    action_node_turtle_control = launch_ros.actions.Node(
        package='autopatrol_robot',
        executable='patrol_node',
        parameters=[patrol_config_path] )

    action_node_patrol_client = launch_ros.actions.Node(
        package='autopatrol_robot',
        executable='speaker', )
    
    # 获取第二个功能包的路径
    fishbot_navigation2_dir = get_package_share_directory('fishbot_navigation2')
    
    # 拼接第二个 launch 文件的完整路径
    nav2_launch_path = os.path.join(
        fishbot_navigation2_dir, 
        'launch', 
        'bringup_all.launch.py' 
    )

    # 创建包含动作
    include_nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(nav2_launch_path),
        # 如果需要传参给第二个launch文件，可以使用 launch_arguments
        # 例如让导航也使用仿真时间：
        launch_arguments={'use_sim_time': 'true'}.items(),
    )

    return launch.LaunchDescription([
        include_nav2_launch,
        action_node_turtle_control,
        action_node_patrol_client
    ])
