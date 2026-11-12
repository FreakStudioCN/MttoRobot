# 双臂控制与摆臂参数

机器人左右手臂各一个自由度，默认上抬逻辑角度为 `72°`，默认下放和站立角度为 `108°`。

| 接口 | 功能 | 可调参数 |
|---|---|---|
| `left_arm_up()` | 左臂上抬 | `angle`、`speed` |
| `left_arm_down()` | 左臂下放 | `angle`、`speed` |
| `right_arm_up()` | 右臂上抬 | `angle`、`speed` |
| `right_arm_down()` | 右臂下放 | `angle`、`speed` |
| `arms_up()` | 双臂同时上抬 | `angle`、`speed` |
| `arms_down()` | 双臂同时下放 | `angle`、`speed` |
| `swing_arms()` | 左右臂交替摆动 | `up_angle`、`speed`、`repeat` |

所有接口都是协程，需要使用 `await`。`speed` 必须大于零，数值越大动作越快；`repeat` 必须不小于 1。

```python
await robot.left_arm_up(angle=72, speed=0.7)
await robot.left_arm_down(angle=108, speed=0.7)
await robot.swing_arms(up_angle=72, speed=0.8, repeat=3)
```

四项双足动作均可通过 `swing_arms=True` 加入交替摆臂：

```python
await robot.forward(speed=0.7, amplitude=1.5, repeat=2, swing_arms=True)
await robot.backward(speed=0.7, amplitude=1.0, repeat=1, swing_arms=True)
await robot.turn_left(speed=0.7, amplitude=1.0, repeat=1, swing_arms=True)
await robot.turn_right(speed=0.7, amplitude=1.0, repeat=1, swing_arms=True)
```
