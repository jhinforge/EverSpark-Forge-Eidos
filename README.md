# EverSpark Forge · Eidos

独立的参数化人体几何引擎，优先支持风格化比例。核心使用 CPU 计算，画布分辨率由输出端决定。

当前版本支持女性正面站姿比例草图。左图为参考均值，右图将小腿加长 10%、正面腰宽缩小 10%，保持身高和头身比不变。

| 基准 | 调整后 |
|---|---|
| ![参考](examples/reference.svg) | ![调整](examples/adjusted.svg) |

## Ubuntu 24.04 开发环境

使用有终端访问权限的 Ubuntu 24.04 容器或主机。建议把仓库放在持久卷中。脚本不负责启动容器或配置 SSH。

在空白容器中以 root 执行以下命令。已有 Git 和 CA 证书可跳过前两行。普通用户安装系统包需使用 sudo。

```bash
apt-get update
apt-get install -y ca-certificates git
git clone https://github.com/jhinforge/EverSpark-Forge-Eidos.git
cd EverSpark-Forge-Eidos
bash scripts/bootstrap.sh
```

脚本安装系统编译依赖、Python 3.12 开发包，缺少 rustup 或 uv 时从各自官网下载安装器。使用 Rust stable、项目内 .venv、固定版本的 maturin 和 Cargo.lock。需要访问 Ubuntu 软件源、Rust、Astral、PyPI 和 crates.io。无需 GPU、CUDA 或模型文件。

成功时末尾显示 Eidos ready。重新打开终端后，在仓库根目录执行以下命令。

```bash
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"
source .venv/bin/activate
python -c 'import eidos_native as e; print(e.symmetric_span(512, 201.5))'
```

预期输出为 `(411.25, 612.75)`。输入和输出使用同一单位。

## 重新编译与测试

修改 Rust 代码后运行 `bash scripts/bootstrap.sh --no-apt`，跳过系统包安装，重建 Python 扩展并运行全部现有测试。此模式也适用于已具备 C 工具链、pkg-config、curl、CA 证书和 Python 3.12 开发环境的 Linux。首次创建虚拟环境时可用 EIDOS_PYTHON 指定解释器路径。已有虚拟环境会复用，版本不匹配时请先移走旧目录。

- `core/` 存放纯 Rust 几何函数。单独测试可运行 `cargo +stable test --locked -p eidos-core`。
- `adapters/python/` 通过 PyO3 暴露核心函数，将无效参数转换为 ValueError。
- `runtime/smoke.py` 从 Python 端验证已安装的扩展。
- `scripts/bootstrap.sh` 仅用于开发环境初始化，不启动网络服务。

## 中文调试面板

激活开发环境后，在仓库根目录运行 `bash scripts/panel.sh`。脚本只绑定云端 127.0.0.1:8080，沿用现有 SSH 本地转发。在本机打开 [面板](http://localhost:8080/)。尚未开启转发时，可用 `ssh -L 8080:127.0.0.1:8080 用户名@主机` 连接，非标准 SSH 端口请加 `-p 端口号`。

- 滑块按当前值相对调节，松手回中后可继续向任一方向拖动。也可直接输入正数。超出画布时预览和 SVG 会裁切，JSON 保留完整坐标。画布设置位于参数栏下方。修改项标成橙色，恢复默认不会删除预设。
- 预设保存在当前浏览器的当前站点中。更换浏览器、地址或端口无法直接读到。导出 JSON 可保留参数、尺寸和坐标。
- 预览开关只影响显示。导出 SVG 使用命令行工具相同的完整图层和英文标注。下载写入本机，不改写服务器上的 output 文件。
- 脚本按 `~/eidos_http.pid` 和启动命令识别之前的 Eidos HTTP 服务并替换，日志在 `~/eidos_http.log`。未识别的进程不会被停止。也可用 `python runtime/panel.py --port 8081` 前台运行，配合相应端口转发。

### 躯干长度与实测比例联动

躯干长为肩线至胯线的垂直距离。基准由肩峰高减去大转子高得出，1277.7 − 814.5 = 463.2 mm。

- **联动开启**（默认）使用相对系数。直接修改躯干时固定身高和头身比，按当前大腿与小腿长度比分配剩余空间。直接修改腿长时躯干吸收差值。命令行可用 `--scale torso=1.10`，此时大腿和小腿系数决定两段长度比。
- **联动关闭** 使用毫米调整头高、躯干、四肢、宽度和围度，身高与头身比自动计算。下巴至肩线、脚踝至地面两段间距保留切换时的尺寸（合计为 frame）。头宽与头高的比例、腰线位置等绘制规则仍然保留。姿势无法成立时会提示调整。
- 切换保留当前几何形状。预设保存当前模式，旧预设默认联动。恢复默认会重新开启联动。面板导出 JSON 的 mode 为 linked 或 free，实际尺寸见 measurements_mm。

### 头部自适应与幼态程度（实验）

两项均可在联动和独立模式下使用。旧预设按自适应关闭、幼态程度 0 加载。

- 自适应开启时，若头高相对肩宽超过参考比例，头宽会平滑收窄，并调整颅顶、脸颊和下颌曲线。默认体型下开关前后可能没有区别。
- 幼态程度通过改变头部最宽点的高度、宽度和颈肩曲线调整轮廓。试试 0、50、100，负值反向调整。输入没有预设上下限，曲线变化逐渐趋缓。数值是美术调节量，不代表年龄。
- 两项均不改变头高或身体各段长度。JSON 的 head_style 保存开关、程度和轮廓参数。当前只画轮廓，不包含五官。

```bash
python runtime/body.py --heads 5 --adaptive-head --youth 50 --out output/head-test
```

## 生成结构图

在仓库根目录激活虚拟环境后运行。每条命令写出同名 SVG 和 JSON，重复运行会覆盖同名结果。

```bash
python runtime/body.py
python runtime/body.py --scale shin=1.10 --scale waist_width=0.90 --out output/adjusted
python runtime/body.py --height-mm 1650 --heads 7 --width 1024 --height 1536 --fill 0.9 --out output/custom
```

默认身高 1595.4 mm，默认头身比来自身高均值除以头高均值，约 6.97。指定头身比后，头高等于身高除以头身比，默认头宽保持参考宽高比。没有按头身比绑定风格分类。

可多次传入 `--scale 名称=正数`。先按身高等比缩放，再乘指定系数。所有系数默认 1。

| 分组 | 名称 | 参考值 mm | AIST 项目 |
|---|---|---|---|
| 大腿、小腿 | thigh, shin | 397.4, 360.3 | C13, C14 |
| 上臂、前臂 | upper_arm, forearm | 288.7, 228.6 | C7, C8 |
| 双侧三角肌外宽、腰宽、臀宽 | shoulder_width, waist_width, hip_width | 407.8, 233.5, 330.7 | D2, D8, D6 |
| 腰围、臀围 | waist_girth, hip_girth | 657.9, 898.4 | F10, F14 |

数据来自 [AIST 1991–92 人体尺寸数据库](https://www.airc.aist.go.jp/dhrt/91-92/) 的[青年女性组统计表](https://www.airc.aist.go.jp/dhrt/91-92/data/list.html)。另用 B30 最大身高、A36 全头高、A2 头宽、B19 肩峰高、B11 腰围高、B15 大转子高和 B18 裆高。各项为独立样本均值，组合仅作美术起点。

### 读图和约束

- 左侧百分比为离地高度占身高的比例。JSON 中 points_mm 以头顶为原点，points_px 以画布左上角为原点，均向右、向下为正。l/r 指画面左右。改变分辨率只影响投影。
- 大腿从大转子量至股骨外侧髁，小腿从该点量至内踝下缘对应高度。用两段直线近似站姿，下端高度从大转子高减两段长度推得。图中膝、踝是近似点。裆高单独标定。
- 脚底和踝高固定，腿段改变时向上重算膝、胯，并保持胯与裆的高度差。肩线随下巴移动，腰线按肩胯之间的参考比例定位。破坏站姿顺序的输入会被拒绝。
- 正面使用横径，腰围、臀围仅记录在 measurements_mm。腰宽取最窄处，腰围在肋弓和髂嵴之间测量，两者高度未必相同。轮廓采用示意曲线，四肢粗细、关节横向位置和头型为绘制假设。暂未细化手脚、胸部或处理极端参数造成的轮廓相交。
