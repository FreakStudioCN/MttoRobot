# Wi-Fi 动作调试

机器人作为 Wi-Fi 客户端加入电脑或控制设备开的热点。调试设备直接访问机器人的局域网 IP。ESP32-S3 使用 2.4 GHz，请将热点设在这个频段。水平放置机器人后，再发送动作指令。

1. 复制 `firmware/wifi_debug.json.example` 为本地 `firmware/wifi_debug.json`。填写控制设备的热点名和密码，并换成长度至少 24 个字符的随机令牌。实际配置文件已加入 Git 忽略规则。
2. 用 `scripts/deploy.ps1` 上传主程序和库，再单独上传热点配置。以下命令在项目目录执行，串口号按实际调整。

   ```powershell
   .\scripts\deploy.ps1 -Port COM12
   mpremote connect COM12 resume fs cp firmware/wifi_debug.json :/wifi_debug.json
   ```

3. 正常重启，从串口输出 `[WIFI] Debug ready at http://...` 读取 IP 和端口，也可在热点管理界面查看分配给机器人的 IP。

存在 `/wifi_debug.json` 时，启动后保留屏幕表情，等待命令。第一条动作指令才初始化舵机。热点未连接成功时会超时退出，此次启动不会执行动作。要恢复自动演示，可把板上的配置改名停用，再重启。

## 调试指令

所有请求都带 `Authorization: Bearer <token>`。接口使用普通 HTTP，适合这台设备的受控热点。

```powershell
$robotUrl = 'http://192.168.137.123:8080'  # 改成串口显示的地址
$robotToken = (Get-Content -Raw firmware/wifi_debug.json | ConvertFrom-Json).token
$robotHeaders = @{ Authorization = "Bearer $robotToken" }

# 读状态。角度为舵机指令，不是传感器实测。
Invoke-RestMethod -Uri "$robotUrl/status" -Headers $robotHeaders

# 前进一轮，同时交替摆臂。
Invoke-RestMethod -Method Post -Uri "$robotUrl/action" -Headers $robotHeaders `
    -ContentType 'application/json' `
    -Body (@{action='forward'; speed=0.7; amplitude=1.5; repeat=1; swing_arms=$true} | ConvertTo-Json)

# 请求取消当前动作并平滑归零，归零后保持 PWM。
Invoke-RestMethod -Method Post -Uri "$robotUrl/stop" -Headers $robotHeaders
```

- `POST /action` 支持 `forward`、`backward`、`turn_left`、`turn_right`、`home`、`left_arm_up`、`left_arm_down`、`right_arm_up`、`right_arm_down`、`arms_up`、`arms_down` 和 `swing_arms`。
- 速度可用 `0.4–1.0`，步态和交替摆臂可跑 `1–3` 轮。步态幅度上限为前后 `1.8`、左右转 `1.2`。省略时前后默认 `1.5`、左右转默认 `1.0`。摆臂开关仅用于步态。
- `202` 表示指令已接受。轮询 `GET /status` 可看 `moving`、`stopping`、`idle` 或 `error`。动作尚未结束时提交新动作会返回 `409`，状态查询和停止指令仍可用。动作报错后，先发 `home` 或 `/stop` 再继续。

## 在线调参

用 `GET /tuning` 读取四向步态的当前周期和八帧角度。用 `POST /tuning` 修改选定步态。修改时机器人需处于 `idle`，保存参数不会启动动作，下一次通过 `/action` 运行该步态时生效。参数只保存在运行内存中，重启恢复固件默认值。

```powershell
# 查看当前参数
(Invoke-RestMethod -Uri "$robotUrl/tuning" -Headers $robotHeaders).profiles.turn_right

# 右转的第 1 号帧只改左髋，名义周期改为 1760 ms
Invoke-RestMethod -Method Post -Uri "$robotUrl/tuning" -Headers $robotHeaders `
    -ContentType 'application/json' `
    -Body '{"action":"turn_right","period_ms":1760,"frame":{"index":1,"left_hip":22}}'

# 恢复这一个动作的默认序列
Invoke-RestMethod -Method Post -Uri "$robotUrl/tuning" -Headers $robotHeaders `
    -ContentType 'application/json' -Body '{"action":"turn_right","reset":true}'
```

帧号从 0 到 7。帧 0 是入步姿态，也是每轮最后返回的姿态。单帧更新可省略继续沿用原值的关节。也可用 `frames` 一次提交完整的 8×4 数组，关节顺序为左髋、右髋、左脚踝、右脚踝。`frame` 和 `frames` 二选一。

角度参数是在默认动作幅度下相对归零姿态的偏移，允许 `-28°` 到 `28°`，执行时再按 `amplitude` 缩放。名义周期可用 800–3000 ms，对应 `speed=0.7`，其他速度会按比例调整。周期和角度都通过校验后才整体更新。

### 恢复联动录制的转向参数

[联动转向预设](demo-turn-profiles.json)保存了 2026-11-18 双设备演示使用的左右转完整八帧，名义周期均为 1600 ms。左转沿用固件默认序列，右转保留脚踝目标并将左髋摆动反相。录像中两次转向均用 `speed=0.65`、`amplitude=0.9`、`repeat=1`，关闭摆臂。

机器人连接且处于 `idle` 后，在 MttoRobot 项目目录执行。以下命令复用上文的 `$robotUrl` 和 `$robotHeaders`，只更新步态参数。

```powershell
$profiles = Get-Content -Raw docs/demo-turn-profiles.json | ConvertFrom-Json
foreach ($profile in $profiles) {
    Invoke-RestMethod -Method Post -Uri "$robotUrl/tuning" -Headers $robotHeaders `
        -ContentType 'application/json' -Body (ConvertTo-Json -InputObject $profile -Depth 4 -Compress)
}
(Invoke-RestMethod -Uri "$robotUrl/tuning" -Headers $robotHeaders).profiles |
    Select-Object turn_left, turn_right | ConvertTo-Json -Depth 6
```

读回确认帧 1 的右髋（左转）为 `20°`，左髋（右转）为 `-20°`。板端重启后按相同步骤加载预设。每台机器的物理中位偏移仍由该机的舵机校准配置决定。
