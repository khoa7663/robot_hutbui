import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'robot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Copy file Launch
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
        # THÊM DÒNG NÀY: Để ROS tìm thấy file cấu hình SLAM
        (os.path.join('share', package_name, 'config'), glob(os.path.join('config', '*.yaml'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='tiko',
    maintainer_email='tiko@todo.todo',
    description='Robot Controller for Senior Project',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'esp32_bridge = robot_controller.esp32_bridge:main',
            'odom_node = robot_controller.odom_node:main',
            'static_tf_fix = robot_controller.static_tf_fix:main',
            'scan_fix_node = robot_controller.scan_fix:main',
        ],
    },
)