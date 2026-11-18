# MttoRobot

独立封装的 ESP32-S3 MicroPython 双足桌面机器人项目。运行时不依赖 `niulai_robot` 包；双足关键帧沿用 Niulai 的运动逻辑，并采用已经在实机确认的六路舵机 GPIO、安装位置和机械方向，在此基础上扩展双臂运动与组合摆臂。

## 功能

- 六舵机统一映射、角度校准、0–180° 逻辑范围和慢速平滑控制。
- 库内交互式中位校准，offset 可持久化并在启动时自动加载。
- `home()` 站立归零与 `center_all()` 六路中位。
- `forward()`、`backward()`、`turn_left()`、`turn_right()` 使用固定八帧轨迹，复现 Otto 式试跑的关节配合。
- `play_servo_sequence()` 逐帧执行自定义角度，`otto_gait()` 生成 Otto 式四向步态。参数见 [步态参数表](docs/GAIT_PARAMETERS.md#otto-式步态与自定义序列)。
- 左右手独立动作、双臂动作、交替摆臂和边走边摆臂。
- 可选 Wi-Fi 动作与步态调参接口，详见 [Wi-Fi 动作调试](docs/WIFI_DEBUG.md)。
- 可配置 I2S 麦克风、扬声器、录音和录音回放测试。
- 每项功能均有独立设备测试脚本。

## 目录

```text
MttoRobot/
├─ firmware/
│  ├─ main.py                    # 安全空闲入口，不自动驱动舵机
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

部署脚本只上传库、入口和测试脚本，不自动运行动作。首次执行运动测试时必须托住机器人。

## 当前硬件状态

- 六路舵机映射和方向：已实机确认。
- 四向八帧步态：均已在实机运行，周期 1600 ms，前后幅度 1.8，左右转幅度 1.2。归零后保持 PWM。
- 双臂抬放、交替摆臂和边走边摆臂：均已实机测试。边走边摆臂使用早期六帧步态，八帧组合待复测。
- 交互式中位校准：0.1.5 已在实机验证安全启动、查询、选择、输出配置和释放 PWM。
- 音频：I2S GPIO、3 秒录音、低音量播放与录音回放已完成实机接口验证；清晰度和音量听感待现场确认。

详见[步态参数](docs/GAIT_PARAMETERS.md)和[测试结果](docs/TEST_RESULTS.md)。项目当前标记为内部使用，正式发布许可证待项目所有者确认。

