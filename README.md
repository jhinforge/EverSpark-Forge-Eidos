# EverSpark Forge · Eidos

独立的参数化人体几何引擎，优先支持风格化比例。核心使用 CPU 计算，画布分辨率由输出端决定。

当前是开发骨架。首个例子用中心坐标和全宽计算左右端点，验证 Rust 到 Python 的调用。尚未实现完整人体、绘图适配器或服务端 API。

## Ubuntu 24.04 开发环境

使用有终端访问权限的 Ubuntu 24.04 容器或主机。建议把仓库放在持久卷中。脚本不负责启动容器或配置 SSH。当前仓库为私有，克隆前需要 GitHub 读取权限。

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
