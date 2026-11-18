# MttoRobot

独立封装的 ESP32-S3 MicroPython 双足桌面机器人项目。运行时不依赖 `niulai_robot` 包；双足关键帧沿用 Niulai 的运动逻辑，并采用已经在实机确认的六路舵机 GPIO、安装位置和机械方向，在此基础上扩展双臂运动与组合摆臂。

## 功能

- 六舵机统一映射、角度校准、0–180° 逻辑范围和慢速平滑控制。
- 库内交互式中位校准，offset 可持久化并在启动时自动加载。
- `home()` 站立归零与 `center_all()` 六路中位。
- `forward()`、`backward()`、`turn_left()`、`turn_right()` 使用固定八帧轨迹，复现 Otto 式试跑的关节配合。
- `play_servo_sequence()` 逐帧执行自定义角度，`otto_gait()` 生成 Otto 式四向步态。参数见 [步态参数表](docs/GAIT_PARAMETERS.md#otto-式步态与自定义序列)。
- 左右手独立动作、双臂动作、交替摆臂和边走边摆臂。
- 板载 ST7789 屏幕开机显示机器人表情，动作演示期间保持显示。
- 可选 Wi-Fi 调试模式，支持局域网动作控制、在线步态调参和恢复联动录制使用的转向预设。 [Wi-Fi 动作调试](docs/WIFI_DEBUG.md)
- 可配置 I2S 麦克风、扬声器、录音和录音回放测试。
- 每项功能均有独立设备测试脚本。

## 目录

```text
MttoRobot/
├─ firmware/
│  ├─ main.py                    # 上电后自动演示四向步态和手臂动作
│  ├─ lib/mtto_robot/            # 机器人库
│  │  ├─ config.py               # GPIO、角度、步态和音频统一配置
│  │  ├─ servo.py                # PWM、标定舵机与校准数据加载
│  │  ├─ calibration.py          # 交互式中位校准库
│  │  ├─ motion.py               # 步态和双臂接口
│  │  └─ audio.py                # I2S 录音、播放和回放
│  └─ tests/                     # 14 个独立设备测试
├─ host_tests/                   # 无硬件主机测试
├─ docs/                         # 参数表、测试说明和视频清单
├─ scripts/                      # 部署和打包脚本
└─ package.json
```

## 快速使用

把 `firmware/lib/mtto_robot` 上传到设备 `/lib/mtto_robot`：

```python
import asyncio
from mtto_robot import MttoRobot

async def main():
    robot = MttoRobot()
    try:
        await robot.home()
        await robot.forward(speed=0.7, amplitude=1.5, repeat=2)
        await robot.swing_arms(speed=0.8, repeat=3)
    finally:
        robot.detach_all()

asyncio.run(main())
```

Windows 部署：

```powershell
.\scripts\deploy.ps1 -Port COM12
```

没有板端 `/wifi_debug.json` 时，设备正常启动后先显示机器人表情，再等待 3 秒，依次执行前进加交替摆臂、后退、左转、右转，各一轮。四项名义周期均为 1600 ms，前后幅度为 1.8，左右转幅度为 1.2，动作间隔 2 秒。随后站立演示左臂抬放、右臂抬放、双臂同时抬放和两轮交替摆臂。整套演示只跑一遍，最后双臂下放，保持站姿与 PWM，表情仍留在屏幕上。启动等待期间可在串口 REPL 按 Ctrl+C 跳过本次演示。板端有 Wi-Fi 配置时，设备显示表情后进入调试模式，等待动作指令。

## 当前硬件状态

- 六路舵机映射和方向：已实机确认。
- 四向八帧步态：均已在实机运行，周期 1600 ms，前后幅度 1.8，左右转幅度 1.2。归零后保持 PWM。
- 双臂抬放、交替摆臂和八帧前进加摆臂：均已在开机演示中实机运行。
- 交互式中位校准：0.1.5 已在实机验证安全启动、查询、选择、输出配置和释放 PWM。
- 音频：I2S GPIO、3 秒录音、低音量播放与录音回放已完成实机接口验证；清晰度和音量听感待现场确认。

详见[步态参数](docs/GAIT_PARAMETERS.md)和[测试结果](docs/TEST_RESULTS.md)。项目当前标记为内部使用，正式发布许可证待项目所有者确认。

