import importlib.util
import inspect
from pathlib import Path
from .const import RC

def is_target_py_file(filename: str) -> bool:
    """判断是否为需要处理的目标 .py 文件"""
    return (
        filename.endswith(".py")
        and not filename.startswith("_")
        #and filename != current_script
    )


def is_target_function(name: str, func, module_name: str) -> bool:
    """判断是否为模块内部定义的公开函数（非内置/导入函数）"""
    return (
        inspect.isfunction(func)
        and name.startswith("test_")
        and func.__module__ == module_name
    )


async def call_func(name: str, func):
    """统一安全调用函数（自动区分同步与异步函数）"""
    try:
        if inspect.iscoroutinefunction(func):
            rc = await func()
        else:
            rc = func()

        print(f"  └─ 执行函数: {name}() - {'OK' if rc == RC.OK else 'FAILD'}")
    except Exception as e:
        print(f"  └─ 执行函数: {name}() 失败: {e}")
        return RC.FAILD


def load_module_from_file(module_name: str, file_path: str):
    """根据文件路径动态加载模块"""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if not (spec and spec.loader):
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def run_public_functions_in_dir(target_dir_name="."):
    """主程序入口：遍历目录并执行符合条件的函数"""

    # 1. 拼接出启动目录下的目标文件夹路径（例如：CWD/test）
    target_dir = Path.cwd() / target_dir_name

    # 3. 检查目标目录是否存在
    if not target_dir.exists():
        print(f"提示: 目标目录不存在 -> {target_dir}")
        return

    # 获取当前脚本文件名，避免极端情况下误扫描
    #current_script = os.path.basename(__file__)

    for file_path in target_dir.glob("*.py"):
        filename = file_path.name
        if not is_target_py_file(filename):
            continue

        module_name = file_path.stem  # 自动获取不带 .py 后缀的文件名

        # 动态加载模块
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if not (spec and spec.loader):
            continue

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        print(f"=== 正在扫描模块: {module_name} ===")

        # 筛选并执行目标函数
        for name, func in inspect.getmembers(module):
            if is_target_function(name, func, module_name):
                await call_func(name, func)
        print()


if __name__ == "__main__":
    run_public_functions_in_dir()