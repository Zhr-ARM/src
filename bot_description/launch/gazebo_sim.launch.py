import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch.launch_description_sources import PythonLaunchDescriptionSource

def generate_launch_description():
    # 1. 获取默认路径
    robot_name_in_model = "bot"
    urdf_tutorial_path = get_package_share_directory('bot_description')
    default_model_path = urdf_tutorial_path + '/urdf/bot/bot.urdf.xacro'
    default_world_path = urdf_tutorial_path + '/world/custom_room.world'
    default_rviz_config_path = urdf_tutorial_path + '/config/rviz/gazebo_robot.rviz'
    
    # 2. 为launch声明参数
    action_declare_arg_mode_path = launch.actions.DeclareLaunchArgument(
        name='model', default_value=str(default_model_path),
        description='URDF的绝对路径')
    
    # 3. 获取文件内容生成新的参数
    robot_description = launch_ros.parameter_descriptions.ParameterValue(
        launch.substitutions.Command(['xacro ', launch.substitutions.LaunchConfiguration('model')]),
        value_type=str
    )

    robot_state_publisher_node = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}, {'use_sim_time': True}]
    )

    # 4. 包含Gazebo launch文件
    launch_gazebo = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource([get_package_share_directory('gazebo_ros'), '/launch', '/gazebo.launch.py']),
        launch_arguments=[('world', default_world_path), ('verbose', 'true')]
    )

    # 5. 请求Gazebo加载机器人
    spawn_entity_node = launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description',
                   '-entity', robot_name_in_model,
                   '-z', '0.11'],
    )

    # 7. 加载并激活控制器
    load_joint_state_broadcaster = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'bot_joint_state_broadcaster'],
        output='screen'
    )

    load_diff_drive_controller = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'bot_diff_drive_controller'],
        output='screen'
    )

    # 8. 【新增】自动弹出 gnome-terminal 并运行键盘控制节点
    # 注意：'--' 后面的部分就是要在新终端中执行的命令
    teleop_node = launch.actions.ExecuteProcess(
        cmd=['gnome-terminal', '--', 'ros2', 'run', 'teleop_twist_keyboard', 'teleop_twist_keyboard'],
        output='screen'
    )

    return launch.LaunchDescription([
        action_declare_arg_mode_path,
        launch_gazebo,
        robot_state_publisher_node,
        spawn_entity_node,
        
        # 事件链设计：
        # 1. Spawn 结束 -> 加载 Joint State Broadcaster
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=spawn_entity_node,
                on_exit=[load_joint_state_broadcaster],
            )
        ),
        
        # 2. Joint State Broadcaster 加载结束 -> 加载 Diff Drive Controller
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=load_joint_state_broadcaster,
                on_exit=[load_diff_drive_controller], 
            )
        ),

        # 3. 【新增】Diff Drive Controller 加载结束 -> 弹出键盘控制终端
        # 这样确保了只有当底盘控制器准备好后，键盘窗口才会弹出来
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=load_diff_drive_controller,
                on_exit=[teleop_node], 
            )
        ),
    ])