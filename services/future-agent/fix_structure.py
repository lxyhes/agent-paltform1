import os


def create_init_file(path):
    """在指定路径创建 __init__.py 文件（如果不存在）"""
    init_path = os.path.join(path, '__init__.py')
    if not os.path.exists(init_path):
        try:
            with open(init_path, 'w', encoding='utf-8') as f:
                f.write("# Initialize package\n")
            print(f"✅ 已创建: {init_path}")
        except Exception as e:
            print(f"❌ 创建失败 {init_path}: {e}")
    else:
        print(f"ℹ️ 已存在: {init_path}")


def fix_project_structure():
    # 获取当前脚本所在目录（项目根目录）
    root_dir = os.path.dirname(os.path.abspath(__file__))

    # 需要确保存在 __init__.py 的目录列表
    directories_to_fix = [
        os.path.join(root_dir, 'src'),
        os.path.join(root_dir, 'src', 'ui'),
        os.path.join(root_dir, 'src', 'ui', 'components'),
        os.path.join(root_dir, 'src', 'agents'),
        os.path.join(root_dir, 'src', 'agents', 'analysts'),
        os.path.join(root_dir, 'qihuo'),
        os.path.join(root_dir, 'qihuo', 'data_providers'),
        os.path.join(root_dir, 'qihuo', 'database'),
        os.path.join(root_dir, 'qihuo', 'features'),
        os.path.join(root_dir, 'qihuo', 'analysis'),
        os.path.join(root_dir, 'qihuo', 'llm'),
    ]

    print("开始修复项目包结构...")

    for directory in directories_to_fix:
        if os.path.exists(directory):
            create_init_file(directory)
        else:
            print(f"⚠️ 目录不存在，跳过: {directory}")

    print("\n✅ 项目结构修复完成！现在可以运行 main.py 了。")


if __name__ == '__main__':
    fix_project_structure()