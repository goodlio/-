#!/usr/bin/env python3
import signal
import sys
import time
import termios
import tty
import Hobot.GPIO as GPIO

# ==================== 硬件引脚配置 ====================
# 左车轮控制引脚
PIN_LEFT_WHEEL_1 = 11
PIN_LEFT_WHEEL_2 = 13
# 右车轮控制引脚
PIN_RIGHT_WHEEL_1 = 15
PIN_RIGHT_WHEEL_2 = 16
# PWM调速引脚
PIN_PWM_SPEED = 32

# 全局变量定义
pwm_device = None
speed_duty_cycle = 25  # PWM占空比(0-100)

# ==================== 信号处理函数 ====================
def handle_exit_signal(signal_num, frame_info):
    """捕获Ctrl+C信号，清理GPIO资源并退出程序"""
    GPIO.cleanup()
    print("\n程序已退出，GPIO资源已清理完成。")
    sys.exit(0)

# ==================== GPIO初始化 ====================
def gpio_init():
    """初始化所有GPIO引脚和PWM设备"""
    global pwm_device
    # 设置GPIO引脚编号模式为BOARD
    GPIO.setmode(GPIO.BOARD)
    # 关闭GPIO警告信息
    GPIO.setwarnings(False)

    # 配置车轮控制引脚为输出模式
    pin_list = [PIN_LEFT_WHEEL_1, PIN_LEFT_WHEEL_2,
                PIN_RIGHT_WHEEL_1, PIN_RIGHT_WHEEL_2]
    for pin in pin_list:
        GPIO.setup(pin, GPIO.OUT)

    # 初始化PWM：频率48000Hz，初始占空比25
    pwm_device = GPIO.PWM(PIN_PWM_SPEED, 48000)
    pwm_device.start(25)
    pwm_device.ChangeDutyCycle(25)

# ==================== 速度控制函数 ====================
def adjust_speed(new_duty):
    """设置PWM占空比，限制范围0~100"""
    global speed_duty_cycle
    # 校验占空比范围
    if 0 <= new_duty <= 100:
        speed_duty_cycle = new_duty
        pwm_device.ChangeDutyCycle(speed_duty_cycle)

# ==================== 车辆运动控制函数 ====================
def move_forward():
    """前进 (W键控制)"""
    GPIO.output(PIN_LEFT_WHEEL_1, GPIO.HIGH)
    GPIO.output(PIN_RIGHT_WHEEL_1, GPIO.HIGH)
    GPIO.output(PIN_LEFT_WHEEL_2, GPIO.LOW)
    GPIO.output(PIN_RIGHT_WHEEL_2, GPIO.LOW)

def move_backward():
    """后退 (S键控制)"""
    GPIO.output(PIN_LEFT_WHEEL_1, GPIO.LOW)
    GPIO.output(PIN_RIGHT_WHEEL_1, GPIO.LOW)
    GPIO.output(PIN_LEFT_WHEEL_2, GPIO.HIGH)
    GPIO.output(PIN_RIGHT_WHEEL_2, GPIO.HIGH)

def rotate_left():
    """原地左转 (A键控制)"""
    GPIO.output(PIN_LEFT_WHEEL_1, GPIO.LOW)
    GPIO.output(PIN_RIGHT_WHEEL_1, GPIO.HIGH)
    GPIO.output(PIN_LEFT_WHEEL_2, GPIO.HIGH)
    GPIO.output(PIN_RIGHT_WHEEL_2, GPIO.LOW)

def rotate_right():
    """原地右转 (D键控制)"""
    GPIO.output(PIN_LEFT_WHEEL_1, GPIO.HIGH)
    GPIO.output(PIN_RIGHT_WHEEL_1, GPIO.LOW)
    GPIO.output(PIN_LEFT_WHEEL_2, GPIO.LOW)
    GPIO.output(PIN_RIGHT_WHEEL_2, GPIO.HIGH)

def stop_car():
    """停止车辆并清空所有引脚电平 (K键控制)"""
    for pin in [PIN_LEFT_WHEEL_1, PIN_LEFT_WHEEL_2,
                PIN_RIGHT_WHEEL_1, PIN_RIGHT_WHEEL_2]:
        GPIO.output(pin, GPIO.LOW)

# ==================== 键盘输入读取 ====================
def read_single_key():
    """读取单个按键输入（无需回车）"""
    stdin_fd = sys.stdin.fileno()
    original_terminal_settings = termios.tcgetattr(stdin_fd)
    try:
        # 设置终端为原始模式，读取单个字符
        tty.setraw(stdin_fd)
        pressed_key = sys.stdin.read(1)
    finally:
        # 恢复终端原始设置
        termios.tcsetattr(stdin_fd, termios.TCSADRAIN, original_terminal_settings)
    return pressed_key

# ==================== 主程序入口 ====================
def main_program():
    # 初始化GPIO
    gpio_init()
    # 初始状态停止车辆
    stop_car()
    # 设置初始速度
    adjust_speed(25)

    # 打印操作提示
    print("========== 小车键盘控制程序 ==========")
    operation_tips = {
        "W": "前进",
        "S": "后退",
        "A": "原地左转",
        "D": "原地右转",
        "K": "停止并清空所有引脚",
        "U": "增加速度 (+5)",
        "J": "降低速度 (-5)",
        "Ctrl + C": "退出程序"
    }
    for key, desc in operation_tips.items():
        print(f"{key} : {desc}")
    print("")

    try:
        while True:
            # 读取按键
            key_input = read_single_key()
            
            # 捕获Ctrl+C (ASCII码为\x03)
            if key_input == '\x03':
                raise KeyboardInterrupt

            # 处理按键指令
            if key_input.upper() == 'W':
                move_forward()
                print("指令执行: 前进")
            elif key_input.upper() == 'S':
                move_backward()
                print("指令执行: 后退")
            elif key_input.upper() == 'A':
                rotate_left()
                print("指令执行: 原地左转")
            elif key_input.upper() == 'D':
                rotate_right()
                print("指令执行: 原地右转")
            elif key_input.upper() == 'K':
                stop_car()
                print("指令执行: 停止并清空引脚")
            elif key_input.upper() == 'U':
                adjust_speed(speed_duty_cycle + 5)
                print(f"速度增加，当前占空比: {speed_duty_cycle}")
            elif key_input.upper() == 'J':
                adjust_speed(speed_duty_cycle - 5)
                print(f"速度降低，当前占空比: {speed_duty_cycle}")

            # 短延时防止CPU占用过高
            time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n接收到退出信号，正在退出程序...")
    except Exception as error:
        print(f"程序运行出错: {error}")
    finally:
        # 最终清理GPIO资源
        GPIO.cleanup()
        print("GPIO资源已成功释放。")

# 程序启动入口
if __name__ == '__main__':
    # 注册Ctrl+C信号处理函数
    signal.signal(signal.SIGINT, handle_exit_signal)
    # 运行主程序
    main_program()