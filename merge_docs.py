import os
import glob
import re

def main():
    base_dir = r"d:\code\zjsz\AIT_RAG"
    changelogs_dir = os.path.join(base_dir, "changelogs")
    
    # 专业话术对齐与路径修正
    replacements = {
        "小学生理解": "核心原理解析",
        "小学生视角": "通用业务视角",
        "小学生读懂": "零基础自适应",
        "针对小学生": "面向通用用户",
        "小学生都能听懂": "通俗易懂",
        "小学生也能明白": "非技术人员也能轻松理解",
        "小学生": "非专门技术人员"
    }

    path_fixes = {
        r"d:\\code\\zjsz\\backend": r"d:\\code\\zjsz\\AIT_RAG\\backend",
        r"d:\\code\\zjsz\\frontend": r"d:\\code\\zjsz\\AIT_RAG\\frontend",
        r"d:\\code\\zjsz\\changelogs": r"d:\\code\\zjsz\\AIT_RAG\\changelogs",
        r"d:/code/zjsz/backend": r"d:/code/zjsz/AIT_RAG/backend",
        r"d:/code/zjsz/frontend": r"d:/code/zjsz/AIT_RAG/frontend",
        r"d:/code/zjsz/changelogs": r"d:/code/zjsz/AIT_RAG/changelogs"
    }

    def merge_sub_parts(sub_folder, title, prefix):
        parts_dir = os.path.join(changelogs_dir, "parts", sub_folder)
        if not os.path.exists(parts_dir):
            print(f"SKIP: {parts_dir} not found!")
            return

        parts_data = []
        for fpath in glob.glob(os.path.join(parts_dir, "part*.md")):
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            
            # --- 步骤 1: 业务话术与物理路径双重修正 ---
            for old, new in replacements.items():
                content = content.replace(old, new)
            for old, new in path_fixes.items():
                content = content.replace(old, new)
            
            # 回写零件确保数据一致
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)

            # --- 步骤 2: 深度排序提取 (解决乱序核心) ---
            # 策略：优先提取正文第一行的 '# 第 X 章' 或 '## 第 X.Y 章'
            match = re.search(r"# 第\s*(\d+)\s*章", content)
            chapter_num = int(match.group(1)) if match else 999
            
            sub_match = re.search(r"## 第\s*\d+\.(\d+)\s*章", content)
            sub_num = int(sub_match.group(1)) if sub_match else 0
            
            # 辅助排序：文件名中的 partX
            file_part_match = re.search(r"part(\d+)", os.path.basename(fpath))
            file_part_num = int(file_part_match.group(1)) if file_part_match else 0
            
            # 元组排序：(大章, 小章, 文件编号)
            parts_data.append((chapter_num, sub_num, file_part_num, fpath))

        # 执行工业级排序
        parts_data.sort()

        # --- 步骤 3: 构造合并文档流 ---
        merged_content = f"# {title}\n\n"
        merged_content += "| 版本 | 日期 | 状态 | 作者 | 说明 |\n"
        merged_content += "| :--- | :--- | :--- | :--- | :--- |\n"
        merged_content += f"| v2.0 | 2026-04-14 | 交付级发布 | AIT 核心开发组 | 基于零件化架构生成的标准技术白皮书 |\n\n---\n\n"
        
        noise_keywords = ["结语", "（完）", "（全书完）", "寄语", "致语", "完稿于", "WHITEPAPER", "版权声明", "文档版本", "编写:", "状态:"]

        for i, (ch, sub, fp_num, fpath) in enumerate(parts_data):
            with open(fpath, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            # 移除开头空行
            while lines and not lines[0].strip(): lines.pop(0)
            
            # --- 步聚 4: 零件尾部噪声清理 (智洗引擎) ---
            if i < len(parts_data) - 1: # 只有最后一个零件保留总结性话术
                while lines:
                    last_line = lines[-1].strip()
                    if not last_line:
                        lines.pop()
                        continue
                    if any(k in last_line for k in noise_keywords) and len(last_line) < 150:
                        lines.pop()
                        # 清理前导分割线
                        if lines and lines[-1].strip() == "---":
                            lines.pop()
                    else:
                        break

            merged_content += "".join(lines).strip() + "\n\n---\n\n"

        # 定位输出文件
        target_file = None
        for fname in os.listdir(changelogs_dir):
            if fname.startswith(prefix) and fname.endswith(".md"):
                target_file = os.path.join(changelogs_dir, fname)
                break
        
        if not target_file:
            target_file = os.path.join(changelogs_dir, f"{prefix}Merged_Manual.md")

        with open(target_file, "w", encoding="utf-8") as f:
            f.write(merged_content)
        print(f"SUCCESS: {sub_folder} -> {target_file} (Sorted by Ch:{ch}, Sub:{sub})")

    # 执行全手册矩阵合并
    merge_sub_parts("03", "AIT 知识库 RAG 系统后端核心引擎开发手册", "03_")
    merge_sub_parts("04", "AIT 知识库 RAG 系统前端交互交互手册", "04_")
    merge_sub_parts("05", "AIT 知识库 RAG 系统核心实现细节手册", "05_")
    merge_sub_parts("06", "LlamaIndex 工业级集成指南：跨模态编排与 Workflows 调度中枢", "06_")
    merge_sub_parts("08", "AIT 知识库 RAG 系统交付实施标准手册", "08_")

if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()
