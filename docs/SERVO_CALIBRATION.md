# 交互式舵机中位校准

校准功能属于正式库模块 `mtto_robot.calibration`。测试入口为：

```python
exec(open("/mtto_tests/14_servo_calibration.py").read())
```

启动校准控制台不会自动移动舵机。推荐先把机器人托起，然后逐路操作。

## 命令

| 命令 | 作用 |
|---|---|
| `list` | 显示六路关节、GPIO、offset 和 home |
| `select 1` | 按 ID 选择关节，不产生动作 |
| `select left_hip` | 按名称选择关节，不产生动作 |
| `center` | 发送原始电气中位，不修改 offset |
| `logical` | 使用当前 offset 预览逻辑 90° |
| `+10`、`-10` | 以 10° 调整 offset 并预览 |
| `+1`、`-1` | 以 1° 调整 offset 并预览 |
| `set -3` | 直接把候选 offset 设置为 -3° 并预览 |
| `home` | 预览该关节的独立归零角 |
| `show` | 显示当前状态及可复制的配置行 |
| `save` | 保存所有关节 offset 并打印完整配置行 |
| `quit` | 释放全部 PWM 并退出 |

## 持久化

`save` 将结果写入 `/mtto_servo_calibration.json`。以后创建 `MttoRobot()` 时会按关节名称自动加载，不必立即修改库文件。删除该文件即可恢复 `config.py` 中的默认 offset。

建议流程：先用 `center` 完成摇臂机械粗装，再用 `logical` 和 `±1°` 微调，执行 `home` 验证站立姿态，最后执行 `save`。
