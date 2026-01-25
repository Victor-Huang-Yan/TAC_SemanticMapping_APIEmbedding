


          
# 反向生成的提示词

请创建一个基于 Flask 框架的 Web 应用程序，用于处理 Excel 文件的上传、语义匹配和下载，具体要求如下：

## 功能需求

1. **Web 界面**：
   - 主页面：用于上传用户 Excel 文件（Dataset B）
   - 管理员页面：用于上传主 Excel 文件（Dataset A）

2. **文件处理功能**：
   - 支持上传 .xlsx 格式的 Excel 文件
   - 主文件（Dataset A）必须命名为 A.xlsx，存储在 uploads 目录下
   - 用户上传的文件（Dataset B）需要与主文件进行匹配处理
   - 处理完成后生成结果文件（Dataset C），命名为 C.xlsx，存储在 uploads 目录下

3. **智能匹配逻辑**：
   - 检查用户文件是否包含以下必填列：MATERIAL_NAME、SUB_MATERIAL_NAME、UOM、TRANSACTION_TYPE、IMLUI_Billable Date、IMLUI_Billable Qty、IMLUI_Document ID
   - 首先尝试基于 MATERIAL_NAME、SUB_MATERIAL_NAME 和 UOM 的精确匹配
   - 如果精确匹配失败，使用混合匹配策略：
     - 对于 SUB_MATERIAL_NAME：优先使用语义匹配，如果不可用则回退到模糊匹配
     - 对于 MATERIAL_NAME 和 UOM：使用模糊字符串匹配
   - 匹配时，为不同字段分配不同权重：MATERIAL_NAME (20%)、SUB_MATERIAL_NAME (60%)、UOM (20%)
   - 只有当综合匹配得分超过 70 分时才使用匹配结果

4. **语义匹配实现**：
   - 使用 sentence-transformers 库和 all-MiniLM-L6-v2 模型进行语义匹配
   - 实现模型的本地存储，避免依赖远程缓存
   - 添加容错机制，当语义匹配不可用时自动回退到模糊匹配
   - 对 SUB_MATERIAL_NAME 同时使用语义匹配和模糊匹配，采用加权平均（语义匹配 70% + 模糊匹配 30%）

5. **结果输出**：
   - 将匹配到的 TRANSACTION_TYPE、IMLUI_Billable Date、IMLUI_Billable Qty、IMLUI_Document ID 填写到用户文件中
   - 添加 "Match Type" 列，标记匹配类型：
     - "Exact Match"：精确匹配
     - "AISemanticMapping"：使用了语义匹配
     - "FuzzyMapping"：仅使用了模糊匹配
   - 生成的结果文件可直接下载

6. **错误处理**：
   - 检查主文件是否存在
   - 验证上传文件的格式和必填列
   - 处理各种异常情况并显示友好的错误信息
   - 实现依赖检查，当语义匹配不可用时优雅降级到模糊匹配

## 技术栈

- Flask 框架
- Pandas 库（用于 Excel 文件处理）
- fuzzywuzzy 库（用于模糊字符串匹配）
- sentence-transformers 库（用于语义匹配）
- numpy 库（用于计算余弦相似度）
- Werkzeug（用于文件上传安全处理）

## 文件结构

```
app.py
models/
  all-MiniLM-L6-v2/  # 语义匹配模型存储目录
templates/
  index.html
  admin.html
uploads/
requirements.txt
```

## 页面设计

- 主页面：简洁的文件上传表单，包含上传按钮和结果下载链接
- 管理员页面：用于上传主文件的表单

## 安全要求

- 限制文件大小（最大 16MB）
- 使用 secure_filename 处理上传的文件名
- 验证文件扩展名，只允许 .xlsx 文件

## 部署要求

- 提供清晰的依赖安装说明，包括使用 --only-binary 选项避免编译问题
- 确保在普通硬件上高效运行，无需 GPU 加速
- 实现模型的本地存储，确保部署的可靠性

请确保代码结构清晰，包含适当的注释，并处理可能的异常情况。特别注意语义匹配功能的实现，确保它能够正确处理语义相似但字符不同的词汇，如 "Destroy" 和 "Scrap"。
        