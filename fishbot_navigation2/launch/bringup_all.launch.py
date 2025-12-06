import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, TimerAction, LogInfo
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    # 1. 定义包名
    sim_pkg_name = 'bot_description'        # 仿真包
    nav_pkg_name = 'fishbot_navigation2'    # 导航包

    # 2. 获取目录路径
    try:
        sim_pkg_dir = get_package_share_directory(sim_pkg_name)
        nav_pkg_dir = get_package_share_directory(nav_pkg_name)
    except Exception as e:
        return LaunchDescription([
            LogInfo(msg=f"Error finding package directories: {str(e)}. Did you forget to build and source?")
        ])

    # ================= 修改开始：定义地图和参数文件的路径 =================
    # 请务必检查你的 maps 文件夹下地图的文件名是否叫 fishbot_map.yaml
    # 如果你的地图叫 save_map.yaml 或者 room.yaml，请在这里修改！
    map_file_path = os.path.join(nav_pkg_dir, 'maps', 'fishbot_map.yaml') 
    
    # 请务必检查 config 文件夹下是否有这个参数文件
    nav2_params_path = os.path.join(nav_pkg_dir, 'config', 'nav2_params.yaml')
    # ================= 修改结束 =================

    # 3. 声明参数
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true')

    # 4. 包含 Gazebo 仿真 Launch
    gazebo_launch_path = os.path.join(sim_pkg_dir, 'launch', 'gazebo_sim.launch.py')
    
    include_simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch_path),
        launch_arguments={'use_sim_time': use_sim_time}.items(),
    )

    # 5. 包含 Nav2 导航 Launch
    nav2_launch_path = os.path.join(nav_pkg_dir, 'launch', 'navigation2.launch.py')

    include_navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(nav2_launch_path),
        # ================= 修改开始：传递 map 和 params_file 参数 =================
        launch_arguments={
            'use_sim_time': use_sim_time,
            'map': map_file_path,           # 必须把地图路径传过去
            'params_file': nav2_params_path # 必须把参数路径传过去
        }.items(),
        # ================= 修改结束 =================
    )

    # 6. 编排启动顺序
    delayed_navigation = TimerAction(
        period=5.0,
        actions=[
            LogInfo(msg="Gazebo started, waiting 5s to launch Navigation2..."),
            include_navigation
        ]
    )

    return LaunchDescription([
        declare_use_sim_time,
        include_simulation,
        delayed_navigation, 
    ])