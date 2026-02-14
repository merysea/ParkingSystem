# 社区智能停车系统（Flask + JSON + uv）

功能：
- 车位监测：网格地图实时刷新（默认每 2 秒轮询）
- 车位引导：推荐最近可用车位 + 简单路径
- 入库 / 出库：按车牌号登记
- 找车：输入车牌定位车位
- 管理端：模拟传感器更新车位状态

## 依赖管理（uv）

```powershell
uv venv
uv sync
```

安装开发依赖（测试）：

```powershell
uv sync --extra dev
```

## 运行

推荐方式：

```powershell
uv run flask --app parking_web.wsgi:app run --debug
```

不想关心 `src/` 路径时，也可以直接：

```powershell
uv run python app.py
```

访问：
- `http://127.0.0.1:5000/` 仪表盘
- `http://127.0.0.1:5000/map` 车位地图（监测）
- `http://127.0.0.1:5000/in` 入库（自动推荐车位）
- `http://127.0.0.1:5000/out` 出库
- `http://127.0.0.1:5000/find` 找车
- `http://127.0.0.1:5000/history` 历史查询（按车牌）
- `http://127.0.0.1:5000/admin/spots` 管理车位（模拟传感器）

## 数据

默认数据文件：`data/parking_state.json`
- 首次启动若不存在，会自动生成 10x10 网格车位与入口 `E1(0,0)`，分区为 A/B/C/D（按列划分）

可通过环境变量覆盖：
- `PARKING_DATA_PATH`：JSON 文件路径

## 测试

```powershell
uv run pytest
```
