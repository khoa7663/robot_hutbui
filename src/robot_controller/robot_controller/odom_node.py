import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster 
import json
import math

def quat_from_yaw(yaw):
    half_yaw = yaw / 2.0
    return {
        'x': 0.0, 'y': 0.0, 'z': math.sin(half_yaw), 'w': math.cos(half_yaw)
    }

class OdomNode(Node):
    def __init__(self):
        super().__init__('odom_node')
        # Sub đúng topic mà bridge của Khoa đang phát ra
        self.subscription = self.create_subscription(String, '/robot_status', self.status_callback, 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)

        # --- THÔNG SỐ VẬT LÝ ---
        self.wheel_radius = 0.02925  # Bánh 58mm -> r = 0.029m
        self.wheel_base = 0.36       # Khung gỗ 0.36m
        self.ticks_per_rev = 312.0   # Khoa nên check lại: (Số xung/vòng motor) x (Tỉ số truyền)

        self.x = 0.0; self.y = 0.0; self.th = 0.0
        self.last_l = 0; self.last_r = 0
        self.last_time = self.get_clock().now()
        self.first_run = True

        self.get_logger().info('Odom Node: Hệ thống Odom đã ONLINE!')

    def status_callback(self, msg):
        try:
            data = json.loads(msg.data)
            # Lấy giá trị ticks từ ESP32
            curr_l = data[0]
            curr_r = data[1]

            # TEST NHANH: Nếu el, er luôn là 0, in cảnh báo ra terminal
            if curr_l == 0 and curr_r == 0 and not self.first_run:
                self.get_logger().warn('CẢNH BÁO: Encoder đang gửi về số 0! Kiểm tra dây nhợ ESP32!')

            current_time = self.get_clock().now()
            if self.first_run:
                self.last_l, self.last_r = curr_l, curr_r
                self.last_time = current_time
                self.first_run = False
                return 

            dt = (current_time - self.last_time).nanoseconds / 1e9
            if dt <= 0.0: return 

            # 1. Tính độ lệch xung (D-Ticks)
            # Chống nhảy số khi ESP32 reset về 0 đột ngột
            delta_l_ticks = curr_l - self.last_l
            delta_r_ticks = curr_r - self.last_r
            
            if abs(delta_l_ticks) > 5000 or abs(delta_r_ticks) > 5000: # Ngưỡng nhảy số ảo
                self.last_l, self.last_r = curr_l, curr_r
                return

            # 2. Chuyển từ Ticks sang Mét
            d_l = (2 * math.pi * self.wheel_radius * delta_l_ticks) / self.ticks_per_rev
            d_r = (2 * math.pi * self.wheel_radius * delta_r_ticks) / self.ticks_per_rev
            
            d_center = (d_l + d_r) / 2.0
            d_theta = (d_r - d_l) / self.wheel_base

            # 3. Tích phân quỹ đạo (Tọa độ X, Y)
            self.x += d_center * math.cos(self.th + d_theta / 2.0)
            self.y += d_center * math.sin(self.th + d_theta / 2.0)
            self.th += d_theta

            # 4. Phát TF odom -> base_link (Để RViz hết lỗi đỏ)
            t = TransformStamped()
            t.header.stamp = current_time.to_msg()
            t.header.frame_id = 'odom'
            t.child_frame_id = 'base_link'
            t.transform.translation.x = float(self.x)
            t.transform.translation.y = float(self.y)
            t.transform.translation.z = 0.0
            
            quat = quat_from_yaw(self.th)
            t.transform.rotation.x = quat['x']
            t.transform.rotation.y = quat['y']
            t.transform.rotation.z = quat['z']
            t.transform.rotation.w = quat['w']
            self.tf_broadcaster.sendTransform(t)

            # 5. Publish Odometry Message
            odom = Odometry()
            odom.header.stamp = current_time.to_msg()
            odom.header.frame_id = 'odom'
            odom.child_frame_id = 'base_link'
            odom.pose.pose.position.x = float(self.x)
            odom.pose.pose.position.y = float(self.y)
            odom.pose.pose.orientation.x = quat['x']
            odom.pose.pose.orientation.y = quat['y']
            odom.pose.pose.orientation.z = quat['z']
            odom.pose.pose.orientation.w = quat['w']
            
            # Tính vận tốc (Twist)
            dt = (current_time - self.last_time).nanoseconds / 1e9
            if dt < 0.005: return
            odom.twist.twist.linear.x = d_center / dt
            odom.twist.twist.angular.z = d_theta / dt
            
            self.odom_pub.publish(odom)

            self.last_l, self.last_r = curr_l, curr_r
            self.last_time = current_time

        except Exception as e:
            self.get_logger().error(f'Lỗi xử lý JSON Odom: {e}')

# Đảm bảo hàm này nằm ngoài cùng, không thụt lề vào trong class nhe!
def main(args=None):
    rclpy.init(args=args)
    node = OdomNode()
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