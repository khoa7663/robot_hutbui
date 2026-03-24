import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node, SetRemap
from launch.actions import GroupAction
def generate_launch_description():
    # 1. Khai báo các đường dẫn package
    package_name = 'robot_controller'
    lidar_package = 'sllidar_ros2'

    slam_config_path = os.path.join(
        get_package_share_directory(package_name),
        'config',
        'mapper_params_online_async.yaml'
    )


    lidar_launch = GroupAction(
        actions=[
            # Ép topic /scan của LiDAR gốc thành /scan_raw
            SetRemap(src='/scan', dst='/scan_raw'),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([os.path.join(
                    get_package_share_directory(lidar_package), 'launch', 'sllidar_a1_launch.py'
                )]),
                launch_arguments={
                    'serial_port': '/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0',
                    'serial_baudrate': '115200',
                    'frame_id': 'laser',
                    'inverted': 'false',
                    'angle_compensate': 'true',
                    'use_sim_time': 'False',
                }.items()
            ),
        ]
    )
    scan_fix_node = Node(
        package='robot_controller',
        executable='scan_fix_node',
        name='scan_fixer'
    )

    # 3. Node Bridge ESP32 - GIỮ NGUYÊN NHƯ CŨ
    esp32_bridge = Node(
        package=package_name,
        executable='esp32_bridge',
        output='screen',
        parameters=[{'port': '/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0','use_sim_time': False}]
    )

    # 4. Node Odom - GIỮ NGUYÊN NHƯ CŨ (Cần file odom_node.py đã sửa thụt lề)
    odom_node = Node(
        package=package_name,
        executable='odom_node',
        output='screen',
        parameters=[{'use_sim_time': False}]
    )

    # 5. TF TĨNH CHO LIDAR (Sửa từ node cũ của bạn sang tf2_ros chuẩn)
    # Thông số: x=-0.025, y=0, z=0.15, yaw=4.712, pitch=0, roll=0
    #static_tf_pub = Node(
        #package='tf2_ros',
        #executable='static_transform_publisher',
        #name='static_tf_publisher_laser',
        #arguments=[
            #'0.15', '0.0', '-0.025',  # X, Y, Z
            #'-1.5708', '0.0', '0.0',      # Roll, Pitch, Yaw
            #'base_link', 'laser'      # Frame ID cha, Frame ID con
        #],
        #parameters=[{'use_sim_time': False}]
    #)

    static_tf_pub = Node(
        package=package_name,
        executable='static_tf_fix', # Đây mới là file Python có TransformBroadcaster của bạn
        name='static_tf_fix_node',
        parameters=[{'use_sim_time': False}]
    )

    # 6. SLAM TOOLBOX (Thêm vào để vẽ bản đồ tự động)
    slam_toolbox = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        parameters=[
            slam_config_path,
            {
            'use_sim_time': False,
            #'odom_frame': 'odom',
            #'base_frame': 'base_link',
            #'scan_topic': '/scan',
            #'minimum_travel_distance': 0.01, 
            #'minimum_travel_heading': 0.01,  
            #'map_update_interval': 5.0,
            #'transform_timeout': 1.0,
            #'lookup_transform_timeout_sec': 0.2,
            #'min_range': 0.15,
            #'max_laser_range': 12.0,
            #'mode': 'mapping'
        }],
        output='screen'
    )

    # Trả về danh sách khởi động (Thêm static_tf_node và slam_toolbox vào list)
    return LaunchDescription([
        lidar_launch,
        scan_fix_node,
        esp32_bridge,
        odom_node,
        static_tf_pub,
        slam_toolbox
    ])
