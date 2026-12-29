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

## 样机装配与机械问题（2026 年）

### 11 月 11–12 日　抖动、翻倒

当时通过动作参数和舵机校准排查，见[动作调试记录](docs/MOTION_DEBUG_LOG.md)及[舵机校准](docs/SERVO_CALIBRATION.md)。未查到同期改壳或改支架记录，不能将动作变化归因于机械修改。

### 11 月 13–16 日　舵机插座改直插

13 日拆除侧插舵机座，16 日清孔并焊接直插座，线束改从板面垂直引出。此前侧插遇到的具体问题及改焊原因未查到。[18 日装配照](docs/prototype/2026-11-18/assembly/IMG_20261118_132143.jpg)和[线束近照](docs/prototype/2026-11-18/prototype/03-details/wiring.jpg)可核对安装方向，未找到逐路插座测试结果。

### 11 月 17–18 日　电池装入机身

原调试使用外部可调电源。为脱离台式电源运行，改为机内两路电池供电。[舵机供电部分](docs/prototype/2026-11-18/assembly/IMG_20261118_132129.jpg)标注 7.4 V 电池、5 V 输出，[主控电池](docs/prototype/2026-11-18/assembly/IMG_20261118_132136.jpg)标注 3.7 V。上述数值未做带载测量。[试跑素材](docs/prototype/2026-11-18/trials/)与[测试记录](docs/TEST_RESULTS.md)显示可前进和后退，转向较弱，未确认转向问题与电池安装有关。

### 11 月 18 日　外壳 USB 开口错位

[实物接口](docs/prototype/2026-11-18/assembly/IMG_20261118_102850.jpg)与外壳开口不匹配，影响有线烧录。演示时采用电池供电和 [Wi-Fi 调试](docs/WIFI_DEBUG.md)，留有[运行录像](docs/prototype/2026-11-18/motion/)。未找到修孔模型、实际修孔记录或修后 USB 插拔和烧录结果。

### 12 月 9 日　18650 电池适配待核

提出核对可充电 18650 电池能否装入机身。未找到电池仓尺寸、改件文件或试装结果，未确认已换电池。
