import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import Twist
import serial
import time
import os

class ESP32Bridge(Node):
    def __init__(self):
        super().__init__('esp32_bridge')
        
        # 1. TOPIC CONFIG
        self.status_pub = self.create_publisher(String, '/robot_status', 10)
        self.cmd_vel_sub = self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        
        # 2. SERIAL CONFIG
        self.port = '/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0' 
        self.baudrate = 500000
        self.ser = None
        self.buffer = ""
        
        # 3. TRẠNG THÁI KẾT NỐI
        self.is_ready = False # Chỉ True khi đã thấy ESP32 gửi dữ liệu
        self.last_check_time = 0
        
        # 4. SMOOTHING
        self.v, self.w = 0.0, 0.0
        self.cv, self.cw = 0.0, 0.0
        self.alpha = 0.6  

        # Timers
        # Đọc Serial nhanh (100Hz)
        self.create_timer(0.01, self.read_serial_callback)
        # Gửi lệnh 25Hz
        self.create_timer(0.04, self._send_command)

    def _connect_passive(self):
        """Mở port kiểu Passive - Chỉ đứng nhìn, không chạm vào Reset"""
        import os, termios
        try:
            # Mở port ở mức hệ thống với cờ O_NOCTTY (Không chiếm quyền điều khiển)
            # Điều này ngăn Pi gửi xung DTR làm Reset ESP32
            fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)

            # Cấu hình Baudrate trực tiếp vào Driver Linux
            attrs = termios.tcgetattr(fd)
            attrs[2] = attrs[2] & ~termios.HUPCL # Tắt cờ Hangup (Chống Reset khi đóng/mở)
            attrs[4] = termios.B500000 
            attrs[5] = termios.B500000
            termios.tcsetattr(fd, termios.TCSANOW, attrs)

            # Gán vào Serial Python nhưng KHÔNG gọi .open() 
            self.ser = serial.Serial()
            self.ser.port = self.port
            self.ser.fd = fd # Ép Python dùng cái port đã mở an toàn này
            self.ser.is_open = True
            
            # Khóa chặt các chân điều khiển
            self.ser.dtr = False
            self.ser.rts = False
            
            self.get_logger().info(f'✅ Đã kết nối')
        except Exception as e:
            self.ser = None

    def cmd_vel_callback(self, msg):
        self.v = msg.linear.x
        self.w = msg.angular.z

    def _send_command(self):
        # Chỉ gửi lệnh xuống nếu ESP32 đã ON (đã is_ready)
        if self.ser and self.ser.is_open and self.is_ready:
            self.cv += self.alpha * (self.v - self.cv)
            self.cw += self.alpha * (self.w - self.cw)

            tl = (self.cv - (self.cw * 0.36 / 2.0)) * 33.95
            tr = (self.cv + (self.cw * 0.36 / 2.0)) * 33.95
            
            payload = f'[{{"l":{round(tl,2)},"r":{round(tr,2)}}}]'
            try:
                self.ser.write(payload.encode('utf-8'))
                self.ser.flush() 
            except Exception:
                self.is_ready = False
                self.ser = None

    def read_serial_callback(self):
        # Nếu chưa có Serial thì thử kết nối thụ động
        if not self.ser or not self.ser.is_open:
            self._connect_passive()
            return
            
        try:
            if self.ser.in_waiting > 0:
                raw = self.ser.read(self.ser.in_waiting).decode('utf-8', errors='replace')
                self.buffer += raw
                
                if len(self.buffer) > 1000: self.buffer = self.buffer[-1000:]
                
                while '\n' in self.buffer:
                    line, self.buffer = self.buffer.split('\n', 1)
                    line = line.strip()
                    
                    if line:
                        # Nếu nhận được bất kỳ dữ liệu JSON nào, xác nhận ESP32 đã ON
                        if (line.startswith('[') and line.endswith(']')) or (line.startswith('{') and line.endswith('}')):
                            if not self.is_ready:
                                self.is_ready = True
                                self.get_logger().info('✅ Đã nhận tín hiệu từ ESP32! Hệ thống bắt đầu chạy.')
                            
                            msg = String()
                            msg.data = line
                            self.status_pub.publish(msg)
                            
                            # Kiểm tra lệnh tắt máy từ nút bấm
                            if "request_shutdown" in line:
                                self.get_logger().warn("🚨 Lệnh Shutdown từ Robot!")
                                os.system("sudo poweroff")
        except Exception:
            self.is_ready = False
            self.ser = None

    def destroy_node(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write('[{"l":0.0,"r":0.0}]'.encode('utf-8'))
                self.ser.flush()
                time.sleep(0.1)
                self.ser.close()
            except: pass
        super().destroy_node()

def main(args=None):
    if not rclpy.ok():
        rclpy.init(args=args)
    node = ESP32Bridge()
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