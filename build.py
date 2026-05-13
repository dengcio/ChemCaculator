import sys
import os
import glob

def build_exe():
    try:
        import PyInstaller.__main__
    except ImportError:
        print("错误: 未安装 PyInstaller (Error: PyInstaller not installed).")
        print("请运行: pip install pyinstaller")
        sys.exit(1)

    print("Building executable...")
    
    # 自动定位 Python 安装目录
    python_dir = os.path.dirname(sys.executable)
    dlls_dir = os.path.join(python_dir, "DLLs")
    
    # 查找 tcl/tk DLLs
    tcl_dlls = glob.glob(os.path.join(dlls_dir, "tcl*.dll"))
    tk_dlls = glob.glob(os.path.join(dlls_dir, "tk*.dll"))
    
    add_binary_args = []
    
    if not tcl_dlls or not tk_dlls:
        print("警告: 未能在 DLLs 目录找到 tcl/tk dll 文件。尝试在 Library/bin 中查找 (Anaconda环境常用)...")
        # 尝试 Anaconda 路径
        lib_bin_dir = os.path.join(python_dir, "Library", "bin")
        tcl_dlls = glob.glob(os.path.join(lib_bin_dir, "tcl*.dll"))
        tk_dlls = glob.glob(os.path.join(lib_bin_dir, "tk*.dll"))
        
    for dll in tcl_dlls + tk_dlls:
        print(f"Adding DLL: {dll}")
        # Windows 分隔符 ;  格式: 源路径;目标路径
        add_binary_args.append(f'--add-binary={dll};.')

    if not add_binary_args:
        print("警告: 未能自动找到 tcl86t.dll / tk86t.dll，打包后的程序可能会报错。")

    # Options for PyInstaller
    args = [
        'src/main.py',
        '--name=ChemCalculator',
        '--onefile',
        '--noconsole',
        '--clean',
        '--hidden-import=tkinter', # 强制显式导入
        '--hidden-import=tkinter.ttk',
    ] + add_binary_args
    
    PyInstaller.__main__.run(args)
    
    print("Build complete. Check the 'dist' folder.")

if __name__ == "__main__":
    build_exe()
