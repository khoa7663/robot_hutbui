import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, qos_profile_sensor_data

class ScanFixer(Node):
    def __init__(self):
        super().__init__('scan_fixer')
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10 # Giảm depth xuống 10 để ưu tiên dữ liệu mới nhất
        )
        
        self.subscription = self.create_subscription(
            LaserScan, 
            '/scan_raw', 
            self.callback, 
            qos_profile
        )
        
        self.publisher = self.create_publisher(LaserScan, '/scan', qos_profile)
        self.get_logger().info('Scan Relay: Đang đồng bộ thời gian thực')

    def callback(self, msg):
        # 1. Gán con dấu thời gian hiện tại của Pi 4
        # Việc dùng trực tiếp 'msg' giúp tiết kiệm tài nguyên hơn là tạo biến trung gian
        now = self.get_clock().now()
        msg.header.stamp = now.to_msg()
        
        # 2. Đảm bảo frame_id không bị trống (tuỳ chọn)
        # Nếu LiDAR driver của Khoa đôi khi bị mất frame_id, hãy uncomment dòng dưới
        msg.header.frame_id = 'laser'

        # 3. Publish gói tin đã được "làm tươi"
        self.publisher.publish(msg)

def main():
    rclpy.init()
    node = ScanFixer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()

if __name__ == '__main__':
    main()
