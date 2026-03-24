import rclpy
from rclpy.node import Node
# ĐỔI THÀNH: TransformBroadcaster (không dùng Static nữa để nó cập nhật liên tục)
from tf2_ros import TransformBroadcaster 
from geometry_msgs.msg import TransformStamped

class StaticTfFix(Node):
    def __init__(self):
        super().__init__('static_tf_fix_node')
        # Dùng Broadcaster thường để timestamp luôn mới
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # TẠO TIMER: Cứ mỗi 0.1 giây (10Hz) là phát lại thời gian mới
        self.timer = self.create_timer(0.05, self.publish_tf)

    def publish_tf(self):
        t = TransformStamped()
        # Lấy thời gian NGAY BÂY GIỜ
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'base_link'
        t.child_frame_id = 'laser'
        t.transform.translation.x = 0.12
        t.transform.translation.y = 0.0
        t.transform.translation.z = 0.15
        
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = -0.707
        t.transform.rotation.w = 0.707
        
        self.tf_broadcaster.sendTransform(t)
        # self.get_logger().info('Dang cap nhat TF laser...')

# Đảm bảo hàm này nằm ngoài cùng, không thụt lề vào trong class nhe!
def main(args=None):
    # Khởi tạo rclpy một lần duy nhất
    if not rclpy.ok():
        rclpy.init(args=args)
        
    node = StaticTfFix() # Hoặc StaticTfFix tùy file
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        # Khi nhấn Ctrl+C, chỉ in log chứ không quăng lỗi
        node.get_logger().info('Đang dừng node theo yêu cầu...')
    finally:
        # CỰC KỲ QUAN TRỌNG: Kiểm tra xem rclpy còn sống không mới shutdown
        # Để tránh lỗi "already called on the given context"
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()

if __name__ == '__main__':
    main()
